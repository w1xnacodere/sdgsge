"""
AURORA Platform - Database Models (ИСПРАВЛЕННЫЙ)
"""
from sqlalchemy import (
    BigInteger, String, Integer, Float, Boolean, Text,
    DateTime, Enum as SQLEnum, ForeignKey, JSON, Index
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional, List

from config.constants import (
    PartnerRank, BotStatus, WithdrawalStatus, 
    TransactionType, PaymentSystem, DirectionType
)


class Base(DeclarativeBase):
    """Базовый класс для всех моделей"""
    pass


# ============= ПАРТНЁРЫ =============
class Partner(Base):
    """Партнёр платформы"""
    __tablename__ = "partners"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    first_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Финансы
    balance: Mapped[float] = mapped_column(Float, default=0.0)
    total_turnover: Mapped[float] = mapped_column(Float, default=0.0)
    total_withdrawn: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Ранг и комиссия
    rank: Mapped[PartnerRank] = mapped_column(
        SQLEnum(PartnerRank), 
        default=PartnerRank.STARTER
    )
    custom_commission: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Субпартнёрство
    referrer_id: Mapped[Optional[int]] = mapped_column(
        Integer, 
        ForeignKey("partners.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    subpartner_earnings: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Код восстановления
    recovery_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    
    # Настройки уведомлений
    notify_purchases: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_new_subpartners: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_subpartner_income: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_withdrawals: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Автовывод
    auto_withdrawal_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_withdrawal_system: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    auto_withdrawal_requisites: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Статус
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, onupdate=func.now(), nullable=True)
    
    # Relationships
    bots: Mapped[List["PartnerBot"]] = relationship(
        "PartnerBot", 
        back_populates="owner",
        cascade="all, delete-orphan"
    )
    mirrors: Mapped[List["MirrorBot"]] = relationship(
        "MirrorBot",
        back_populates="owner",
        cascade="all, delete-orphan"
    )
    
    def get_commission(self) -> int:
        """Получить процентную ставку"""
        if self.custom_commission is not None:
            return self.custom_commission
        from config.constants import RANK_REQUIREMENTS
        return RANK_REQUIREMENTS[self.rank]["commission"]


# ============= БОТЫ ПАРТНЁРОВ =============
class PartnerBot(Base):
    """Бот партнёра"""
    __tablename__ = "partner_bots"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    token: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    
    # Владелец
    owner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("partners.id", ondelete="CASCADE"),
        index=True
    )
    
    # Направление
    direction: Mapped[DirectionType] = mapped_column(SQLEnum(DirectionType))
    
    # Настройки
    markup: Mapped[int] = mapped_column(Integer, default=100)
    status: Mapped[BotStatus] = mapped_column(
        SQLEnum(BotStatus),
        default=BotStatus.ACTIVE
    )
    
    # Статистика
    total_users: Mapped[int] = mapped_column(Integer, default=0)
    total_sales: Mapped[int] = mapped_column(Integer, default=0)
    total_revenue: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Оформление
    bot_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    bot_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bot_avatar_file_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    greeting_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, onupdate=func.now(), nullable=True)
    
    # Relationships
    owner: Mapped["Partner"] = relationship("Partner", back_populates="bots")
    utm_links: Mapped[List["UTMLink"]] = relationship(
        "UTMLink",
        back_populates="bot",
        cascade="all, delete-orphan"
    )
    required_channels: Mapped[List["RequiredChannel"]] = relationship(
        "RequiredChannel",
        back_populates="bot",
        cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        Index("idx_bot_owner_status", "owner_id", "status"),
    )


# ============= ЗЕРКАЛА =============
class MirrorBot(Base):
    """Зеркало партнёрского бота"""
    __tablename__ = "mirror_bots"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    token: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    
    # Владелец
    owner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("partners.id", ondelete="CASCADE"),
        index=True
    )
    
    # Статистика
    total_subpartners: Mapped[int] = mapped_column(Integer, default=0)
    monthly_active: Mapped[int] = mapped_column(Integer, default=0)
    total_earnings: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Статус
    status: Mapped[BotStatus] = mapped_column(
        SQLEnum(BotStatus),
        default=BotStatus.ACTIVE
    )
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, onupdate=func.now(), nullable=True)
    
    # Relationships
    owner: Mapped["Partner"] = relationship("Partner", back_populates="mirrors")


