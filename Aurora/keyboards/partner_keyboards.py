"""
AURORA Platform - Partner Bot Keyboards
"""
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from typing import List, Optional

from config.constants import (
    STATS_PERIOD_NAMES, StatsPeriod,
    PAYMENT_SYSTEM_NAMES, PaymentSystem
)


# ============= ГЛАВНОЕ МЕНЮ =============
def get_main_menu() -> ReplyKeyboardMarkup:
    """Главное меню партнёрского бота"""
    builder = ReplyKeyboardBuilder()
    
    builder.row(
        KeyboardButton(text="➕ Создать бота 🤖")
    )
    builder.row(
        KeyboardButton(text="🧑🏻‍💻 Профиль"),
        KeyboardButton(text="📊 Статистика")
    )
    builder.row(
        KeyboardButton(text="🤖 Мои боты"),
        KeyboardButton(text="ℹ️ Информация")
    )
    
    return builder.as_markup(resize_keyboard=True)


# ============= ИНФОРМАЦИЯ =============
def get_information_menu() -> InlineKeyboardMarkup:
    """Меню информации"""
    from config.settings import settings
    
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📢 Новостной канал", url=settings.NEWS_CHANNEL)
    )
    builder.row(
        InlineKeyboardButton(text="💰 Выплаты", url=settings.PAYMENTS_CHANNEL)
    )
    builder.row(
        InlineKeyboardButton(text="📱 Рекламные материалы", url=settings.PROMO_CHANNEL)
    )
    builder.row(
        InlineKeyboardButton(text="📚 Мануалы", url=settings.MANUALS_CHANNEL)
    )
    builder.row(
        InlineKeyboardButton(text="📋 Правила", url=settings.RULES_CHANNEL)
    )
    builder.row(
        InlineKeyboardButton(text="💬 Поддержка", url=f"https://t.me/{settings.SUPPORT_USERNAME.replace('@', '')}")
    )
    builder.row(
        InlineKeyboardButton(text="❓ Частые вопросы", callback_data="faq")
    )
    builder.row(
        InlineKeyboardButton(text="👥 Чат партнёров", callback_data="partners_chat")
    )
    
    return builder.as_markup()


def get_back_button(callback_data: str = "back") -> InlineKeyboardMarkup:
    """Кнопка назад"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="‹ Назад", callback_data=callback_data))
    return builder.as_markup()


# ============= ПРОФИЛЬ =============
def get_profile_menu() -> InlineKeyboardMarkup:
    """Меню профиля"""
    builder = InlineKeyboardBuilder()
    
    builder.row(InlineKeyboardButton(text="Ранг", callback_data="show_ranks"))
    builder.row(
        InlineKeyboardButton(text="💳 Вывод средств", callback_data="withdrawal")
    )
    builder.row(
        InlineKeyboardButton(text="🤝 Субпартнерство", callback_data="subpartnership")
    )
    builder.row(
        InlineKeyboardButton(text="⚙️ Настройки", callback_data="settings")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_settings_menu() -> InlineKeyboardMarkup:
    """Меню настроек"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="🔔 Уведомления", callback_data="notifications")
    )
    builder.row(
        InlineKeyboardButton(text="💳 Автовывод средств", callback_data="auto_withdrawal")
    )
    builder.row(
        InlineKeyboardButton(text="🔐 Восстановление аккаунта", callback_data="recovery")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="profile")
    )
    
    return builder.as_markup()


def get_notifications_menu(
    purchases: bool,
    new_subpartners: bool,
    subpartner_income: bool,
    withdrawals: bool
) -> InlineKeyboardMarkup:
    """Меню уведомлений"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text=f"{'✅' if purchases else '❌'} Уведомления о покупках",
            callback_data="toggle_notify_purchases"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text=f"{'✅' if new_subpartners else '❌'} Уведомления о новых субпартнерах",
            callback_data="toggle_notify_new_subpartners"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text=f"{'✅' if subpartner_income else '❌'} Уведомления о доходах с субпартнеров",
            callback_data="toggle_notify_subpartner_income"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text=f"{'✅' if withdrawals else '❌'} Уведомления о выводах",
            callback_data="toggle_notify_withdrawals"
        )
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="settings")
    )
    
    return builder.as_markup()


def get_recovery_menu() -> InlineKeyboardMarkup:
    """Меню восстановления"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="🔄 Сбросить код", callback_data="reset_recovery_code")
    )
    builder.row(
        InlineKeyboardButton(text="📥 Перенести данные", callback_data="transfer_data")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="settings")
    )
    
    return builder.as_markup()


