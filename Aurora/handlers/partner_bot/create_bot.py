"""
AURORA Platform - Create Bot Handler
"""
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
import logging

from database.connection import db
from database.models import Partner, PartnerBot, Direction
from bot_manager import bot_manager
from keyboards.partner_keyboards import (
    get_directions_keyboard, get_direction_select_keyboard,
    get_back_button
)
from texts.partner_texts import (
    SELECT_DIRECTION, get_direction_info,
    ENTER_BOT_TOKEN, BOT_TOKEN_INVALID,
    BOT_ALREADY_EXISTS, BOT_CREATED_SUCCESS
)
from config.constants import BotStatus, DirectionType, DIRECTION_NAMES

router = Router()
logger = logging.getLogger(__name__)


class CreateBotStates(StatesGroup):
    """Состояния для создания бота"""
    selecting_direction = State()
    waiting_for_token = State()


@router.message(F.text == "➕ Создать бота 🤖")
async def start_create_bot(message: Message, state: FSMContext):
    """Начать создание бота"""
    await show_directions_list(message, state, is_callback=False)


@router.callback_query(F.data == "create_bot")
async def callback_create_bot(callback: CallbackQuery, state: FSMContext):
    """Callback создания бота"""
    await show_directions_list(callback.message, state, is_callback=True)
    await callback.answer()


async def show_directions_list(message: Message, state: FSMContext, is_callback: bool = False):
    """Показать список направлений"""
    async with db.session() as session:
        # Получаем активные направления
        stmt = select(Direction).where(
            Direction.is_active == True,
            Direction.is_frozen == False
        )
        result = await session.execute(stmt)
        directions = result.scalars().all()
        
        if not directions:
            text = "⚠️ На данный момент нет доступных направлений."
            if is_callback:
                await message.edit_text(text, reply_markup=get_back_button("main_menu"))
            else:
                await message.answer(text)
            return
        
        # Проверяем ранг партнёра для доступа
        user_id = message.from_user.id if not is_callback else message.chat.id
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            text = "❌ Профиль не найден. Используйте /start"
            if is_callback:
                await message.edit_text(text)
            else:
                await message.answer(text)
            return
        
        # Фильтруем направления по рангу
        available_directions = []
        for direction in directions:
            # Проверяем требование по рангу
            from config.constants import RANK_REQUIREMENTS
            partner_rank_level = list(RANK_REQUIREMENTS.keys()).index(partner.rank)
            required_rank_level = list(RANK_REQUIREMENTS.keys()).index(direction.min_rank)
            
            if partner_rank_level >= required_rank_level:
                available_directions.append((direction.id, direction.name))
        
        if not available_directions:
            text = (
                "⚠️ У вас пока нет доступа ни к одному направлению.\n\n"
                "Повышайте ранг для получения доступа!"
            )
            if is_callback:
                await message.edit_text(text, reply_markup=get_back_button("main_menu"))
            else:
                await message.answer(text)
            return
        
        text = SELECT_DIRECTION
        keyboard = get_directions_keyboard(available_directions)
        
        if is_callback:
            await message.edit_text(text, reply_markup=keyboard)
        else:
            await message.answer(text, reply_markup=keyboard)
        
        await state.set_state(CreateBotStates.selecting_direction)


@router.callback_query(F.data.startswith("direction:"), CreateBotStates.selecting_direction)
async def show_direction_info(callback: CallbackQuery, state: FSMContext):
    """Показать информацию о направлении"""
    direction_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(Direction).where(Direction.id == direction_id)
        result = await session.execute(stmt)
        direction = result.scalar_one_or_none()
        
        if not direction:
            await callback.answer("❌ Направление не найдено", show_alert=True)
            return
        
        text = get_direction_info(direction.name, direction.description or "")
        
        await callback.message.edit_text(
            text,
            reply_markup=get_direction_select_keyboard(direction_id)
        )
        await callback.answer()


@router.callback_query(F.data.startswith("select_direction:"))
async def select_direction(callback: CallbackQuery, state: FSMContext):
    """Выбрать направление"""
    direction_id = int(callback.data.split(":")[1])
    
    await state.update_data(direction_id=direction_id)
    await state.set_state(CreateBotStates.waiting_for_token)
    
    await callback.message.edit_text(
        ENTER_BOT_TOKEN,
        reply_markup=get_back_button("create_bot")
    )
    await callback.answer()


@router.message(CreateBotStates.waiting_for_token)
async def process_bot_token(message: Message, state: FSMContext):
    """Обработка токена бота"""
    token = message.text.strip()
    user_id = message.from_user.id
    
    # Проверяем токен
    try:
        test_bot = Bot(token=token)
        bot_info = await test_bot.get_me()
        bot_username = bot_info.username
        bot_name = bot_info.first_name
        await test_bot.session.close()
    except Exception as e:
        await message.answer(BOT_TOKEN_INVALID)
        return
    
    # Проверяем, не используется ли уже этот бот
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.token == token)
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
            await state.clear()
            return
        
        # Получаем направление
        data = await state.get_data()
        direction_id = data.get("direction_id")
        
        stmt = select(Direction).where(Direction.id == direction_id)
        result = await session.execute(stmt)
        direction = result.scalar_one_or_none()
        
        if not direction:
            await message.answer("❌ Направление не найдено")
            await state.clear()
            return
        
        # Создаём бота
        new_bot = PartnerBot(
            token=token,
            username=bot_username,
            owner_id=partner.id,
            direction=direction.type,
            markup=100,  # Наценка по умолчанию
            status=BotStatus.ACTIVE,
            bot_name=bot_name
        )
        
        session.add(new_bot)
        await session.commit()
        
        # Запускаем бота через менеджер
        logger.info(f"Starting bot @{bot_username}...")
        bot_started = await bot_manager.start_bot(new_bot.id, token, bot_username)
        
        if not bot_started:
            text = (
                "⚠️ <b>Бот создан, но не удалось запустить</b>\n\n"
                f"🤖 Бот: @{bot_username}\n"
                f"⚜️ Направление: {direction.name}\n\n"
                "Обратитесь в поддержку для помощи."
            )
        else:
            text = (
                BOT_CREATED_SUCCESS +
                f"\n\n🤖 Бот: @{bot_username}\n"
                f"⚜️ Направление: {direction.name}\n\n"
                "✅ Бот успешно запущен и готов к работе!\n\n"
                "Теперь вы можете настроить его в разделе «Мои боты»"
            )
        
        await message.answer(text)
        
        # Логирование
        from config.settings import settings
        log_text = (
            "🤖 <b>Новый бот создан</b>\n\n"
            f"Партнёр: @{partner.username or partner.telegram_id}\n"
            f"Бот: @{bot_username}\n"
            f"Направление: {direction.name}"
        )
        
        try:
            log_bot = Bot(token=settings.MAIN_BOT_TOKEN)
            await log_bot.send_message(settings.LOGS_CHAT_ID, log_text)
            await log_bot.session.close()
        except Exception as e:
            import logging
            logging.error(f"Error sending log: {e}")
    
    await state.clear()