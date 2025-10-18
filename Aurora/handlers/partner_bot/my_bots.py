"""
AURORA Platform - My Bots Handler
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select, func
from datetime import datetime, timedelta

from database.connection import db
from database.models import Partner, PartnerBot, Purchase, ShopUser, UTMLink
from keyboards.partner_keyboards import (
    get_my_bots_keyboard, get_bot_management_keyboard,
    get_bot_settings_keyboard, get_stats_period_keyboard,
    get_markup_keyboard, get_utm_menu_keyboard, get_utm_list_keyboard,
    get_utm_management_keyboard, get_mailings_menu_keyboard,
    get_back_button, get_confirmation_keyboard
)
from texts.partner_texts import (
    NO_BOTS_CREATED, get_bot_info_text, get_bot_stats_text,
    get_markup_text, get_utm_section_text, get_utm_link_stats,
    CONFIRM_DELETE_BOT
)
from utils.formatters import format_date
from config.constants import (
    BotStatus, DirectionType, DIRECTION_NAMES,
    StatsPeriod, STATS_PERIOD_NAMES
)

router = Router()


class BotStates(StatesGroup):
    """Состояния для управления ботом"""
    waiting_for_custom_markup = State()
    waiting_for_utm_name = State()
    waiting_for_utm_code = State()
    waiting_for_delete_confirmation = State()


def get_period_dates(period: StatsPeriod) -> tuple[datetime, datetime]:
    """Получить даты для периода"""
    from config.settings import settings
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


@router.message(F.text == "🤖 Мои боты")
async def show_my_bots(message: Message):
    """Показать мои боты"""
    user_id = message.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await message.answer("❌ Профиль не найден. Используйте /start")
            return
        
        # Получаем боты
        stmt = select(PartnerBot).where(
            PartnerBot.owner_id == partner.id,
            PartnerBot.status != BotStatus.DELETED
        )
        result = await session.execute(stmt)
        bots = result.scalars().all()
        
        if not bots:
            await message.answer(
                NO_BOTS_CREATED,
                reply_markup=get_my_bots_keyboard([])
            )
        else:
            bots_list = [(bot.id, bot.username) for bot in bots]
            text = "🤖 <b>Ваши боты</b>\n\nВыберите бота для управления:"
            await message.answer(text, reply_markup=get_my_bots_keyboard(bots_list))


@router.callback_query(F.data == "my_bots")
async def callback_my_bots(callback: CallbackQuery):
    """Callback мои боты"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        # Получаем боты
        stmt = select(PartnerBot).where(
            PartnerBot.owner_id == partner.id,
            PartnerBot.status != BotStatus.DELETED
        )
        result = await session.execute(stmt)
        bots = result.scalars().all()
        
        if not bots:
            await callback.message.edit_text(
                NO_BOTS_CREATED,
                reply_markup=get_my_bots_keyboard([])
            )
        else:
            bots_list = [(bot.id, bot.username) for bot in bots]
            text = "🤖 <b>Ваши боты</b>\n\nВыберите бота для управления:"
            await callback.message.edit_text(text, reply_markup=get_my_bots_keyboard(bots_list))
        
        await callback.answer()


