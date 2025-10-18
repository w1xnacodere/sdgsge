"""
AURORA Platform - Shop Referral Handler
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select, func

from database.connection import db
from database.models import ShopUser, PartnerBot
from keyboards.shop_keyboards import get_referral_keyboard
from utils.formatters import format_money, create_box_text

router = Router()


@router.message(F.text == "🎁 Реферальная программа")
async def show_referral(message: Message):
    """Показать реферальную программу"""
    user_id = message.from_user.id
    
    # Получаем бота
    bot_info = await message.bot.get_me()
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            await message.answer("❌ Ошибка загрузки")
            return
        
        # Получаем пользователя
        stmt = select(ShopUser).where(
            ShopUser.telegram_id == user_id,
            ShopUser.bot_id == partner_bot.id
        )
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            await message.answer("❌ Пользователь не найден. Используйте /start")
            return
        
        # Реферальная ссылка
        ref_link = f"https://t.me/{bot_info.username}?start=ref{user.id}"
        
        # Статистика рефералов
        stmt = select(func.count(ShopUser.id)).where(ShopUser.referrer_id == user.id)
        result = await session.execute(stmt)
        total_referrals = result.scalar() or 0
        
        # Топ рефералов по покупкам
        from database.models import Purchase
        stmt = select(
            ShopUser.username,
            ShopUser.telegram_id,
            func.sum(Purchase.total_amount).label('total_spent')
        ).select_from(ShopUser).join(
            Purchase, Purchase.user_id == ShopUser.id
        ).where(
            ShopUser.referrer_id == user.id
        ).group_by(ShopUser.id).order_by(
            func.sum(Purchase.total_amount).desc()
        ).limit(3)
        
        result = await session.execute(stmt)
        top_referrals = result.all()
        
        # Формируем текст
        text = "🎁 <b>Реферальная программа</b>\n\n"
        text += "Приглашайте друзей и получайте <b>5%</b> с их покупок!\n\n"
        
        text += "🔗 <b>Ваша реферальная ссылка:</b>\n"
        text += f"<code>{ref_link}</code>\n\n"
        
        text += "📊 <b>Ваша статистика</b>\n"
        text += create_box_text([
            ("Приглашено друзей", f"<b>{total_referrals}</b>"),
            ("Заработано", format_money(user.referral_earnings))
        ])
        
        if top_referrals:
            text += "\n\n👥 <b>Топ ваших рефералов:</b>\n"
            for i, (username, telegram_id, total_spent) in enumerate(top_referrals, 1):
                emoji = ["🥇", "🥈", "🥉"][i-1]
                ref_name = f"@{username}" if username else f"ID{telegram_id}"
                text += f"{emoji} {ref_name} — {format_money(total_spent)}\n"
        
        await message.answer(text, reply_markup=get_referral_keyboard())


@router.callback_query(F.data == "my_referrals")
async def show_my_referrals(callback: CallbackQuery):
    """Показать список рефералов"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        # Получаем бота
        bot_info = await callback.bot.get_me()
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            await callback.answer("❌ Ошибка", show_alert=True)
            return
        
        # Получаем пользователя
        stmt = select(ShopUser).where(
            ShopUser.telegram_id == user_id,
            ShopUser.bot_id == partner_bot.id
        )
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            await callback.answer("❌ Пользователь не найден", show_alert=True)
            return
        
        # Получаем рефералов
        stmt = select(ShopUser).where(ShopUser.referrer_id == user.id).limit(20)
        result = await session.execute(stmt)
        referrals = result.scalars().all()
        
        if not referrals:
            text = "👥 <b>Мои рефералы</b>\n\n❌ У вас пока нет приглашённых друзей."
            from keyboards.shop_keyboards import get_back_button
            await callback.message.edit_text(text, reply_markup=get_back_button("shop_main"))
            await callback.answer()
            return
        
        text = "👥 <b>Мои рефералы</b>\n\n"
        
        for i, ref in enumerate(referrals, 1):
            ref_name = f"@{ref.username}" if ref.username else f"ID: {ref.telegram_id}"
            text += f"{i}. {ref_name}\n"
            text += f"   • Баланс: {format_money(ref.balance)}\n"
            text += f"   • Потрачено: {format_money(ref.total_spent)}\n\n"
        
        if len(referrals) == 20:
            text += "\n<i>Показаны первые 20 рефералов</i>"
        
        from keyboards.shop_keyboards import get_back_button
        await callback.message.edit_text(text, reply_markup=get_back_button("shop_main"))
        await callback.answer()