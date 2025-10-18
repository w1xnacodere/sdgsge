"""
AURORA Platform - Constants
"""
from enum import Enum


# ============= РАНГИ ПАРТНЁРОВ =============
class PartnerRank(str, Enum):
    STARTER = "STARTER"
    ACTIVE = "ACTIVE"
    EXPERT = "EXPERT"
    LEGEND = "LEGEND"


RANK_REQUIREMENTS = {
    PartnerRank.STARTER: {
        "turnover": 0,
        "commission": 60,
        "support": "базовая",
        "emoji": "🥉",
        "name": "STARTER — Начальный ранг"
    },
    PartnerRank.ACTIVE: {
        "turnover": 100000,
        "commission": 65,
        "support": "приоритетная",
        "emoji": "🥈",
        "name": "ACTIVE — Активный партнер"
    },
    PartnerRank.EXPERT: {
        "turnover": 500000,
        "commission": 70,
        "support": "персональный менеджер",
        "emoji": "🥇",
        "name": "EXPERT — Экспертный уровень",
        "chat_access": True
    },
    PartnerRank.LEGEND: {
        "turnover": 3000000,
        "commission": 80,
        "support": "персональный менеджер",
        "emoji": "💎",
        "name": "LEGEND — Легендарный статус",
        "chat_access": True,
        "profit_share": True
    }
}


# ============= ТИПЫ НАПРАВЛЕНИЙ =============
class DirectionType(str, Enum):
    SHOP = "shop"
    # Другие направления можно добавить позже


DIRECTION_NAMES = {
    DirectionType.SHOP: "Магазин"
}


# ============= СТАТУСЫ =============
class BotStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DELETED = "deleted"
    FROZEN = "frozen"


class WithdrawalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    PROCESSING = "processing"


class TransactionType(str, Enum):
    PURCHASE = "purchase"
    REFILL = "refill"
    WITHDRAWAL = "withdrawal"
    SUBPARTNER_INCOME = "subpartner_income"
    REFERRAL_BONUS = "referral_bonus"


# ============= ПЛАТЁЖНЫЕ СИСТЕМЫ =============
class PaymentSystem(str, Enum):
    CRYPTOBOT = "cryptobot"
    AAIO = "aaio"
    NICEPAY = "nicepay"
    BALANCE = "balance"


PAYMENT_SYSTEM_NAMES = {
    PaymentSystem.CRYPTOBOT: "CryptoBot",
    PaymentSystem.AAIO: "AAIO",
    PaymentSystem.NICEPAY: "NicePay",
    PaymentSystem.BALANCE: "Баланс"
}


# ============= ВРЕМЕННЫЕ ПЕРИОДЫ ДЛЯ СТАТИСТИКИ =============
class StatsPeriod(str, Enum):
    DAY = "24h"
    THREE_DAYS = "3d"
    WEEK = "7d"
    TWO_WEEKS = "14d"
    MONTH = "30d"
    THREE_MONTHS = "90d"
    SIX_MONTHS = "180d"
    YEAR = "365d"
    ALL_TIME = "all"


STATS_PERIOD_NAMES = {
    StatsPeriod.DAY: "За 24 часа",
    StatsPeriod.THREE_DAYS: "За 3 дня",
    StatsPeriod.WEEK: "За неделю",
    StatsPeriod.TWO_WEEKS: "За две недели",
    StatsPeriod.MONTH: "За месяц",
    StatsPeriod.THREE_MONTHS: "За 3 месяца",
    StatsPeriod.SIX_MONTHS: "За 6 месяцев",
    StatsPeriod.YEAR: "За год",
    StatsPeriod.ALL_TIME: "За все время"
}


# ============= УВЕДОМЛЕНИЯ =============
class NotificationType(str, Enum):
    PURCHASE = "purchase"
    NEW_SUBPARTNER = "new_subpartner"
    SUBPARTNER_INCOME = "subpartner_income"
    WITHDRAWAL = "withdrawal"


# ============= ПРАВА АДМИНОВ БОТА =============
class BotAdminPermission(str, Enum):
    VIEW_STATS = "view_stats"
    CHANGE_MARKUP = "change_markup"
    MANAGE_ADMINS = "manage_admins"
    MANAGE_MODULES = "manage_modules"
    MANAGE_UTM = "manage_utm"
    REQUIRED_SUBSCRIPTION = "required_subscription"
    CHANGE_DESIGN = "change_design"
    GREETING_BOT = "greeting_bot"
    CUSTOM_BUTTONS = "custom_buttons"
    ALL_RIGHTS = "all_rights"
    TRANSFER_OWNERSHIP = "transfer_ownership"


PERMISSION_NAMES = {
    BotAdminPermission.VIEW_STATS: "Просмотр статистики",
    BotAdminPermission.CHANGE_MARKUP: "Изменение наценки",
    BotAdminPermission.MANAGE_ADMINS: "Управление админами",
    BotAdminPermission.MANAGE_MODULES: "Управление модулями",
    BotAdminPermission.MANAGE_UTM: "Управление UTM ссылками",
    BotAdminPermission.REQUIRED_SUBSCRIPTION: "Обязательная подписка",
    BotAdminPermission.CHANGE_DESIGN: "Изменение оформления",
    BotAdminPermission.GREETING_BOT: "Приветственный бот",
    BotAdminPermission.CUSTOM_BUTTONS: "Кастомные кнопки",
    BotAdminPermission.ALL_RIGHTS: "Все права",
    BotAdminPermission.TRANSFER_OWNERSHIP: "Передать права владельца"
}


# ============= НАСТРОЙКИ =============
# Минимальный вывод
MIN_WITHDRAWAL = 2000

# Комиссия субпартнёров
SUBPARTNER_COMMISSION = 5  # %

# Требования для доступа к чату партнёров
PARTNERS_CHAT_REQUIREMENT = 500000  # рублей

# Максимальная наценка
MAX_MARKUP = 3000  # %

# Максимальное количество каналов для обязательной подписки
MAX_REQUIRED_CHANNELS = 5

# Длина кода восстановления
RECOVERY_CODE_LENGTH = 16

# График выводов
WITHDRAWAL_DAY = 4  # Пятница (0 = Понедельник)
WITHDRAWAL_START_HOUR = 6
WITHDRAWAL_END_HOUR = 21

# Переменные для кастомных сообщений
CUSTOM_VARIABLES = {
    "%name%": "Имя пользователя",
    "%username%": "Username пользователя",
    "%user_id%": "Telegram ID",
    "%ref_link%": "Реферальная ссылка",
    "%ref_earn%": "Заработок с реферальной системы",
    "%balance%": "Баланс"
}

# Задержка приветственного сообщения (в днях)
GREETING_DELAY_DAYS = 3

# Символы для форматирования
BOX_VERTICAL = "┃"
BOX_TOP_LEFT = "┣" # ┏
BOX_MIDDLE_LEFT = "┣"
BOX_BOTTOM_LEFT = "┗"