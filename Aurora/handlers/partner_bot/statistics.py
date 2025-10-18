"""
AURORA Platform - Statistics Handler
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select, func
from datetime import datetime, timedelta

from database.connection import db
from database.models import Partner, Transaction, Purchase, ShopUser, PartnerBot
from keyboards.partner_keyboards import get_stats_period_keyboard
from texts.partner_texts import get_general_stats_text
from config.constants import StatsPeriod, STATS_PERIOD_NAMES, TransactionType
from config.settings import settings

router = Router()


def get_period_dates(period: StatsPeriod) -> tuple[datetime, datetime]:
    """Получить даты для периода"""
    now = datetime.now(settings.tz)
    
    if period == StatsPeriod.DAY:
        start = now - timedelta(days=1)
    elif period == StatsPeriod.THREE_DAYS:
        start = now - timedelta(days=3)
    elif period == StatsPeriod.WEEK:
        start = now - timedelta(weeks=1)
    elif period == StatsPeriod.TWO_WEEKS:
        start = now - timedelta(weeks=2)
    elif period == StatsPeriod.MONTH:
        start = now - timedelta(days=30)
    elif period == StatsPeriod.THREE_MONTHS:
        start = now - timedelta(days=90)
    elif period == StatsPeriod.SIX_MONTHS:
        start = now - timedelta(days=180)
    elif period == StatsPeriod.YEAR:
        start = now - timedelta(days=365)
    else:  # ALL_TIME
        start = datetime(2020, 1, 1)
    
    return start, now


@router.message(F.text == "📊 Статистика")
async def show_statistics(message: Message):
    """Показать статистику"""
    await show_stats_for_period(message, StatsPeriod.DAY, is_callback=False)


@router.callback_query(F.data.startswith("stats_period:"))
async def change_stats_period(callback: CallbackQuery):
    """Изменить период статистики"""
    period_value = callback.data.split(":")[1]
    period = StatsPeriod(period_value)
    
    await show_stats_for_period(callback.message, period, is_callback=True)
    await callback.answer()


async def show_stats_for_period(message: Message, period: StatsPeriod, is_callback: bool = False):
    """Показать статистику за период"""
    user_id = message.from_user.id if not is_callback else message.chat.id
    
    async with db.session() as session:
        # Получаем партнёра
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            if is_callback:
                await message.edit_text("❌ Профиль не найден")
            else:
                await message.answer("❌ Профиль не найден")
            return
        
        # Получаем даты периода
        start_date, end_date = get_period_dates(period)
        
        # Получаем все боты партнёра
        stmt = select(PartnerBot).where(PartnerBot.owner_id == partner.id)
        result = await session.execute(stmt)
        partner_bots = result.scalars().all()
        bot_ids = [bot.id for bot in partner_bots]
        
        # Статистика покупок
        if bot_ids:
            stmt = select(
                func.sum(Purchase.total_amount).label('revenue'),
                func.count(Purchase.id).label('sales_count')
            ).where(
                Purchase.bot_id.in_(bot_ids),
                Purchase.created_at >= start_date,
                Purchase.created_at <= end_date
            )
            result = await session.execute(stmt)
            purchase_stats = result.first()
            
            revenue = purchase_stats.revenue or 0
            sales_count = purchase_stats.sales_count or 0
            
            # Средний чек
            avg_check = revenue / sales_count if sales_count > 0 else 0
            
            # Чистая прибыль партнёра (его доля с продаж)
            net_profit = revenue * (partner.get_commission() / 100)
            
            # Новые пользователи
            stmt = select(func.count(ShopUser.id)).where(
                ShopUser.bot_id.in_(bot_ids),
                ShopUser.created_at >= start_date,
                ShopUser.created_at <= end_date
            )
            result = await session.execute(stmt)
            new_users = result.scalar() or 0
        else:
            revenue = 0
            net_profit = 0
            sales_count = 0
            avg_check = 0
            new_users = 0
        
        # Доход с субпартнёров
        stmt = select(func.sum(Transaction.amount)).where(
            Transaction.partner_id == partner.id,
            Transaction.type == TransactionType.SUBPARTNER_INCOME,
            Transaction.created_at >= start_date,
            Transaction.created_at <= end_date
        )
        result = await session.execute(stmt)
        subpartner_income = result.scalar() or 0
        
        # Новые субпартнёры
        stmt = select(func.count(Partner.id)).where(
            Partner.referrer_id == partner.id,
            Partner.created_at >= start_date,
            Partner.created_at <= end_date
        )
        result = await session.execute(stmt)
        new_subpartners = result.scalar() or 0
        
        # Формируем текст
        period_name = STATS_PERIOD_NAMES[period]
        text = get_general_stats_text(
            period_name=period_name,
            revenue=revenue,
            net_profit=net_profit,
            sales_count=sales_count,
            avg_check=avg_check,
            subpartner_income=subpartner_income,
            new_users=new_users,
            new_subpartners=new_subpartners
        )
        
        keyboard = get_stats_period_keyboard(period)
        
        if is_callback:
            await message.edit_text(text, reply_markup=keyboard)
        else:
            await message.answer(text, reply_markup=keyboard)