# ============= СУБПАРТНЁРСТВО =============
def get_subpartnership_menu() -> InlineKeyboardMarkup:
    """Меню субпартнёрства"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="🪞 Зеркала", callback_data="mirrors")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="profile")
    )
    
    return builder.as_markup()


def get_mirrors_menu() -> InlineKeyboardMarkup:
    """Меню зеркал"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="➕ Создать зеркало", callback_data="create_mirror")
    )
    builder.row(
        InlineKeyboardButton(text="🤖 Мои зеркала", callback_data="my_mirrors")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="subpartnership")
    )
    
    return builder.as_markup()


def get_mirror_list_keyboard(mirrors: List[tuple]) -> InlineKeyboardMarkup:
    """
    Список зеркал
    mirrors = [(mirror_id, username), ...]
    """
    builder = InlineKeyboardBuilder()
    
    for mirror_id, username in mirrors:
        builder.row(
            InlineKeyboardButton(
                text=f"@{username}",
                callback_data=f"mirror:{mirror_id}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="mirrors")
    )
    
    return builder.as_markup()


def get_mirror_management_keyboard(mirror_id: int) -> InlineKeyboardMarkup:
    """Управление зеркалом"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="🗑 Удалить зеркало", callback_data=f"delete_mirror:{mirror_id}")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="my_mirrors")
    )
    
    return builder.as_markup()


# ============= ВЫВОД СРЕДСТВ =============
def get_withdrawal_menu(balance: float) -> InlineKeyboardMarkup:
    """Меню вывода"""
    builder = InlineKeyboardBuilder()
    
    if balance >= 2000:
        builder.row(
            InlineKeyboardButton(text="💳 Заказать выплату", callback_data="request_withdrawal")
        )
    
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="profile")
    )
    
    return builder.as_markup()


def get_payment_systems_keyboard() -> InlineKeyboardMarkup:
    """Выбор платёжной системы"""
    builder = InlineKeyboardBuilder()
    
    for system in PaymentSystem:
        if system != PaymentSystem.BALANCE:  # Баланс не для вывода
            builder.row(
                InlineKeyboardButton(
                    text=PAYMENT_SYSTEM_NAMES[system],
                    callback_data=f"payment_system:{system.value}"
                )
            )
    
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data="withdrawal")
    )
    
    return builder.as_markup()


def get_withdrawal_amount_keyboard(balance: float) -> InlineKeyboardMarkup:
    """Кнопка для вывода всей суммы"""
    from utils.formatters import format_money
    
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text=f"Вывести {format_money(balance)}",
            callback_data=f"withdraw_all:{balance}"
        )
    )
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data="withdrawal")
    )
    
    return builder.as_markup()


# ============= АВТОВЫВОД =============
def get_auto_withdrawal_menu(enabled: bool) -> InlineKeyboardMarkup:
    """Меню автовывода"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="⚙️ Настроить автовывод", callback_data="setup_auto_withdrawal")
    )
    
    if enabled:
        builder.row(
            InlineKeyboardButton(text="❌ Отключить", callback_data="disable_auto_withdrawal")
        )
    
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="settings")
    )
    
    return builder.as_markup()


# ============= СТАТИСТИКА =============
def get_stats_period_keyboard(current_period: StatsPeriod = None) -> InlineKeyboardMarkup:
    """Кнопки выбора периода статистики"""
    builder = InlineKeyboardBuilder()
    
    periods = [
        [StatsPeriod.DAY, StatsPeriod.THREE_DAYS],
        [StatsPeriod.WEEK, StatsPeriod.TWO_WEEKS],
        [StatsPeriod.MONTH, StatsPeriod.THREE_MONTHS],
        [StatsPeriod.SIX_MONTHS, StatsPeriod.YEAR],
        [StatsPeriod.ALL_TIME]
    ]
    
    for row in periods:
        buttons = []
        for period in row:
            text = STATS_PERIOD_NAMES[period]
            if period == current_period:
                text = f"• {text} •"
            buttons.append(
                InlineKeyboardButton(
                    text=text,
                    callback_data=f"stats_period:{period.value}"
                )
            )
        builder.row(*buttons)
    
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="main_menu")
    )
    
    return builder.as_markup()


