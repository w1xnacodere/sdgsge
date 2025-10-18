"""
AURORA Platform - Shop Support Handler
Система поддержки по принципу @UnifiedSupportBot
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select

from database.connection import db
from database.models import ShopUser, PartnerBot
from keyboards.shop_keyboards import get_support_keyboard
from config.settings import settings

router = Router()


class SupportStates(StatesGroup):
    """Состояния для поддержки"""
    waiting_for_message = State()


# TODO: Эта система требует отдельной реализации с использованием
# UnifiedSupportBot или аналогичной системы
# Сейчас просто заглушка

@router.message(F.text == "💬 Поддержка")
async def show_support(message: Message):
    """Показать меню поддержки"""
    text = (
        "💬 <b>Поддержка</b>\n\n"
        "Если у вас возникли вопросы или проблемы, "
        "вы можете создать обращение, и наш оператор ответит вам в ближайшее время.\n\n"
        "⏱ Среднее время ответа: <b>15 минут</b>"
    )
    
    await message.answer(text, reply_markup=get_support_keyboard())


@router.callback_query(F.data == "create_ticket")
async def create_ticket_start(callback: CallbackQuery, state: FSMContext):
    """Начать создание обращения"""
    text = (
        "✉️ <b>Создание обращения</b>\n\n"
        "Опишите вашу проблему или задайте вопрос.\n"
        "Вы можете отправить текст, фото или документ."
    )
    
    await callback.message.edit_text(text)
    await state.set_state(SupportStates.waiting_for_message)
    await callback.answer()


@router.message(SupportStates.waiting_for_message)
async def process_support_message(message: Message, state: FSMContext):
    """Обработка сообщения в поддержку"""
    user_id = message.from_user.id
    username = message.from_user.username
    
    # Получаем бота
    bot_info = await message.bot.get_me()
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            await message.answer("❌ Ошибка")
            await state.clear()
            return
    
    # Формируем сообщение для группы поддержки
    support_text = (
        f"📨 <b>Новое обращение</b>\n\n"
        f"От: {f'@{username}' if username else f'ID: {user_id}'}\n"
        f"Бот: @{bot_info.username}\n\n"
    )
    
    if message.text:
        support_text += f"Сообщение:\n{message.text}"
    
    # Отправляем в группу поддержки (если настроена)
    # TODO: Интеграция с UnifiedSupportBot или похожей системой
    
    try:
        from aiogram import Bot
        support_bot = Bot(token=settings.MAIN_BOT_TOKEN)
        
        # Отправляем в группу поддержки
        # Нужно создать отдельную группу для каждого бота или общую
        # await support_bot.send_message(SUPPORT_CHAT_ID, support_text)
        
        await support_bot.session.close()
    except Exception as e:
        import logging
        logging.error(f"Error sending support message: {e}")
    
    await message.answer(
        "✅ <b>Обращение создано!</b>\n\n"
        "Ваше сообщение отправлено в поддержку.\n"
        "Ожидайте ответа оператора.",
        reply_markup=get_support_keyboard()
    )
    
    await state.clear()


@router.callback_query(F.data.startswith("close_ticket:"))
async def close_ticket(callback: CallbackQuery):
    """Закрыть обращение"""
    # TODO: Реализовать логику закрытия тикета
    await callback.answer(
        "✅ Обращение закрыто",
        show_alert=True
    )
    
    text = (
        "💬 <b>Поддержка</b>\n\n"
        "Обращение закрыто.\n\n"
        "Если у вас возникнут новые вопросы, "
        "вы всегда можете создать новое обращение."
    )
    
    await callback.message.edit_text(text, reply_markup=get_support_keyboard())