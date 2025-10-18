"""
AURORA Platform - Bot Mailings Handler
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from datetime import datetime, timedelta
import asyncio

from database.connection import db
from database.models import PartnerBot, Mailing, ShopUser
from keyboards.partner_keyboards import get_mailings_menu_keyboard, get_back_button
from utils.formatters import format_datetime
from config.settings import settings

router = Router()


class MailingStates(StatesGroup):
    """Состояния для создания рассылки"""
    waiting_for_name = State()
    waiting_for_time = State()
    waiting_for_content = State()


@router.callback_query(F.data.startswith("bot_mailings:"))
async def show_mailings_menu(callback: CallbackQuery):
    """Показать меню рассылок"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.id == bot_id)
        result = await session.execute(stmt)
        bot = result.scalar_one_or_none()
        
        if not bot:
            await callback.answer("❌ Бот не найден", show_alert=True)
            return
        
        text = (
            f"📥 <b>Рассылки</b>\n\n"
            f"Бот: @{bot.username}\n\n"
            f"Создавайте рассылки для отправки уведомлений всем пользователям бота."
        )
        
        await callback.message.edit_text(text, reply_markup=get_mailings_menu_keyboard(bot_id))
        await callback.answer()


@router.callback_query(F.data.startswith("create_mailing:"))
async def create_mailing_start(callback: CallbackQuery, state: FSMContext):
    """Начать создание рассылки"""
    bot_id = int(callback.data.split(":")[1])
    
    await state.update_data(bot_id=bot_id)
    await state.set_state(MailingStates.waiting_for_name)
    
    text = (
        "📝 <b>Создание рассылки</b>\n\n"
        "Шаг 1/3: Введите название рассылки\n\n"
        "<i>Это название будет видно только вам</i>"
    )
    
    await callback.message.edit_text(text, reply_markup=get_back_button(f"bot_mailings:{bot_id}"))
    await callback.answer()


@router.message(MailingStates.waiting_for_name)
async def process_mailing_name(message: Message, state: FSMContext):
    """Обработка названия рассылки"""
    name = message.text.strip()
    
    if len(name) > 255:
        await message.answer("❌ Название слишком длинное. Максимум 255 символов.")
        return
    
    await state.update_data(mailing_name=name)
    await state.set_state(MailingStates.waiting_for_time)
    
    # Кнопки выбора времени
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    
    now = datetime.now(settings.tz)
    
    # Опции времени
    builder.row(
        InlineKeyboardButton(text="⚡️ Прямо сейчас", callback_data="mailing_time:now")
    )
    
    # Через час
    in_1h = now + timedelta(hours=1)
    builder.row(
        InlineKeyboardButton(
            text=f"🕐 Через 1 час ({in_1h.strftime('%H:%M')})",
            callback_data="mailing_time:1h"
        )
    )
    
    # Через 3 часа
    in_3h = now + timedelta(hours=3)
    builder.row(
        InlineKeyboardButton(
            text=f"🕒 Через 3 часа ({in_3h.strftime('%H:%M')})",
            callback_data="mailing_time:3h"
        )
    )
    
    # Завтра в 10:00
    tomorrow = (now + timedelta(days=1)).replace(hour=10, minute=0, second=0)
    builder.row(
        InlineKeyboardButton(
            text=f"📅 Завтра в 10:00",
            callback_data="mailing_time:tomorrow"
        )
    )
    
    # Своё время
    builder.row(
        InlineKeyboardButton(text="⏰ Своё время", callback_data="mailing_time:custom")
    )
    
    data = await state.get_data()
    bot_id = data.get('bot_id')
    builder.row(
        InlineKeyboardButton(text="❌ Отмена", callback_data=f"bot_mailings:{bot_id}")
    )
    
    text = (
        f"⏰ <b>Выберите время рассылки</b>\n\n"
        f"Шаг 2/3\n\n"
        f"Текущее время: <b>{now.strftime('%H:%M')}</b>"
    )
    
    await message.answer(text, reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("mailing_time:"), MailingStates.waiting_for_time)
