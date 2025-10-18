"""
AURORA Platform - Bot Settings Handler
Настройки бота: статус, обязательная подписка, приветствие, кастомные кнопки
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select

from database.connection import db
from database.models import PartnerBot, RequiredChannel
from keyboards.partner_keyboards import get_bot_settings_keyboard, get_back_button
from config.constants import BotStatus, MAX_REQUIRED_CHANNELS
from services.bot_manager import bot_manager

router = Router()


class BotSettingsStates(StatesGroup):
    """Состояния для настроек бота"""
    waiting_for_channel = State()
    waiting_for_greeting_text = State()
    waiting_for_custom_button_name = State()
    waiting_for_custom_button_text = State()


# ============= СТАТУС БОТА =============
@router.callback_query(F.data.startswith("bot_status:"))
async def show_bot_status(callback: CallbackQuery):
    """Показать статус бота"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await callback.answer("❌ Бот не найден", show_alert=True)
            return
        
        status_emoji = "🟢" if bot.status == BotStatus.ACTIVE else "🔴"
        status_text = "Активен" if bot.status == BotStatus.ACTIVE else "Неактивен"
        
        text = (
            f"🔘 <b>Статус бота</b>\n\n"
            f"Бот: @{bot.username}\n"
            f"Текущий статус: {status_emoji} <b>{status_text}</b>\n\n"
        )
        
        if bot.status == BotStatus.ACTIVE:
            text += "Бот работает и принимает пользователей."
        else:
            text += "Бот остановлен и не принимает пользователей."
        
        # Кнопки управления
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
        builder = InlineKeyboardBuilder()
        
        if bot.status == BotStatus.ACTIVE:
            builder.row(
                InlineKeyboardButton(text="⏸ Остановить бота", callback_data=f"stop_bot:{bot_id}")
            )
        else:
            builder.row(
                InlineKeyboardButton(text="▶️ Запустить бота", callback_data=f"start_bot:{bot_id}")
            )
        
        builder.row(
            InlineKeyboardButton(text="🗑 Удалить бота", callback_data=f"confirm_delete_bot:{bot_id}")
        )
        builder.row(
            InlineKeyboardButton(text="‹ Назад", callback_data=f"bot_settings:{bot_id}")
        )
        
        await callback.message.edit_text(text, reply_markup=builder.as_markup())
        await callback.answer()


@router.callback_query(F.data.startswith("stop_bot:"))
async def stop_bot(callback: CallbackQuery):
    """Остановить бота"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await callback.answer("❌ Бот не найден", show_alert=True)
            return
        
        # Останавливаем бота
        bot.status = BotStatus.INACTIVE
        await session.commit()
        
        # Останавливаем через менеджер
        await bot_manager.stop_bot(bot_id)
        
        await callback.answer("✅ Бот остановлен", show_alert=True)
        
        # Обновляем отображение
        from aiogram.types import CallbackQuery as CQ
        fake = type('obj', (object,), {
            'data': f'bot_status:{bot_id}',
            'message': callback.message,
            'answer': callback.answer,
            'bot': callback.bot,
            'from_user': callback.from_user
        })()
        await show_bot_status(fake)


@router.callback_query(F.data.startswith("start_bot:"))
async def start_bot(callback: CallbackQuery):
    """Запустить бота"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await callback.answer("❌ Бот не найден", show_alert=True)
            return
        
        # Запускаем бота
        bot.status = BotStatus.ACTIVE
        await session.commit()
        
        # Запускаем через менеджер
        success = await bot_manager.start_bot(bot.id, bot.token, bot.username)
        
        if success:
            await callback.answer("✅ Бот запущен", show_alert=True)
        else:
            await callback.answer("❌ Ошибка запуска бота", show_alert=True)
            return
        
        # Обновляем отображение
        from aiogram.types import CallbackQuery as CQ
        fake = type('obj', (object,), {
            'data': f'bot_status:{bot_id}',
            'message': callback.message,
            'answer': callback.answer,
            'bot': callback.bot,
            'from_user': callback.from_user
        })()
        await show_bot_status(fake)


@router.callback_query(F.data.startswith("confirm_delete_bot:"))
async def confirm_delete_bot(callback: CallbackQuery):
    """Подтверждение удаления бота"""
    bot_id = int(callback.data.split(":")[1])
    
    text = (
        "⚠️ <b>ВНИМАНИЕ!</b>\n\n"
        "Вы действительно хотите удалить бота?\n\n"
        "Это действие <b>НЕОБРАТИМО</b>:\n"
        "▫️ Бот будет полностью остановлен\n"
        "▫️ Все настройки будут удалены\n"
        "▫️ Статистика будет сохранена\n\n"
        "Введите <code>УДАЛИТЬ</code> для подтверждения"
    )
    
    await callback.message.edit_text(text, reply_markup=get_back_button(f"bot_status:{bot_id}"))
    await callback.answer()