@router.callback_query(F.data.startswith("bot:"))
async def show_bot_info(callback: CallbackQuery):
    """Показать информацию о боте"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await callback.answer("❌ Бот не найден", show_alert=True)
            return
        
        text = get_bot_info_text(
            username=bot.username,
            status=bot.status.value,
            direction=DIRECTION_NAMES.get(bot.direction, "Неизвестно"),
            users_count=bot.total_users,
            markup=bot.markup,
            created_at=format_date(bot.created_at)
        )
        
        await callback.message.edit_text(text, reply_markup=get_bot_management_keyboard(bot_id))
        await callback.answer()


# ============= СТАТИСТИКА БОТА =============
@router.callback_query(F.data.startswith("bot_stats:"))
async def show_bot_stats(callback: CallbackQuery):
    """Показать статистику бота"""
    bot_id = int(callback.data.split(":")[1])
    await show_bot_stats_for_period(callback.message, bot_id, StatsPeriod.DAY, is_callback=True)
    await callback.answer()


@router.callback_query(F.data.startswith("bot_stats_period:"))
async def change_bot_stats_period(callback: CallbackQuery):
    """Изменить период статистики бота"""
    parts = callback.data.split(":")
    bot_id = int(parts[1])
    period = StatsPeriod(parts[2])
    
    await show_bot_stats_for_period(callback.message, bot_id, period, is_callback=True)
    await callback.answer()


async def show_bot_stats_for_period(message: Message, bot_id: int, period: StatsPeriod, is_callback: bool = False):
    """Показать статистику бота за период"""
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            return
        
        # Получаем даты периода
        start_date, end_date = get_period_dates(period)
        
        # Статистика покупок
        stmt = select(
            func.sum(Purchase.total_amount).label('revenue'),
            func.count(Purchase.id).label('sales_count')
        ).where(
            Purchase.bot_id == bot_id,
            Purchase.created_at >= start_date,
            Purchase.created_at <= end_date
        )
        result = await session.execute(stmt)
        purchase_stats = result.first()
        
        revenue = purchase_stats.revenue or 0
        sales_count = purchase_stats.sales_count or 0
        avg_check = revenue / sales_count if sales_count > 0 else 0
        
        # Чистая прибыль (с учётом наценки)
        net_profit = revenue * (bot.markup / 100)
        
        # Новые пользователи
        stmt = select(func.count(ShopUser.id)).where(
            ShopUser.bot_id == bot_id,
            ShopUser.created_at >= start_date,
            ShopUser.created_at <= end_date
        )
        result = await session.execute(stmt)
        new_users = result.scalar() or 0
        
        period_name = STATS_PERIOD_NAMES[period]
        text = get_bot_stats_text(
            username=bot.username,
            period_name=period_name,
            revenue=revenue,
            net_profit=net_profit,
            sales_count=sales_count,
            avg_check=avg_check,
            new_users=new_users
        )
        
        # Клавиатура с периодами
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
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
            for p in row:
                text_btn = STATS_PERIOD_NAMES[p]
                if p == period:
                    text_btn = f"• {text_btn} •"
                buttons.append(
                    InlineKeyboardButton(
                        text=text_btn,
                        callback_data=f"bot_stats_period:{bot_id}:{p.value}"
                    )
                )
            builder.row(*buttons)
        
        builder.row(InlineKeyboardButton(text="‹ Назад", callback_data=f"bot:{bot_id}"))
        
        if is_callback:
            await message.edit_text(text, reply_markup=builder.as_markup())
        else:
            await message.answer(text, reply_markup=builder.as_markup())


# ============= НАЦЕНКА =============
@router.callback_query(F.data.startswith("bot_markup:"))
async def show_bot_markup(callback: CallbackQuery):
    """Показать наценку бота"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await callback.answer("❌ Бот не найден", show_alert=True)
            return
        
        text = get_markup_text(bot.markup, bot.username)
        
        await callback.message.edit_text(text, reply_markup=get_markup_keyboard(bot_id))
        await callback.answer()


@router.callback_query(F.data.startswith("set_markup:"))
async def set_markup(callback: CallbackQuery):
    """Установить наценку"""
    parts = callback.data.split(":")
    bot_id = int(parts[1])
    markup = int(parts[2])
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await callback.answer("❌ Бот не найден", show_alert=True)
            return
        
        bot.markup = markup
        await session.commit()
        
        await callback.answer(f"✅ Наценка установлена: {markup}%", show_alert=True)
        await show_bot_markup(callback)


@router.callback_query(F.data.startswith("custom_markup:"))
async def custom_markup_start(callback: CallbackQuery, state: FSMContext):
    """Запросить кастомную наценку"""
    bot_id = int(callback.data.split(":")[1])
    
    await state.update_data(bot_id=bot_id)
    await state.set_state(BotStates.waiting_for_custom_markup)
    
    text = (
        "💹 <b>Введите свою наценку</b>\n\n"
        "Укажите процент от 1% до 3000%\n"
        "Например: <code>150</code>"
    )
    
    await callback.message.edit_text(text, reply_markup=get_back_button(f"bot_markup:{bot_id}"))
    await callback.answer()


@router.message(BotStates.waiting_for_custom_markup)
async def process_custom_markup(message: Message, state: FSMContext):
    """Обработка кастомной наценки"""
    try:
        markup = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Неверный формат. Введите число:")
        return
    
    if markup < 1 or markup > 3000:
        await message.answer("❌ Наценка должна быть от 1% до 3000%")
        return
    
    data = await state.get_data()
    bot_id = data.get("bot_id")
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await message.answer("❌ Бот не найден")
            await state.clear()
            return
        
        bot.markup = markup
        await session.commit()
        
        text = get_markup_text(bot.markup, bot.username)
        await message.answer(
            f"✅ Наценка установлена: {markup}%\n\n" + text,
            reply_markup=get_markup_keyboard(bot_id)
        )
    
    await state.clear()