# ============= МОИ БОТЫ =============
def get_my_bots_keyboard(bots: List[tuple]) -> InlineKeyboardMarkup:
    """
    Список ботов
    bots = [(bot_id, username), ...]
    """
    builder = InlineKeyboardBuilder()
    
    if not bots:
        builder.row(
            InlineKeyboardButton(text="➕ Создать бота", callback_data="create_bot")
        )
    else:
        for bot_id, username in bots:
            builder.row(
                InlineKeyboardButton(
                    text=f"@{username}",
                    callback_data=f"bot:{bot_id}"
                )
            )
    
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_bot_management_keyboard(bot_id: int) -> InlineKeyboardMarkup:
    """Управление ботом"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📊 Статистика", callback_data=f"bot_stats:{bot_id}"),
        InlineKeyboardButton(text="💹 Наценка", callback_data=f"bot_markup:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🔗 UTM ссылки", callback_data=f"bot_utm:{bot_id}"),
        InlineKeyboardButton(text="📥 Рассылки", callback_data=f"bot_mailings:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🔐 Админы", callback_data=f"bot_admins:{bot_id}"),
        InlineKeyboardButton(text="🗂 Модули", callback_data=f"bot_modules:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="⚙️ Настройки", callback_data=f"bot_settings:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="my_bots")
    )
    
    return builder.as_markup()


def get_bot_settings_keyboard(bot_id: int) -> InlineKeyboardMarkup:
    """Настройки бота"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="🔘 Статус бота", callback_data=f"bot_status:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="📢 Обязательная подписка", callback_data=f"bot_required_sub:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🎨 Оформление бота", callback_data=f"bot_design:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="👋 Приветственный бот", callback_data=f"bot_greeting:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🔘 Кастомные кнопки", callback_data=f"bot_custom_buttons:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data=f"bot:{bot_id}")
    )
    
    return builder.as_markup()


# ============= НАЦЕНКА =============
def get_markup_keyboard(bot_id: int) -> InlineKeyboardMarkup:
    """Клавиатура выбора наценки"""
    builder = InlineKeyboardBuilder()
    
    markups = [
        [0, 15, 30, 50],
        [100, 120, 150, 200],
        [250, 300, 500, 600],
        [700, 800, 900, 1000]
    ]
    
    for row in markups:
        buttons = []
        for markup in row:
            buttons.append(
                InlineKeyboardButton(
                    text=f"{markup}%",
                    callback_data=f"set_markup:{bot_id}:{markup}"
                )
            )
        builder.row(*buttons)
    
    builder.row(
        InlineKeyboardButton(text="Свое значение", callback_data=f"custom_markup:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data=f"bot:{bot_id}")
    )
    
    return builder.as_markup()


# ============= UTM ССЫЛКИ =============
def get_utm_menu_keyboard(bot_id: int) -> InlineKeyboardMarkup:
    """Меню UTM"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="➕ Создать ссылку", callback_data=f"create_utm:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🔗 Созданные ссылки", callback_data=f"utm_list:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data=f"bot:{bot_id}")
    )
    
    return builder.as_markup()


def get_utm_list_keyboard(bot_id: int, utm_links: List[tuple]) -> InlineKeyboardMarkup:
    """
    Список UTM ссылок
    utm_links = [(utm_id, name), ...]
    """
    builder = InlineKeyboardBuilder()
    
    for utm_id, name in utm_links:
        builder.row(
            InlineKeyboardButton(
                text=name,
                callback_data=f"utm_info:{utm_id}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data=f"bot_utm:{bot_id}")
    )
    
    return builder.as_markup()


def get_utm_management_keyboard(utm_id: int, bot_id: int) -> InlineKeyboardMarkup:
    """Управление UTM ссылкой"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="✏️ Изменить название", callback_data=f"edit_utm_name:{utm_id}")
    )
    builder.row(
        InlineKeyboardButton(text="🗑 Удалить ссылку", callback_data=f"delete_utm:{utm_id}")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data=f"utm_list:{bot_id}")
    )
    
    return builder.as_markup()


# ============= РАССЫЛКИ =============
def get_mailings_menu_keyboard(bot_id: int) -> InlineKeyboardMarkup:
    """Меню рассылок"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="➕ Создать рассылку", callback_data=f"create_mailing:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="⏰ Запланированные рассылки", callback_data=f"scheduled_mailings:{bot_id}")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data=f"bot:{bot_id}")
    )
    
    return builder.as_markup()


# ============= СОЗДАНИЕ БОТА =============
def get_directions_keyboard(directions: List[tuple]) -> InlineKeyboardMarkup:
    """
    Выбор направления
    directions = [(direction_id, name), ...]
    """
    builder = InlineKeyboardBuilder()
    
    for direction_id, name in directions:
        builder.row(
            InlineKeyboardButton(
                text=name,
                callback_data=f"direction:{direction_id}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_direction_select_keyboard(direction_id: int) -> InlineKeyboardMarkup:
    """Подтверждение выбора направления"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="✅ Выбрать направление", callback_data=f"select_direction:{direction_id}")
    )
    builder.row(
        InlineKeyboardButton(text="‹ Назад", callback_data="create_bot")
    )
    
    return builder.as_markup()


# ============= ПОДТВЕРЖДЕНИЯ =============
def get_confirmation_keyboard(confirm_callback: str, cancel_callback: str = "cancel") -> InlineKeyboardMarkup:
    """Кнопки подтверждения"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="✅ Подтвердить", callback_data=confirm_callback),
        InlineKeyboardButton(text="❌ Отмена", callback_data=cancel_callback)
    )
    
    return builder.as_markup()