# ============= ОБЯЗАТЕЛЬНАЯ ПОДПИСКА =============
@router.callback_query(F.data.startswith("bot_required_sub:"))
async def show_required_subscription(callback: CallbackQuery):
    """Показать обязательную подписку"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await callback.answer("❌ Бот не найден", show_alert=True)
            return
        
        # Получаем каналы
        stmt = select(RequiredChannel).where(
            RequiredChannel.bot_id == bot_id
        ).order_by(RequiredChannel.position)
        result = await session.execute(stmt)
        channels = result.scalars().all()
        
        text = (
            f"📢 <b>Обязательная подписка</b>\n\n"
            f"Бот: @{bot.username}\n\n"
        )
        
        if channels:
            text += f"Добавлено каналов: <b>{len(channels)}/{MAX_REQUIRED_CHANNELS}</b>\n\n"
            
            for i, channel in enumerate(channels, 1):
                check_emoji = "✅" if channel.check_subscription else "👁"
                text += f"{i}. {check_emoji} <b>{channel.channel_title}</b>\n"
                if channel.channel_username:
                    text += f"   @{channel.channel_username}\n"
                if channel.auto_remove_after_count:
                    text += f"   Удалится после: {channel.auto_remove_after_count} подписчиков\n"
                text += "\n"
        else:
            text += "❌ Каналы не добавлены\n\n"
        
        text += (
            "Пользователи должны будут подписаться на все каналы "
            "для доступа к боту."
        )
        
        # Кнопки
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
        builder = InlineKeyboardBuilder()
        
        if len(channels) < MAX_REQUIRED_CHANNELS:
            builder.row(
                InlineKeyboardButton(text="➕ Добавить канал", callback_data=f"add_channel:{bot_id}")
            )
        
        if channels:
            builder.row(
                InlineKeyboardButton(text="🗑 Управление каналами", callback_data=f"manage_channels:{bot_id}")
            )
        
        builder.row(
            InlineKeyboardButton(text="‹ Назад", callback_data=f"bot_settings:{bot_id}")
        )
        
        await callback.message.edit_text(text, reply_markup=builder.as_markup())
        await callback.answer()


@router.callback_query(F.data.startswith("add_channel:"))
async def add_channel_start(callback: CallbackQuery, state: FSMContext):
    """Начать добавление канала"""
    bot_id = int(callback.data.split(":")[1])
    
    await state.update_data(bot_id=bot_id)
    await state.set_state(BotSettingsStates.waiting_for_channel)
    
    text = (
        "📢 <b>Добавление канала</b>\n\n"
        "Отправьте одно из:\n"
        "▫️ @username канала\n"
        "▫️ ID канала (например: -1001234567890)\n"
        "▫️ Перешлите любое сообщение из канала\n\n"
        "<i>Бот должен быть администратором в канале!</i>"
    )
    
    await callback.message.edit_text(text, reply_markup=get_back_button(f"bot_required_sub:{bot_id}"))
    await callback.answer()


@router.message(BotSettingsStates.waiting_for_channel)
async def process_channel_add(message: Message, state: FSMContext):
    """Обработка добавления канала"""
    data = await state.get_data()
    bot_id = data.get('bot_id')
    
    channel_id = None
    channel_username = None
    channel_title = None
    
    # Если переслали сообщение
    if message.forward_from_chat:
        channel_id = message.forward_from_chat.id
        channel_username = message.forward_from_chat.username
        channel_title = message.forward_from_chat.title
    # Если отправили текст
    elif message.text:
        text = message.text.strip()
        
        if text.startswith("@"):
            channel_username = text.replace("@", "")
            try:
                chat = await message.bot.get_chat(text)
                channel_id = chat.id
                channel_title = chat.title
            except Exception:
                await message.answer("❌ Не удалось найти канал. Проверьте username.")
                return
        elif text.startswith("-100") or text.lstrip("-").isdigit():
            try:
                channel_id = int(text)
                chat = await message.bot.get_chat(channel_id)
                channel_username = chat.username
                channel_title = chat.title
            except Exception:
                await message.answer("❌ Не удалось найти канал. Проверьте ID.")
                return
        else:
            await message.answer("❌ Неверный формат. Отправьте @username или ID канала.")
            return
    else:
        await message.answer("❌ Отправьте username канала, ID или перешлите сообщение.")
        return
    
    # Проверяем что бот админ
    try:
        member = await message.bot.get_chat_member(channel_id, message.bot.id)
        if member.status not in ['administrator', 'creator']:
            await message.answer("❌ Бот должен быть администратором в канале!")
            return
    except Exception as e:
        await message.answer(f"❌ Ошибка проверки: {e}")
        return
    
    # Добавляем канал
    async with db.session() as session:
        # Проверяем что канал ещё не добавлен
        stmt = select(RequiredChannel).where(
            RequiredChannel.bot_id == bot_id,
            RequiredChannel.channel_id == channel_id
        )
        result = await session.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            await message.answer("❌ Этот канал уже добавлен!")
            await state.clear()
            return
        
        # Получаем позицию
        stmt = select(RequiredChannel).where(RequiredChannel.bot_id == bot_id)
        result = await session.execute(stmt)
        channels = result.scalars().all()
        position = len(channels)
        
        channel = RequiredChannel(
            bot_id=bot_id,
            channel_id=channel_id,
            channel_username=channel_username,
            channel_title=channel_title or f"Канал {channel_id}",
            check_subscription=True,
            position=position
        )
        
        session.add(channel)
        await session.commit()
        
        text = (
            f"✅ <b>Канал добавлен!</b>\n\n"
            f"Название: <b>{channel.channel_title}</b>\n"
        )
        if channel_username:
            text += f"Username: @{channel_username}\n"
        
        from keyboards.partner_keyboards import get_bot_settings_keyboard
        await message.answer(text, reply_markup=get_bot_settings_keyboard(bot_id))
    
    await state.clear()


# ============= ПРИВЕТСТВЕННЫЙ БОТ =============
@router.callback_query(F.data.startswith("bot_greeting:"))
async def show_greeting_settings(callback: CallbackQuery):
    """Настройки приветствия"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await callback.answer("❌ Бот не найден", show_alert=True)
            return
        
        text = (
            f"👋 <b>Приветственное сообщение</b>\n\n"
            f"Бот: @{bot.username}\n\n"
        )
        
        if bot.greeting_text:
            text += f"Текущее приветствие:\n\n{bot.greeting_text[:200]}{'...' if len(bot.greeting_text) > 200 else ''}\n\n"
        else:
            text += "❌ Приветствие не установлено\n\n"
        
        text += (
            "Это сообщение увидят новые пользователи при запуске бота.\n\n"
            "Доступные переменные:\n"
            "• <code>%name%</code> - имя пользователя\n"
            "• <code>%username%</code> - username\n"
            "• <code>%user_id%</code> - Telegram ID"
        )
        
        # Кнопки
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(text="✏️ Изменить приветствие", callback_data=f"edit_greeting:{bot_id}")
        )
        if bot.greeting_text:
            builder.row(
                InlineKeyboardButton(text="🗑 Удалить приветствие", callback_data=f"delete_greeting:{bot_id}")
            )
        builder.row(
            InlineKeyboardButton(text="‹ Назад", callback_data=f"bot_settings:{bot_id}")
        )
        
        await callback.message.edit_text(text, reply_markup=builder.as_markup())
        await callback.answer()


