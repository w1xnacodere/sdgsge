"""
AURORA Platform - Shop Bot Keyboards
"""
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from typing import List, Tuple


# ============= ГЛАВНОЕ МЕНЮ МАГАЗИНА =============
def get_shop_main_menu() -> ReplyKeyboardMarkup:
    """Главное меню магазина"""
    builder = ReplyKeyboardBuilder()
    
    builder.row(
        KeyboardButton(text="🛍 Каталог")
    )
    builder.row(
        KeyboardButton(text="👤 Профиль"),
        KeyboardButton(text="💰 Баланс")
    )
    builder.row(
        KeyboardButton(text="🎁 Реферальная программа"),
        KeyboardButton(text="💬 Поддержка")
    )
    
    return builder.as_markup(resize_keyboard=True)


# ============= КАТАЛОГ =============
def get_categories_keyboard(categories: List[Tuple[int, str]]) -> InlineKeyboardMarkup:
    """
    Клавиатура категорий
    categories = [(category_id, name), ...]
    """
    builder = InlineKeyboardBuilder()
    
    for category_id, name in categories:
        builder.row(
            InlineKeyboardButton(
                text=name,
                callback_data=f"category:{category_id}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="shop_main")
    )
    
    return builder.as_markup()


def get_products_keyboard(
    products: List[Tuple[int, str, float, bool]], 
    category_id: int
) -> InlineKeyboardMarkup:
    """
    Клавиатура товаров
    products = [(product_id, name, price, in_stock), ...]
    """
    builder = InlineKeyboardBuilder()
    
    for product_id, name, price, in_stock in products:
        emoji = "✅" if in_stock else "❌"
        text = f"{emoji} {name} — {int(price)}₽"
        
        builder.row(
            InlineKeyboardButton(
                text=text,
                callback_data=f"product:{product_id}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data=f"back_to_categories")
    )
    
    return builder.as_markup()


def get_product_keyboard(product_id: int, category_id: int, in_stock: bool) -> InlineKeyboardMarkup:
    """Клавиатура товара"""
    builder = InlineKeyboardBuilder()
    
    if in_stock:
        builder.row(
            InlineKeyboardButton(text="🛒 Купить", callback_data=f"buy:{product_id}")
        )
    
    builder.row(
        InlineKeyboardButton(text="📤 Поделиться", switch_inline_query=f"product_{product_id}")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data=f"category:{category_id}")
    )
    
    return builder.as_markup()


def get_quantity_keyboard(product_id: int, max_qty: int) -> InlineKeyboardMarkup:
    """Клавиатура выбора количества"""
    builder = InlineKeyboardBuilder()
    
    # Показываем до 10 кнопок
    quantities = list(range(1, min(max_qty + 1, 11)))
    
    # Разбиваем по 3 в ряд
    for i in range(0, len(quantities), 3):
        row = quantities[i:i+3]
        buttons = [
            InlineKeyboardButton(
                text=str(qty),
                callback_data=f"qty:{product_id}:{qty}"
            )
            for qty in row
        ]
        builder.row(*buttons)
    
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data=f"product:{product_id}")
    )
    
    return builder.as_markup()


def get_payment_methods_keyboard(
    product_id: int, 
    quantity: int,
    balance: float,
    total_price: float
) -> InlineKeyboardMarkup:
    """Клавиатура выбора способа оплаты"""
    builder = InlineKeyboardBuilder()
    
    # Оплата балансом (если хватает)
    if balance >= total_price:
        builder.row(
            InlineKeyboardButton(
                text=f"💰 Оплатить балансом ({int(balance)}₽)",
                callback_data=f"pay:balance:{product_id}:{quantity}"
            )
        )
    
    # Другие платёжные системы (добавляются администратором)
    builder.row(
        InlineKeyboardButton(
            text="💳 CryptoBot",
            callback_data=f"pay:crypto:{product_id}:{quantity}"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="💳 AAIO",
            callback_data=f"pay:aaio:{product_id}:{quantity}"
        )
    )
    
    builder.row(
        InlineKeyboardButton(text="🎟 Применить промокод", callback_data=f"promo:{product_id}:{quantity}")
    )
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data=f"product:{product_id}")
    )
    
    return builder.as_markup()


# ============= ПРОФИЛЬ =============
def get_profile_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура профиля"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📜 Мои покупки", callback_data="my_purchases")
    )
    builder.row(
        InlineKeyboardButton(text="💰 Пополнить баланс", callback_data="refill_balance")
    )
    builder.row(
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="shop_main")
    )
    
    return builder.as_markup()


# ============= БАЛАНС =============
def get_balance_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура баланса"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="💳 Пополнить", callback_data="refill_balance")
    )
    builder.row(
        InlineKeyboardButton(text="📜 История операций", callback_data="balance_history")
    )
    builder.row(
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="shop_main")
    )
    
    return builder.as_markup()


def get_refill_amounts_keyboard() -> InlineKeyboardMarkup:
    """Суммы пополнения"""
    builder = InlineKeyboardBuilder()
    
    amounts = [100, 250, 500, 1000, 2000, 5000]
    
    for i in range(0, len(amounts), 2):
        row = amounts[i:i+2]
        buttons = [
            InlineKeyboardButton(
                text=f"{amount}₽",
                callback_data=f"refill:{amount}"
            )
            for amount in row
        ]
        builder.row(*buttons)
    
    builder.row(
        InlineKeyboardButton(text="💵 Своя сумма", callback_data="refill:custom")
    )
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data="shop_balance")
    )
    
    return builder.as_markup()


# ============= РЕФЕРАЛЬНАЯ ПРОГРАММА =============
def get_referral_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура реферальной программы"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📊 Мои рефералы", callback_data="my_referrals")
    )
    builder.row(
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="shop_main")
    )
    
    return builder.as_markup()


# ============= ПОДДЕРЖКА =============
def get_support_keyboard(ticket_id: int = None) -> InlineKeyboardMarkup:
    """Клавиатура поддержки"""
    builder = InlineKeyboardBuilder()
    
    if ticket_id:
        builder.row(
            InlineKeyboardButton(text="❌ Закрыть обращение", callback_data=f"close_ticket:{ticket_id}")
        )
    else:
        builder.row(
            InlineKeyboardButton(text="✉️ Создать обращение", callback_data="create_ticket")
        )
    
    builder.row(
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="shop_main")
    )
    
    return builder.as_markup()


# ============= ОБЯЗАТЕЛЬНАЯ ПОДПИСКА =============
def get_subscription_check_keyboard(channels: List[Tuple[str, str]]) -> InlineKeyboardMarkup:
    """
    Клавиатура проверки подписок
    channels = [(channel_url, channel_title), ...]
    """
    builder = InlineKeyboardBuilder()
    
    for channel_url, channel_title in channels:
        builder.row(
            InlineKeyboardButton(
                text=f"📢 {channel_title}",
                url=channel_url
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="✅ Я подписался", callback_data="check_subscriptions")
    )
    
    return builder.as_markup()


# ============= ПОКУПКИ =============
def get_purchase_details_keyboard(purchase_id: int) -> InlineKeyboardMarkup:
    """Детали покупки"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="‹ Назад к покупкам", callback_data="my_purchases")
    )
    
    return builder.as_markup()


def get_back_button(callback_data: str = "shop_main") -> InlineKeyboardMarkup:
    """Кнопка назад"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="‹ Назад", callback_data=callback_data))
    return builder.as_markup()