"""
AURORA Platform - Shop Payments Handler
"""
from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import select, func
from datetime import datetime

from database.connection import db
from database.models import (
    ShopUser, PartnerBot, Product, Purchase, 
    ProductItem, Partner, Transaction
)
from config.constants import PaymentSystem, TransactionType
from utils.formatters import format_money
from keyboards.shop_keyboards import get_back_button

router = Router()


async def process_balance_payment(
    callback: CallbackQuery,
    product_id: int,
    quantity: int
):
    """Оплата балансом"""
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
        
        # Получаем товар
        stmt = select(Product).where(Product.id == product_id)
        result = await session.execute(stmt)
        product = result.scalar_one_or_none()
        
        if not product:
            await callback.answer("❌ Товар не найден", show_alert=True)
            return
        
        # Проверяем наличие
        if not product.is_infinite:
            stmt = select(ProductItem).where(
                ProductItem.product_id == product.id,
                ProductItem.is_sold == False
            ).limit(quantity)
            result = await session.execute(stmt)
            items = result.scalars().all()
            
            if len(items) < quantity:
                await callback.answer("❌ Товар закончился", show_alert=True)
                return
        
        # Цена с наценкой
        price_with_markup = product.base_price * (1 + partner_bot.markup / 100)
        total_price = price_with_markup * quantity
        
        # Проверяем баланс
        if user.balance < total_price:
            await callback.answer(
                f"❌ Недостаточно средств\n\n"
                f"Нужно: {format_money(total_price)}\n"
                f"У вас: {format_money(user.balance)}",
                show_alert=True
            )
            return
        
        # Списываем с баланса
        user.balance -= total_price
        user.total_spent += total_price
        
        # Создаём покупку
        purchase = Purchase(
            user_id=user.id,
            bot_id=partner_bot.id,
            product_id=product.id,
            product_name=product.name,
            quantity=quantity,
            price=price_with_markup,
            total_amount=total_price,
            payment_system=PaymentSystem.BALANCE
        )
        session.add(purchase)
        
        # Отмечаем товары как проданные (если не бесконечный)
        items_content = []
        if not product.is_infinite:
            for item in items:
                item.is_sold = True
                item.sold_at = datetime.now()
                items_content.append(item.content)
        
        # Обновляем статистику бота
        partner_bot.total_sales += 1
        partner_bot.total_revenue += total_price
        
        # Начисляем партнёру
        stmt = select(Partner).where(Partner.id == partner_bot.owner_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if partner:
            # Прибыль партнёра = цена с наценкой - базовая цена
            partner_profit = (price_with_markup - product.base_price) * quantity
            partner.balance += partner_profit
            partner.total_turnover += total_price
            
            # Создаём транзакцию
            transaction = Transaction(
                partner_id=partner.id,
                bot_id=partner_bot.id,
                type=TransactionType.PURCHASE,
                amount=partner_profit,
                description=f"Продажа: {product.name} x{quantity}",
                meta_data={
                    "product_id": product.id,
                    "quantity": quantity,
                    "total_price": total_price
                }
            )
            session.add(transaction)
            
            # Уведомление партнёру о покупке
            if partner.notify_purchases:
                try:
                    from aiogram import Bot
                    from config.settings import settings
                    main_bot = Bot(token=settings.MAIN_BOT_TOKEN)
                    
                    notify_text = (
                        f"💰 <b>Новая покупка в @{partner_bot.username}</b>\n\n"
                        f"Товар: {product.name}\n"
                        f"Количество: {quantity} шт.\n"
                        f"Сумма: {format_money(total_price)}\n"
                        f"Ваша прибыль: <b>{format_money(partner_profit)}</b>"
                    )
                    
                    await main_bot.send_message(partner.telegram_id, notify_text)
                    await main_bot.session.close()
                except Exception as e:
                    import logging
                    logging.error(f"Error sending purchase notification: {e}")
            
            # Начисление рефереру (если есть)
            if user.referrer_id:
                stmt = select(ShopUser).where(ShopUser.id == user.referrer_id)
                result = await session.execute(stmt)
                referrer = result.scalar_one_or_none()
                
                if referrer:
                    # 5% от суммы покупки
                    referral_bonus = total_price * 0.05
                    referrer.referral_earnings += referral_bonus
                    referrer.balance += referral_bonus
                    
                    # Уведомление рефереру
                    try:
                        notify_text = (
                            f"🎁 <b>Бонус от реферала!</b>\n\n"
                            f"Ваш реферал совершил покупку\n"
                            f"Ваш бонус: <b>{format_money(referral_bonus)}</b>"
                        )
                        await callback.bot.send_message(referrer.telegram_id, notify_text)
                    except Exception:
                        pass
        
        await session.commit()
        
        # Формируем ответ
        text = "✅ <b>Оплата успешна!</b>\n\n"
        text += f"Товар: <b>{product.name}</b>\n"
        text += f"Количество: {quantity} шт.\n"
        text += f"Сумма: <b>{format_money(total_price)}</b>\n\n"
        
        if items_content:
            text += "📦 <b>Ваш товар:</b>\n\n"
            for i, content in enumerate(items_content, 1):
                text += f"{i}. <code>{content}</code>\n"
        elif product.is_infinite:
            text += "📦 Товар будет выдан администратором в ближайшее время.\n"
        
        text += f"\n💰 Ваш баланс: {format_money(user.balance)}"
        
        await callback.message.edit_text(text, reply_markup=get_back_button("shop_main"))
        await callback.answer("✅ Покупка завершена!", show_alert=True)


@router.callback_query(F.data.startswith("pay:balance:"))
async def pay_with_balance(callback: CallbackQuery):
    """Оплата балансом"""
    parts = callback.data.split(":")
    product_id = int(parts[2])
    quantity = int(parts[3])
    
    await process_balance_payment(callback, product_id, quantity)


@router.callback_query(F.data.startswith("pay:crypto:"))
async def pay_with_cryptobot(callback: CallbackQuery):
    """Оплата через CryptoBot"""
    parts = callback.data.split(":")
    product_id = int(parts[2])
    quantity = int(parts[3])
    
    # TODO: Интеграция с CryptoBot API
    await callback.answer(
        "💳 CryptoBot\n\n"
        "Интеграция появится в следующем обновлении!",
        show_alert=True
    )


@router.callback_query(F.data.startswith("pay:aaio:"))
async def pay_with_aaio(callback: CallbackQuery):
    """Оплата через AAIO"""
    parts = callback.data.split(":")
    product_id = int(parts[2])
    quantity = int(parts[3])
    
    # TODO: Интеграция с AAIO API
    await callback.answer(
        "💳 AAIO\n\n"
        "Интеграция появится в следующем обновлении!",
        show_alert=True
    )


@router.callback_query(F.data.startswith("pay:nicepay:"))
async def pay_with_nicepay(callback: CallbackQuery):
    """Оплата через NicePay"""
    parts = callback.data.split(":")
    product_id = int(parts[2])
    quantity = int(parts[3])
    
    # TODO: Интеграция с NicePay API
    await callback.answer(
        "💳 NicePay\n\n"
        "Интеграция появится в следующем обновлении!",
        show_alert=True
    )