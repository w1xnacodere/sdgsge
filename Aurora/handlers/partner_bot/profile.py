"""
AURORA Platform - Profile Handler
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select

from database.connection import db
from database.models import Partner
from keyboards.partner_keyboards import (
    get_profile_menu, get_settings_menu, get_notifications_menu,
    get_recovery_menu, get_back_button
)
from utils.formatters import format_profile, format_all_ranks_info
from texts.partner_texts import get_recovery_text, get_notification_setting_text
import secrets
import string

router = Router()


def generate_recovery_code(length: int = 16) -> str:
    """Генерация кода восстановления"""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


@router.message(F.text == "🧑🏻‍💻 Профиль")
async def show_profile(message: Message):
    """Показать профиль"""
    user_id = message.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await message.answer("❌ Профиль не найден. Используйте /start")
            return
        
        text = format_profile(
            username=partner.username,
            telegram_id=partner.telegram_id,
            rank=partner.rank,
            balance=partner.balance,
            commission=partner.get_commission(),
            created_at=partner.created_at
        )
        
        await message.answer(text, reply_markup=get_profile_menu())


@router.callback_query(F.data == "profile")
async def callback_profile(callback: CallbackQuery):
    """Callback профиля"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        text = format_profile(
            username=partner.username,
            telegram_id=partner.telegram_id,
            rank=partner.rank,
            balance=partner.balance,
            commission=partner.get_commission(),
            created_at=partner.created_at
        )
        
        await callback.message.edit_text(text, reply_markup=get_profile_menu())
        await callback.answer()


@router.callback_query(F.data == "show_ranks")
async def show_ranks(callback: CallbackQuery):
    """Показать информацию о рангах"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        text = format_all_ranks_info(partner.rank, partner.total_turnover)
        
        await callback.message.edit_text(
            text, 
            reply_markup=get_back_button("profile")
        )
        await callback.answer()


@router.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery):
    """Показать настройки"""
    await callback.message.edit_text(
        "⚙️ <b>Настройки</b>\n\nВыберите раздел:",
        reply_markup=get_settings_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "notifications")
async def show_notifications(callback: CallbackQuery):
    """Показать настройки уведомлений"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        text = "🔔 <b>Настройки уведомлений</b>\n\n"
        text += "Включите или отключите нужные уведомления:"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_notifications_menu(
                purchases=partner.notify_purchases,
                new_subpartners=partner.notify_new_subpartners,
                subpartner_income=partner.notify_subpartner_income,
                withdrawals=partner.notify_withdrawals
            )
        )
        await callback.answer()


@router.callback_query(F.data.startswith("toggle_notify_"))
async def toggle_notification(callback: CallbackQuery):
    """Переключить уведомление"""
    user_id = callback.from_user.id
    notify_type = callback.data.replace("toggle_notify_", "")
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        # Переключаем уведомление
        if notify_type == "purchases":
            partner.notify_purchases = not partner.notify_purchases
            setting_name = "Уведомления о покупках"
            enabled = partner.notify_purchases
        elif notify_type == "new_subpartners":
            partner.notify_new_subpartners = not partner.notify_new_subpartners
            setting_name = "Уведомления о новых субпартнерах"
            enabled = partner.notify_new_subpartners
        elif notify_type == "subpartner_income":
            partner.notify_subpartner_income = not partner.notify_subpartner_income
            setting_name = "Уведомления о доходах с субпартнеров"
            enabled = partner.notify_subpartner_income
        elif notify_type == "withdrawals":
            partner.notify_withdrawals = not partner.notify_withdrawals
            setting_name = "Уведомления о выводах"
            enabled = partner.notify_withdrawals
        else:
            await callback.answer("❌ Неизвестный тип уведомления", show_alert=True)
            return
        
        await session.commit()
        
        # Показываем сообщение о настройке
        text = get_notification_setting_text(setting_name, enabled)
        await callback.message.edit_text(text, reply_markup=get_back_button("notifications"))
        await callback.answer(f"✅ {'Включено' if enabled else 'Отключено'}")


@router.callback_query(F.data == "recovery")
async def show_recovery(callback: CallbackQuery):
    """Показать восстановление аккаунта"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        text = get_recovery_text(partner.recovery_code)
        
        await callback.message.edit_text(text, reply_markup=get_recovery_menu())
        await callback.answer()


@router.callback_query(F.data == "reset_recovery_code")
async def reset_recovery_code(callback: CallbackQuery):
    """Сбросить код восстановления"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        # Генерируем новый код
        partner.recovery_code = generate_recovery_code()
        await session.commit()
        
        text = get_recovery_text(partner.recovery_code)
        text += "\n\n✅ <b>Код успешно обновлён!</b>"
        
        await callback.message.edit_text(text, reply_markup=get_recovery_menu())
        await callback.answer("✅ Новый код создан!")


@router.callback_query(F.data == "transfer_data")
async def start_transfer_data(callback: CallbackQuery):
    """Начать перенос данных"""
    from texts.partner_texts import CONFIRM_TRANSFER_DATA
    
    await callback.message.edit_text(
        CONFIRM_TRANSFER_DATA,
        reply_markup=get_back_button("recovery")
    )
    await callback.answer()
    
    # TODO: Добавить FSM для ввода кода восстановления
    # Это будет в отдельном хэндлере с использованием States