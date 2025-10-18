"""
AURORA Platform - Configuration Settings (Simplified)
"""
import os
from typing import List
import pytz
from dotenv import load_dotenv

# Загружаем .env
load_dotenv()


class Settings:
    """Основные настройки платформы"""
    
    # Main Bot
    MAIN_BOT_TOKEN: str = os.getenv("MAIN_BOT_TOKEN", "")
    MAIN_BOT_WEBHOOK_URL: str = os.getenv("MAIN_BOT_WEBHOOK_URL", "")
    
    # Database
    DB_HOST: str = os.getenv("DB_HOST", "localhost")
    DB_PORT: int = int(os.getenv("DB_PORT", "5432"))
    DB_NAME: str = os.getenv("DB_NAME", "")
    DB_USER: str = os.getenv("DB_USER", "")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    
    # Redis
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")
    
    # Admin
    ADMIN_IDS: str = os.getenv("ADMIN_IDS", "")
    LOGS_CHAT_ID: int = int(os.getenv("LOGS_CHAT_ID", "0"))
    WITHDRAWALS_CHAT_ID: int = int(os.getenv("WITHDRAWALS_CHAT_ID", "0"))
    
    # Channels
    NEWS_CHANNEL: str = os.getenv("NEWS_CHANNEL", "@aurora_news")
    PAYMENTS_CHANNEL: str = os.getenv("PAYMENTS_CHANNEL", "@aurora_payments")
    PROMO_CHANNEL: str = os.getenv("PROMO_CHANNEL", "@aurora_promo")
    MANUALS_CHANNEL: str = os.getenv("MANUALS_CHANNEL", "@aurora_manuals")
    RULES_CHANNEL: str = os.getenv("RULES_CHANNEL", "https://t.me/aurora_rules")
    SUPPORT_USERNAME: str = os.getenv("SUPPORT_USERNAME", "@aurora_support")
    PARTNERS_CHAT: str = os.getenv("PARTNERS_CHAT", "@aurora_partners_chat")
    
    # Payment Systems (заглушки)
    AAIO_API_KEY: str = os.getenv("AAIO_API_KEY", "")
    AAIO_SECRET_KEY: str = os.getenv("AAIO_SECRET_KEY", "")
    AAIO_MERCHANT_ID: str = os.getenv("AAIO_MERCHANT_ID", "")
    
    CRYPTOBOT_API_TOKEN: str = os.getenv("CRYPTOBOT_API_TOKEN", "")
    
    NICEPAY_API_KEY: str = os.getenv("NICEPAY_API_KEY", "")
    NICEPAY_SECRET: str = os.getenv("NICEPAY_SECRET", "")
    
    # System
    TIMEZONE: str = os.getenv("TIMEZONE", "Europe/Moscow")
    MIN_WITHDRAWAL_AMOUNT: int = int(os.getenv("MIN_WITHDRAWAL_AMOUNT", "2000"))
    WITHDRAWAL_COMMISSION: int = int(os.getenv("WITHDRAWAL_COMMISSION", "7"))
    SUBPARTNER_COMMISSION: int = int(os.getenv("SUBPARTNER_COMMISSION", "5"))
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    RATE_LIMIT_REQUESTS: int = int(os.getenv("RATE_LIMIT_REQUESTS", "100"))
    RATE_LIMIT_PERIOD: int = int(os.getenv("RATE_LIMIT_PERIOD", "60"))
    
    # Features
    ENABLE_MIRRORS: bool = os.getenv("ENABLE_MIRRORS", "true").lower() == "true"
    ENABLE_AUTO_WITHDRAWAL: bool = os.getenv("ENABLE_AUTO_WITHDRAWAL", "true").lower() == "true"
    ENABLE_REFERRAL_SYSTEM: bool = os.getenv("ENABLE_REFERRAL_SYSTEM", "true").lower() == "true"
    
    # Monitoring
    ENABLE_HEALTH_CHECK: bool = os.getenv("ENABLE_HEALTH_CHECK", "true").lower() == "true"
    HEALTH_CHECK_INTERVAL: int = int(os.getenv("HEALTH_CHECK_INTERVAL", "300"))
    
    @property
    def database_url(self) -> str:
        """Database connection URL"""
        # SQLite для разработки/тестирования
        return "sqlite+aiosqlite:///./aurora.db"
        
        # PostgreSQL (раскомментируй когда настроишь)
        # return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    @property
    def redis_url(self) -> str:
        """Redis connection URL"""
        password_part = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{password_part}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
    
    @property
    def admin_ids_list(self) -> List[int]:
        """Список ID админов"""
        if not self.ADMIN_IDS:
            return []
        return [int(id.strip()) for id in self.ADMIN_IDS.split(",") if id.strip()]
    
    @property
    def tz(self):
        """Timezone object"""
        return pytz.timezone(self.TIMEZONE)


# Глобальный экземпляр настроек
settings = Settings()