# ============= UTM ССЫЛКИ =============
class UTMLink(Base):
    """UTM ссылка для отслеживания"""
    __tablename__ = "utm_links"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bot_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("partner_bots.id", ondelete="CASCADE"),
        index=True
    )
    
    name: Mapped[str] = mapped_column(String(255))
    code: Mapped[str] = mapped_column(String(100), index=True)
    
    # Статистика
    unique_visits: Mapped[int] = mapped_column(Integer, default=0)
    total_visits: Mapped[int] = mapped_column(Integer, default=0)
    total_sales: Mapped[int] = mapped_column(Integer, default=0)
    total_revenue: Mapped[float] = mapped_column(Float, default=0.0)
    net_profit: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    # Relationships
    bot: Mapped["PartnerBot"] = relationship("PartnerBot", back_populates="utm_links")
    
    __table_args__ = (
        Index("idx_utm_bot_code", "bot_id", "code", unique=True),
    )


# ============= ВЫВОДЫ =============
class Withdrawal(Base):
    """Заявка на вывод средств"""
    __tablename__ = "withdrawals"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    partner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("partners.id", ondelete="CASCADE"),
        index=True
    )
    
    amount: Mapped[float] = mapped_column(Float)
    payment_system: Mapped[PaymentSystem] = mapped_column(SQLEnum(PaymentSystem))
    requisites: Mapped[str] = mapped_column(Text)
    
    status: Mapped[WithdrawalStatus] = mapped_column(
        SQLEnum(WithdrawalStatus),
        default=WithdrawalStatus.PENDING
    )
    
    # Данные для админа
    partner_username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    partner_commission: Mapped[int] = mapped_column(Integer)
    partner_turnover: Mapped[float] = mapped_column(Float)
    partner_total_withdrawn: Mapped[float] = mapped_column(Float)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    __table_args__ = (
        Index("idx_withdrawal_status_created", "status", "created_at"),
    )


# ============= ТРАНЗАКЦИИ =============
class Transaction(Base):
    """Транзакция"""
    __tablename__ = "transactions"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    partner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("partners.id", ondelete="CASCADE"),
        index=True
    )
    bot_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("partner_bots.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    
    type: Mapped[TransactionType] = mapped_column(SQLEnum(TransactionType))
    amount: Mapped[float] = mapped_column(Float)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Метаданные (переименовано с metadata)
    meta_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    
    __table_args__ = (
        Index("idx_transaction_partner_type_created", "partner_id", "type", "created_at"),
    )


# ============= ПОЛЬЗОВАТЕЛИ МАГАЗИНОВ =============
class ShopUser(Base):
    """Пользователь магазина"""
    __tablename__ = "shop_users"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, index=True)
    bot_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("partner_bots.id", ondelete="CASCADE"),
        index=True
    )
    
    username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    first_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Финансы
    balance: Mapped[float] = mapped_column(Float, default=0.0)
    total_spent: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Реферальная система
    referrer_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("shop_users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    referral_earnings: Mapped[float] = mapped_column(Float, default=0.0)
    
    # UTM метка
    utm_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    last_activity: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    __table_args__ = (
        Index("idx_shop_user_bot_telegram", "bot_id", "telegram_id", unique=True),
    )


# ============= ПОКУПКИ =============
class Purchase(Base):
    """Покупка в магазине"""
    __tablename__ = "purchases"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("shop_users.id", ondelete="CASCADE"),
        index=True
    )
    bot_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("partner_bots.id", ondelete="CASCADE"),
        index=True
    )
    
    product_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    
    # Данные покупки
    product_name: Mapped[str] = mapped_column(String(500))
    quantity: Mapped[int] = mapped_column(Integer)
    price: Mapped[float] = mapped_column(Float)
    total_amount: Mapped[float] = mapped_column(Float)
    
    # Оплата
    payment_system: Mapped[PaymentSystem] = mapped_column(SQLEnum(PaymentSystem))
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    
    __table_args__ = (
        Index("idx_purchase_bot_created", "bot_id", "created_at"),
    )


