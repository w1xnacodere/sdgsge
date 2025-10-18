"""
AURORA Platform - Shop Profile Handler
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select, func
from datetime import datetime, timedelta

from database.connection import db
from database.models import ShopUser, PartnerBot, Purchase
from keyboards.shop_keyboards import get_profile_keyboard, get_purchase_details_keyboard
from utils.formatters import format_money, format_datetime, create_box_text

router = Router()


@router.message(F.text == "👤 Профиль")
async def show_profile(message: Message):
    """Показать профиль"""
    user_id = message.from_user.id
    
    # Получаем бота
    bot_info = await message.bot.get_me()
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            await message.answer("❌ Ошибка загрузки профиля")
            return
        
        # Получаем пользователя
        stmt = select(ShopUser).where(
            ShopUser.telegram_id == user_id,
            ShopUser.bot_id == partner_bot.id
        )
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            await message.answer("❌ Профиль не найден. Используйте /start")
            return
        
        # Статистика покупок
        stmt = select(func.count(Purchase.id)).where(Purchase.user_id == user.id)
        result = await session.execute(stmt)
        total_purchases = result.scalar() or 0
        
        # Формируем текст
        username_text = f"@{user.username}" if user.username else f"ID: {user.telegram_id}"
        
        text = f"👤 <b>Профиль</b> {username_text}\n\n"
        text += create_box_text([
            ("💰 Баланс", format_money(user.balance)),
            ("🛍 Всего покупок", f"<b>{total_purchases}</b>"),
            ("💸 Потрачено", format_money(user.total_spent)),
            ("🎁 Заработано с рефералов", format_money(user.referral_earnings))
        ])
        
        await message.answer(text, reply_markup=get_profile_keyboard())


@router.callback_query(F.data == "my_purchases")
async def show_purchases(callback: CallbackQuery):
    """Показать покупки"""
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
        
        # Получаем последние 10 покупок
        stmt = select(Purchase).where(
            Purchase.user_id == user.id
        ).order_by(Purchase.created_at.desc()).limit(10)
        result = await session.execute(stmt)
        purchases = result.scalars().all()
        
        if not purchases:
            text = "📜 <b>Мои покупки</b>\n\n❌ У вас пока нет покупок"
            
            from keyboards.shop_keyboards import get_back_button
            await callback.message.edit_text(text, reply_markup=get_back_button("shop_main"))
            await callback.answer()
            return
        
        text = "📜 <b>Мои покупки</b>\n\n"
        text += "<i>Последние 10 покупок:</i>\n\n"
        
        for i, purchase in enumerate(purchases, 1):
            text += f"{i}. <b>{purchase.product_name}</b>\n"
            text += f"   • Количество: {purchase.quantity} шт.\n"
            text += f"   • Сумма: {format_money(purchase.total_amount)}\n"
            text += f"   • Дата: {format_datetime(purchase.created_at)}\n\n"
        
        from keyboards.shop_keyboards import get_back_button
        await callback.message.edit_text(text, reply_markup=get_back_button("shop_main"))
        await callback.answer()


@router.message(F.text == "💰 Баланс")
@router.callback_query(F.data == "shop_balance")
async def show_balance(event: Message | CallbackQuery):
    """Показать баланс"""
    user_id = event.from_user.id
    
    # Получаем бота
    if isinstance(event, Message):
        bot_info = await event.bot.get_me()
    else:
        bot_info = await event.bot.get_me()
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            if isinstance(event, CallbackQuery):
                await event.answer("❌ Ошибка", show_alert=True)
            else:
                await event.answer("❌ Ошибка")
            return
        
        # Получаем пользователя
        stmt = select(ShopUser).where(
            ShopUser.telegram_id == user_id,
            ShopUser.bot_id == partner_bot.id
        )
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            if isinstance(event, CallbackQuery):
                await event.answer("❌ Пользователь не найден", show_alert=True)
            else:
                await event.answer("❌ Пользователь не найден. Используйте /start")
            return
        
        text = f"💰 <b>Ваш баланс</b>\n\n"
        text += f"Доступно: <b>{format_money(user.balance)}</b>\n\n"
        text += "Вы можете пополнить баланс для быстрой оплаты товаров."
        
        from keyboards.shop_keyboards import get_balance_keyboard
        
        if isinstance(event, CallbackQuery):
            await event.message.edit_text(text, reply_markup=get_balance_keyboard())
            await event.answer()
        else:
            await event.answer(text, reply_markup=get_balance_keyboard())


@router.callback_query(F.data == "refill_balance")
async def refill_balance_menu(callback: CallbackQuery):
    """Меню пополнения баланса"""
    text = (
        "💳 <b>Пополнение баланса</b>\n\n"
        "Выберите сумму пополнения или введите свою:"
    )
    
    from keyboards.shop_keyboards import get_refill_amounts_keyboard
    await callback.message.edit_text(text, reply_markup=get_refill_amounts_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("refill:"))
async def process_refill(callback: CallbackQuery):
    """Обработка пополнения"""
    amount_str = callback.data.split(":")[1]
    
    if amount_str == "custom":
        # TODO: FSM для ввода своей суммы
        await callback.answer(
            "✏️ Введите сумму пополнения в рублях",
            show_alert=True
        )
        return
    
    amount = int(amount_str)
    
    # TODO: Генерация платёжной ссылки (CryptoBot, AAIO и т.д.)
    text = (
        f"💳 <b>Пополнение на {amount}₽</b>\n\n"
        f"Выберите способ оплаты:"
    )
    
    # Заглушка для способов оплаты
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="💎 CryptoBot", callback_data=f"refill_crypto:{amount}"))
    builder.row(InlineKeyboardButton(text="💳 AAIO", callback_data=f"refill_aaio:{amount}"))
    builder.row(InlineKeyboardButton(text="‹ Назад", callback_data="refill_balance"))
    
    await callback.message.edit_text(text, reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(F.data == "balance_history")
async def show_balance_history(callback: CallbackQuery):
    """История операций с балансом"""
    text = (
        "📜 <b>История операций</b>\n\n"
        "История транзакций появится в следующем обновлении."
    )
    
    from keyboards.shop_keyboards import get_back_button
    await callback.message.edit_text(text, reply_markup=get_back_button("shop_balance"))
    await callback.answer()