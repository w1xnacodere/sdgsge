"""
AURORA Platform - Subpartnership Handler
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select, func
from datetime import datetime, timedelta

from database.connection import db
from database.models import Partner, MirrorBot
from keyboards.partner_keyboards import (
    get_subpartnership_menu, get_mirrors_menu,
    get_mirror_list_keyboard, get_mirror_management_keyboard,
    get_back_button, get_confirmation_keyboard
)
from texts.partner_texts import (
    get_subpartnership_text, MIRRORS_TEXT, get_mirror_info_text,
    ENTER_BOT_TOKEN, BOT_TOKEN_INVALID, BOT_ALREADY_EXISTS, BOT_CREATED_SUCCESS
)
from config.settings import settings
from config.constants import BotStatus

router = Router()


class MirrorStates(StatesGroup):
    """Состояния для создания зеркала"""
    waiting_for_token = State()


@router.callback_query(F.data == "subpartnership")
async def show_subpartnership(callback: CallbackQuery):
    """Показать субпартнёрство"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        # Реферальная ссылка
        bot_username = (await callback.bot.get_me()).username
        ref_link = f"https://t.me/{bot_username}?start=ref_u{partner.id}"
        
        # Получаем субпартнёров
        stmt = select(Partner).where(Partner.referrer_id == partner.id)
        result = await session.execute(stmt)
        subpartners = result.scalars().all()
        
        total_subpartners = len(subpartners)
        
        # Активные за месяц
        month_ago = datetime.now() - timedelta(days=30)
        stmt = select(func.count(Partner.id)).where(
            Partner.referrer_id == partner.id,
            Partner.updated_at >= month_ago
        )
        result = await session.execute(stmt)
        active_monthly = result.scalar() or 0
        
        # Общий доход субпартнёров (их оборот)
        subpartner_ids = [sp.id for sp in subpartners]
        if subpartner_ids:
            stmt = select(func.sum(Partner.total_turnover)).where(
                Partner.id.in_(subpartner_ids)
            )
            result = await session.execute(stmt)
            subpartner_revenue = result.scalar() or 0
        else:
            subpartner_revenue = 0
        
        # Мой доход с субпартнёров
        my_earnings = partner.subpartner_earnings
        
        # Топ субпартнёров
        top_subpartners = sorted(
            [(sp.username or f"ID{sp.telegram_id}", sp.total_turnover) for sp in subpartners],
            key=lambda x: x[1],
            reverse=True
        )[:3]
        
        text = get_subpartnership_text(
            ref_link=ref_link,
            total_subpartners=total_subpartners,
            active_monthly=active_monthly,
            subpartner_revenue=subpartner_revenue,
            my_earnings=my_earnings,
            top_subpartners=top_subpartners
        )
        
        await callback.message.edit_text(text, reply_markup=get_subpartnership_menu())
        await callback.answer()


@router.callback_query(F.data == "mirrors")
async def show_mirrors(callback: CallbackQuery):
    """Показать раздел зеркал"""
    await callback.message.edit_text(
        MIRRORS_TEXT,
        reply_markup=get_mirrors_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "create_mirror")
async def create_mirror_start(callback: CallbackQuery, state: FSMContext):
    """Начать создание зеркала"""
    await callback.message.edit_text(
        ENTER_BOT_TOKEN,
        reply_markup=get_back_button("mirrors")
    )
    await state.set_state(MirrorStates.waiting_for_token)
    await callback.answer()


@router.message(MirrorStates.waiting_for_token)
async def process_mirror_token(message: Message, state: FSMContext):
    """Обработка токена зеркала"""
    token = message.text.strip()
    user_id = message.from_user.id
    
    # Проверяем токен
    try:
        from aiogram import Bot
        test_bot = Bot(token=token)
        bot_info = await test_bot.get_me()
        bot_username = bot_info.username
        await test_bot.session.close()
    except Exception:
        await message.answer(BOT_TOKEN_INVALID)
        return
    
    async with db.session() as session:
        # Проверяем, не используется ли уже этот бот
        stmt = select(MirrorBot).where(MirrorBot.token == token)
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            await message.answer(BOT_ALREADY_EXISTS)
            return
        
        # Получаем партнёра
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await message.answer("❌ Профиль не найден")
            return
        
        # Создаём зеркало
        mirror = MirrorBot(
            token=token,
            username=bot_username,
            owner_id=partner.id,
            status=BotStatus.ACTIVE
        )
        
        session.add(mirror)
        await session.commit()
        
        # TODO: Запустить зеркало
        # Это нужно сделать в отдельном сервисе bot_manager
        
        await message.answer(
            BOT_CREATED_SUCCESS + f"\n\nЗеркало: @{bot_username}",
            reply_markup=get_mirrors_menu()
        )
    
    await state.clear()


@router.callback_query(F.data == "my_mirrors")
async def show_my_mirrors(callback: CallbackQuery):
    """Показать мои зеркала"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        # Получаем зеркала
        stmt = select(MirrorBot).where(
            MirrorBot.owner_id == partner.id,
            MirrorBot.status != BotStatus.DELETED
        )
        result = await session.execute(stmt)
        mirrors = result.scalars().all()
        
        if not mirrors:
            text = "У вас нет созданных зеркал.\n\nСоздайте первое зеркало для привлечения субпартнёров!"
            await callback.message.edit_text(text, reply_markup=get_mirrors_menu())
        else:
            mirrors_list = [(m.id, m.username) for m in mirrors]
            text = "🪞 <b>Ваши зеркала</b>\n\nВыберите зеркало для просмотра статистики:"
            await callback.message.edit_text(
                text,
                reply_markup=get_mirror_list_keyboard(mirrors_list)
            )
        
        await callback.answer()


@router.callback_query(F.data.startswith("mirror:"))
async def show_mirror_info(callback: CallbackQuery):
    """Показать информацию о зеркале"""
    mirror_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(MirrorBot).where(MirrorBot.id == mirror_id)
        result = await session.execute(stmt)
        mirror = result.scalar_one_or_none()
        
        if not mirror:
            await callback.answer("❌ Зеркало не найдено", show_alert=True)
            return
        
        text = get_mirror_info_text(
            username=mirror.username,
            total_subpartners=mirror.total_subpartners,
            monthly_active=mirror.monthly_active,
            total_earnings=mirror.total_earnings
        )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_mirror_management_keyboard(mirror_id)
        )
        await callback.answer()


@router.callback_query(F.data.startswith("delete_mirror:"))
async def delete_mirror(callback: CallbackQuery):
    """Удалить зеркало"""
    mirror_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(MirrorBot).where(MirrorBot.id == mirror_id)
        result = await session.execute(stmt)
        mirror = result.scalar_one_or_none()
        
        if not mirror:
            await callback.answer("❌ Зеркало не найдено", show_alert=True)
            return
        
        # Помечаем как удалённое
        mirror.status = BotStatus.DELETED
        await session.commit()
        
        # TODO: Остановить бота зеркала
        
        await callback.answer("✅ Зеркало удалено", show_alert=True)
        await callback.message.edit_text(
            "✅ <b>Зеркало успешно удалено</b>",
            reply_markup=get_back_button("my_mirrors")
        )