async def process_mailing_time(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора времени"""
    time_option = callback.data.split(":")[1]
    
    now = datetime.now(settings.tz)
    
    if time_option == "now":
        scheduled_time = None  # Отправить сейчас
    elif time_option == "1h":
        scheduled_time = now + timedelta(hours=1)
    elif time_option == "3h":
        scheduled_time = now + timedelta(hours=3)
    elif time_option == "tomorrow":
        scheduled_time = (now + timedelta(days=1)).replace(hour=10, minute=0, second=0)
    elif time_option == "custom":
        # Переходим в режим ввода своего времени
        text = (
            "⏰ <b>Введите время начала рассылки</b>\n\n"
            f"Формат: <code>ДД.ММ.ГГГГ ЧЧ:ММ</code>\n"
            f"Например: <code>25.12.2025 15:30</code>\n\n"
            f"Или просто время: <code>15:30</code> (сегодня)\n\n"
            f"Текущее время: <b>{now.strftime('%d.%m.%Y %H:%M')}</b>"
        )
        await callback.message.edit_text(text)
        await callback.answer()
        return
    else:
        await callback.answer("❌ Неверная опция", show_alert=True)
        return
    
    await state.update_data(scheduled_time=scheduled_time)
    await state.set_state(MailingStates.waiting_for_content)
    
    time_text = "прямо сейчас" if not scheduled_time else format_datetime(scheduled_time)
    
    text = (
        f"📨 <b>Отправьте контент для рассылки</b>\n\n"
        f"Шаг 3/3\n\n"
        f"Время отправки: <b>{time_text}</b>\n\n"
        f"Вы можете отправить:\n"
        f"▫️ Текст с любым форматированием\n"
        f"▫️ Фото/Видео с описанием\n"
        f"▫️ Документ\n\n"
        f"<i>Отправьте сообщение которое увидят пользователи</i>"
    )
    
    await callback.message.edit_text(text)
    await callback.answer()


@router.message(MailingStates.waiting_for_content)
async def process_mailing_content(message: Message, state: FSMContext):
    """Обработка контента рассылки"""
    data = await state.get_data()
    bot_id = data.get('bot_id')
    mailing_name = data.get('mailing_name')
    scheduled_time = data.get('scheduled_time')
    
    # Получаем контент
    text_content = message.text or message.caption or ""
    media_file_id = None
    media_type = None
    
    if message.photo:
        media_file_id = message.photo[-1].file_id
        media_type = "photo"
    elif message.video:
        media_file_id = message.video.file_id
        media_type = "video"
    elif message.document:
        media_file_id = message.document.file_id
        media_type = "document"
    
    # Сохраняем рассылку
    async with db.session() as session:
        mailing = Mailing(
            bot_id=bot_id,
            name=mailing_name,
            text=text_content,
            media_file_id=media_file_id,
            media_type=media_type,
            scheduled_at=scheduled_time,
            is_sent=False
        )
        
        session.add(mailing)
        await session.commit()
        
        # Если нужно отправить сейчас
        if not scheduled_time:
            asyncio.create_task(send_mailing(mailing.id, message.bot))
            
            result_text = (
                "✅ <b>Рассылка создана и отправляется!</b>\n\n"
                f"Название: {mailing_name}\n"
                f"Получатели: все пользователи бота\n\n"
                f"<i>Рассылка будет отправлена в ближайшее время...</i>"
            )
        else:
            result_text = (
                "✅ <b>Рассылка запланирована!</b>\n\n"
                f"Название: {mailing_name}\n"
                f"Время отправки: {format_datetime(scheduled_time)}\n\n"
                f"<i>Рассылка будет отправлена автоматически</i>"
            )
        
        await message.answer(result_text, reply_markup=get_mailings_menu_keyboard(bot_id))
    
    await state.clear()


async def send_mailing(mailing_id: int, bot):
    """Отправка рассылки пользователям"""
    async with db.session() as session:
        # Получаем рассылку
        stmt = select(Mailing).where(Mailing.id == mailing_id)
        result = await session.execute(stmt)
        mailing = result.scalar_one_or_none()
        
        if not mailing or mailing.is_sent:
            return
        
        # Получаем бота
        stmt = select(PartnerBot).where(PartnerBot.id == mailing.bot_id)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            return
        
        # Получаем всех пользователей бота
        stmt = select(ShopUser).where(ShopUser.bot_id == mailing.bot_id)
        result = await session.execute(stmt)
        users = result.scalars().all()
        
        sent_count = 0
        
        # Отправляем каждому
        for user in users:
            try:
                if mailing.media_type == "photo":
                    await bot.send_photo(
                        chat_id=user.telegram_id,
                        photo=mailing.media_file_id,
                        caption=mailing.text
                    )
                elif mailing.media_type == "video":
                    await bot.send_video(
                        chat_id=user.telegram_id,
                        video=mailing.media_file_id,
                        caption=mailing.text
                    )
                elif mailing.media_type == "document":
                    await bot.send_document(
                        chat_id=user.telegram_id,
                        document=mailing.media_file_id,
                        caption=mailing.text
                    )
                else:
                    await bot.send_message(
                        chat_id=user.telegram_id,
                        text=mailing.text
                    )
                
                sent_count += 1
                await asyncio.sleep(0.05)  # Небольшая задержка между отправками
                
            except Exception as e:
                import logging
                logging.error(f"Error sending mailing to {user.telegram_id}: {e}")
                continue
        
        # Обновляем статус
        mailing.is_sent = True
        mailing.sent_count = sent_count
        mailing.sent_at = datetime.now()
        await session.commit()


@router.callback_query(F.data.startswith("scheduled_mailings:"))
async def show_scheduled_mailings(callback: CallbackQuery):
    """Показать запланированные рассылки"""
    bot_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        # Получаем запланированные рассылки
        stmt = select(Mailing).where(
            Mailing.bot_id == bot_id,
            Mailing.is_sent == False,
            Mailing.scheduled_at.isnot(None)
        ).order_by(Mailing.scheduled_at)
        
        result = await session.execute(stmt)
        mailings = result.scalars().all()
        
        if not mailings:
            text = (
                "⏰ <b>Запланированные рассылки</b>\n\n"
                "❌ У вас нет запланированных рассылок"
            )
            await callback.message.edit_text(text, reply_markup=get_back_button(f"bot_mailings:{bot_id}"))
            await callback.answer()
            return
        
        # Кнопки с рассылками
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
        builder = InlineKeyboardBuilder()
        
        for mailing in mailings:
            time_str = format_datetime(mailing.scheduled_at, '%d.%m.%Y %H:%M')
            builder.row(
                InlineKeyboardButton(
                    text=f"{mailing.name} • {time_str}",
                    callback_data=f"mailing_info:{mailing.id}"
                )
            )
        
        builder.row(
            InlineKeyboardButton(text="‹ Назад", callback_data=f"bot_mailings:{bot_id}")
        )
        
        text = "⏰ <b>Запланированные рассылки</b>\n\nВыберите рассылку для управления:"
        
        await callback.message.edit_text(text, reply_markup=builder.as_markup())
        await callback.answer()


@router.callback_query(F.data.startswith("mailing_info:"))
async def show_mailing_info(callback: CallbackQuery):
    """Показать информацию о рассылке"""
    mailing_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(Mailing).where(Mailing.id == mailing_id)
        result = await session.execute(stmt)
        mailing = result.scalar_one_or_none()
        
        if not mailing:
            await callback.answer("❌ Рассылка не найдена", show_alert=True)
            return
        
        text = (
            f"📨 <b>{mailing.name}</b>\n\n"
            f"Время: {format_datetime(mailing.scheduled_at)}\n"
            f"Статус: {'✅ Отправлена' if mailing.is_sent else '⏳ Ожидает отправки'}\n\n"
        )
        
        if mailing.text:
            text += f"Текст:\n{mailing.text[:200]}{'...' if len(mailing.text) > 200 else ''}"
        
        # Кнопки управления
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        from aiogram.types import InlineKeyboardButton
        
        builder = InlineKeyboardBuilder()
        
        if not mailing.is_sent:
            builder.row(
                InlineKeyboardButton(text="🗑 Удалить рассылку", callback_data=f"delete_mailing:{mailing_id}")
            )
        
        builder.row(
            InlineKeyboardButton(text="‹ Назад", callback_data=f"scheduled_mailings:{mailing.bot_id}")
        )
        
        await callback.message.edit_text(text, reply_markup=builder.as_markup())
        await callback.answer()


@router.callback_query(F.data.startswith("delete_mailing:"))
async def delete_mailing(callback: CallbackQuery):
    """Удалить рассылку"""
    mailing_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(Mailing).where(Mailing.id == mailing_id)
        result = await session.execute(stmt)
        mailing = result.scalar_one_or_none()
        
        if not mailing:
            await callback.answer("❌ Рассылка не найдена", show_alert=True)
            return
        
        bot_id = mailing.bot_id
        
        await session.delete(mailing)
        await session.commit()
        
        await callback.answer("✅ Рассылка удалена", show_alert=True)
        
        # Возвращаемся к списку
        from aiogram.types import CallbackQuery as CQ
        fake_callback = type('obj', (object,), {
            'data': f'scheduled_mailings:{bot_id}',
            'message': callback.message,
            'answer': callback.answer,
            'bot': callback.bot
        })()
        await show_scheduled_mailings(fake_callback)