# ============= UTM ССЫЛКИ =============
@router.callback_query(F.data.startswith("bot_utm:"))
async def show_bot_utm(callback: CallbackQuery):
    """Показать UTM ссылки"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        # Считаем количество UTM ссылок
        stmt = select(func.count(UTMLink.id)).where(UTMLink.bot_id == bot_id)
        result = await session.execute(stmt)
        total_links = result.scalar() or 0
        
        text = get_utm_section_text(total_links)
        
        await callback.message.edit_text(text, reply_markup=get_utm_menu_keyboard(bot_id))
        await callback.answer()


@router.callback_query(F.data.startswith("utm_list:"))
async def show_utm_list(callback: CallbackQuery):
    """Показать список UTM ссылок"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(UTMLink).where(UTMLink.bot_id == bot_id)
        result = await session.execute(stmt)
        utm_links = result.scalars().all()
        
        if not utm_links:
            text = "У вас нет созданных UTM ссылок.\n\nСоздайте первую ссылку для отслеживания трафика!"
            await callback.message.edit_text(text, reply_markup=get_utm_menu_keyboard(bot_id))
        else:
            utm_list = [(utm.id, utm.name) for utm in utm_links]
            text = "🔗 <b>Ваши UTM ссылки</b>\n\nВыберите ссылку для просмотра статистики:"
            await callback.message.edit_text(text, reply_markup=get_utm_list_keyboard(bot_id, utm_list))
        
        await callback.answer()


@router.callback_query(F.data.startswith("create_utm:"))
async def create_utm_start(callback: CallbackQuery, state: FSMContext):
    """Начать создание UTM"""
    bot_id = int(callback.data.split(":")[1])
    
    await state.update_data(bot_id=bot_id)
    await state.set_state(BotStates.waiting_for_utm_name)
    
    text = "📝 <b>Введите название UTM ссылки</b>\n\n<i>Это название будет видно только вам</i>"
    
    await callback.message.edit_text(text, reply_markup=get_back_button(f"bot_utm:{bot_id}"))
    await callback.answer()


@router.message(BotStates.waiting_for_utm_name)
async def process_utm_name(message: Message, state: FSMContext):
    """Обработка названия UTM"""
    name = message.text.strip()
    
    await state.update_data(utm_name=name)
    await state.set_state(BotStates.waiting_for_utm_code)
    
    text = (
        "🔗 <b>Введите код ссылки</b>\n\n"
        "Используйте латиницу и цифры\n"
        "Например: <code>instagram2024</code> или <code>youtube_promo</code>"
    )
    
    await message.answer(text)


@router.message(BotStates.waiting_for_utm_code)
async def process_utm_code(message: Message, state: FSMContext):
    """Обработка кода UTM"""
    code = message.text.strip()
    
    # Проверка на латиницу
    if not code.replace("_", "").replace("-", "").isalnum():
        await message.answer("❌ Используйте только латиницу, цифры, _ и -")
        return
    
    data = await state.get_data()
    bot_id = data.get("bot_id")
    utm_name = data.get("utm_name")
    
    async with db.session() as session:
        # Проверяем уникальность кода
        stmt = select(UTMLink).where(
            UTMLink.bot_id == bot_id,
            UTMLink.code == code
        )
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            await message.answer("❌ Этот код уже используется. Введите другой:")
            return
        
        # Создаём UTM
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await message.answer("❌ Бот не найден")
            await state.clear()
            return
        
        utm = UTMLink(
            bot_id=bot_id,
            name=utm_name,
            code=code
        )
        
        session.add(utm)
        await session.commit()
        
        link = f"https://t.me/{bot.username}?start=utm{code}"
        
        text = (
            "✅ <b>UTM ссылка создана!</b>\n\n"
            f"Название: <b>{utm_name}</b>\n"
            f"Ссылка: <code>{link}</code>\n\n"
            "Используйте эту ссылку для отслеживания переходов и продаж."
        )
        
        await message.answer(text, reply_markup=get_utm_menu_keyboard(bot_id))
    
    await state.clear()


# ============= НАСТРОЙКИ БОТА =============
@router.callback_query(F.data.startswith("bot_settings:"))
async def show_bot_settings(callback: CallbackQuery):
    """Показать настройки бота"""
    bot_id = int(callback.data.split(":")[1])
    
    text = "⚙️ <b>Настройки бота</b>\n\nВыберите раздел:"
    await callback.message.edit_text(text, reply_markup=get_bot_settings_keyboard(bot_id))
    await callback.answer()


@router.callback_query(F.data.startswith("bot_modules:"))
async def show_bot_modules(callback: CallbackQuery):
    """Модули (заглушка)"""
    bot_id = int(callback.data.split(":")[1])
    
    text = "🗂 <b>Модули</b>\n\n⚠️ Раздел находится в разработке"
    await callback.message.edit_text(text, reply_markup=get_back_button(f"bot:{bot_id}"))
    await callback.answer()


# Остальные настройки бота (рассылки, обязательная подписка и т.д.) будут в отдельных файлах