# ============= НАПРАВЛЕНИЯ =============
class Direction(Base):
    """Направление бизнеса"""
    __tablename__ = "directions"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type: Mapped[DirectionType] = mapped_column(SQLEnum(DirectionType), unique=True)
    
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Требования
    min_rank: Mapped[PartnerRank] = mapped_column(
        SQLEnum(PartnerRank),
        default=PartnerRank.STARTER
    )
    
    # Статус
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_frozen: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, onupdate=func.now(), nullable=True)


# ============= КАТЕГОРИИ ТОВАРОВ =============
class Category(Base):
    """Категория товаров"""
    __tablename__ = "categories"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    direction_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("directions.id", ondelete="CASCADE"),
        index=True
    )
    
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Медиа
    photo_file_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Родительская категория для подкатегорий
    parent_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    
    # Порядок отображения
    position: Mapped[int] = mapped_column(Integer, default=0)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    # Relationships
    products: Mapped[List["Product"]] = relationship(
        "Product",
        back_populates="category",
        cascade="all, delete-orphan"
    )


# ============= ТОВАРЫ =============
class Product(Base):
    """Товар"""
    __tablename__ = "products"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="CASCADE"),
        index=True
    )
    
    name: Mapped[str] = mapped_column(String(500))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Цена
    base_price: Mapped[float] = mapped_column(Float)
    
    # Количество
    min_quantity: Mapped[int] = mapped_column(Integer, default=1)
    max_quantity: Mapped[int] = mapped_column(Integer, default=1)
    is_infinite: Mapped[bool] = mapped_column(Boolean, default=False)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    
    # Медиа
    photo_file_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Статус
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Порядок отображения
    position: Mapped[int] = mapped_column(Integer, default=0)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, onupdate=func.now(), nullable=True)
    
    # Relationships
    category: Mapped["Category"] = relationship("Category", back_populates="products")


# ============= ТОВАРНЫЕ ЕДИНИЦЫ =============
class ProductItem(Base):
    """Товарная единица (для загрузки товаров)"""
    __tablename__ = "product_items"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("products.id", ondelete="CASCADE"),
        index=True
    )
    
    content: Mapped[str] = mapped_column(Text)
    is_sold: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    sold_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


# ============= ОБЯЗАТЕЛЬНЫЕ КАНАЛЫ =============
class RequiredChannel(Base):
    """Обязательная подписка на канал"""
    __tablename__ = "required_channels"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bot_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("partner_bots.id", ondelete="CASCADE"),
        index=True
    )
    
    channel_id: Mapped[int] = mapped_column(BigInteger)
    channel_username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    channel_title: Mapped[str] = mapped_column(String(500))
    
    # Настройки
    check_subscription: Mapped[bool] = mapped_column(Boolean, default=True)
    auto_remove_after_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    current_subscribers: Mapped[int] = mapped_column(Integer, default=0)
    
    # Порядок отображения
    position: Mapped[int] = mapped_column(Integer, default=0)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    # Relationships
    bot: Mapped["PartnerBot"] = relationship("PartnerBot", back_populates="required_channels")


# ============= РАССЫЛКИ =============
class Mailing(Base):
    """Рассылка"""
    __tablename__ = "mailings"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bot_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("partner_bots.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    
    name: Mapped[str] = mapped_column(String(255))
    text: Mapped[str] = mapped_column(Text)
    
    # Медиа
    media_file_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    media_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    # Кнопки
    buttons: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Планирование
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)
    
    # Статус
    is_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    sent_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


# ============= СИСТЕМНЫЕ ЛОГИ =============
class SystemLog(Base):
    """Системные логи"""
    __tablename__ = "system_logs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    event_type: Mapped[str] = mapped_column(String(100), index=True)
    partner_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    bot_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    
    description: Mapped[str] = mapped_column(Text)
    meta_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Временные метки
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    
    __table_args__ = (
        Index("idx_log_type_created", "event_type", "created_at"),
    )