@router.callback_query(F.data.startswith("edit_greeting:"))
async def edit_greeting_start(callback: CallbackQuery, state: FSMContext):
    """Начать редактирование приветствия"""
    bot_id = int(callback.data.split(":")[1])
    
    await state.update_data(bot_id=bot_id)
    await state.set_state(BotSettingsStates.waiting_for_greeting_text)
    
    text = (
        "✏️ <b>Отправьте текст приветствия</b>\n\n"
        "Поддерживается любое форматирование HTML.\n\n"
        "Доступные переменные:\n"
        "• <code>%name%</code> - имя\n"
        "• <code>%username%</code> - username\n"
        "• <code>%user_id%</code> - ID"
    )
    
    await callback.message.edit_text(text, reply_markup=get_back_button(f"bot_greeting:{bot_id}"))
    await callback.answer()


@router.message(BotSettingsStates.waiting_for_greeting_text)
async def process_greeting_text(message: Message, state: FSMContext):
    """Обработка текста приветствия"""
    data = await state.get_data()
    bot_id = data.get('bot_id')
    
    greeting_text = message.text or message.caption
    
    if not greeting_text:
        await message.answer("❌ Отправьте текст приветствия")
        return
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await message.answer("❌ Бот не найден")
            await state.clear()
            return
        
        bot.greeting_text = greeting_text
        await session.commit()
        
        text = (
            "✅ <b>Приветствие сохранено!</b>\n\n"
            "Новые пользователи увидят это сообщение при запуске бота."
        )
        
        from keyboards.partner_keyboards import get_bot_settings_keyboard
        await message.answer(text, reply_markup=get_bot_settings_keyboard(bot_id))
    
    await state.clear()


# ============= КАСТОМНЫЕ КНОПКИ =============
@router.callback_query(F.data.startswith("bot_custom_buttons:"))
async def show_custom_buttons(callback: CallbackQuery):
    """Показать кастомные кнопки"""
    bot_id = int(callback.data.split(":")[1])
    
    text = (
        "🔘 <b>Кастомные кнопки</b>\n\n"
        "Здесь вы сможете добавлять свои кнопки в главное меню бота.\n\n"
        "⚠️ Функция будет добавлена в следующем обновлении."
    )
    
    await callback.message.edit_text(text, reply_markup=get_back_button(f"bot_settings:{bot_id}"))
    await callback.answer()