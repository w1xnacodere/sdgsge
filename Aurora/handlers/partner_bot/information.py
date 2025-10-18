"""
AURORA Platform - Information Handler
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select

from database.connection import db
from database.models import Partner
from keyboards.partner_keyboards import get_information_menu, get_back_button
from texts.partner_texts import FAQ_TEXT, get_partners_chat_unavailable
from config.constants import PARTNERS_CHAT_REQUIREMENT
from config.settings import settings

router = Router()


@router.message(F.text == "ℹ️ Информация")
async def show_information(message: Message):
    """Показать меню информации"""
    text = "ℹ️ <b>Информация</b>\n\nВыберите нужный раздел:"
    
    await message.answer(text, reply_markup=get_information_menu())


@router.callback_query(F.data == "information")
async def callback_information(callback: CallbackQuery):
    """Callback информации"""
    text = "ℹ️ <b>Информация</b>\n\nВыберите нужный раздел:"
    
    await callback.message.edit_text(text, reply_markup=get_information_menu())
    await callback.answer()


@router.callback_query(F.data == "faq")
async def show_faq(callback: CallbackQuery):
    """Показать FAQ"""
    await callback.message.edit_text(
        FAQ_TEXT,
        reply_markup=get_back_button("information")
    )
    await callback.answer()


@router.callback_query(F.data == "partners_chat")
async def partners_chat(callback: CallbackQuery):
    """Доступ к чату партнёров"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        # Проверяем оборот
        if partner.total_turnover < PARTNERS_CHAT_REQUIREMENT:
            text = get_partners_chat_unavailable(
                PARTNERS_CHAT_REQUIREMENT,
                partner.total_turnover
            )
            await callback.message.edit_text(
                text,
                reply_markup=get_back_button("information")
            )
            await callback.answer()
            return
        
        # Даём доступ к чату
        text = (
            "👥 <b>Чат ТОП партнёров</b>\n\n"
            "Поздравляем! У вас есть доступ к чату партнёров.\n\n"
            f"Присоединяйтесь: {settings.PARTNERS_CHAT}"
        )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button("information")
        )
        await callback.answer("✅ У вас есть доступ!")