"""
AURORA Platform - Withdrawal Handler
"""
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from datetime import datetime

from database.connection import db
from database.models import Partner, Withdrawal as WithdrawalModel
from keyboards.partner_keyboards import (
    get_withdrawal_menu, get_payment_systems_keyboard,
    get_withdrawal_amount_keyboard, get_back_button,
    get_auto_withdrawal_menu
)
from texts.partner_texts import (
    get_withdrawal_info_text, WITHDRAWAL_UNAVAILABLE,
    WITHDRAWAL_MIN_AMOUNT, get_auto_withdrawal_text
)
from utils.formatters import format_withdrawal_notification, format_money, format_withdrawal_success
from config.constants import (
    PaymentSystem, WithdrawalStatus, WITHDRAWAL_DAY,
    WITHDRAWAL_START_HOUR, WITHDRAWAL_END_HOUR, PAYMENT_SYSTEM_NAMES
)
from config.settings import settings

router = Router()


class WithdrawalStates(StatesGroup):
    """Состояния для вывода"""
    waiting_for_amount = State()
    waiting_for_requisites = State()
    waiting_for_auto_requisites = State()


def is_withdrawal_available() -> bool:
    """Проверка доступности вывода"""
    now = datetime.now(settings.tz)
    
    # Проверяем день недели (пятница)
    if now.weekday() != WITHDRAWAL_DAY:
        return False
    
    # Проверяем время
    if not (WITHDRAWAL_START_HOUR <= now.hour < WITHDRAWAL_END_HOUR):
        return False
    
    return True


@router.callback_query(F.data == "withdrawal")
async def show_withdrawal(callback: CallbackQuery):
    """Показать раздел вывода"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        text = get_withdrawal_info_text(partner.balance)
        
        await callback.message.edit_text(
            text,
            reply_markup=get_withdrawal_menu(partner.balance)
        )
        await callback.answer()


@router.callback_query(F.data == "request_withdrawal")
async def request_withdrawal(callback: CallbackQuery, state: FSMContext):
    """Запрос на вывод"""
    user_id = callback.from_user.id
    
    # Проверяем доступность вывода
    if not is_withdrawal_available():
        await callback.answer(WITHDRAWAL_UNAVAILABLE, show_alert=True)
        return
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        if partner.balance < settings.MIN_WITHDRAWAL_AMOUNT:
            await callback.answer(WITHDRAWAL_MIN_AMOUNT, show_alert=True)
            return
        
        # Выбор платёжной системы
        text = "💳 <b>Выберите платёжную систему для вывода:</b>"
        await callback.message.edit_text(
            text,
            reply_markup=get_payment_systems_keyboard()
        )
        await callback.answer()


@router.callback_query(F.data.startswith("payment_system:"))
async def select_payment_system(callback: CallbackQuery, state: FSMContext):
    """Выбор платёжной системы"""
    system_value = callback.data.split(":")[1]
    payment_system = PaymentSystem(system_value)
    
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        # Сохраняем систему в state
        await state.update_data(payment_system=payment_system)
        
        # Запрашиваем сумму
        text = (
            f"💰 <b>Введите сумму для вывода</b>\n\n"
            f"Ваш баланс: <b>{format_money(partner.balance)}</b>\n"
            f"Минимальная сумма: <b>{format_money(settings.MIN_WITHDRAWAL_AMOUNT)}</b>\n\n"
            f"Или нажмите кнопку ниже для вывода всей суммы:"
        )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_withdrawal_amount_keyboard(partner.balance)
        )
        await state.set_state(WithdrawalStates.waiting_for_amount)
        await callback.answer()


@router.callback_query(F.data.startswith("withdraw_all:"), WithdrawalStates.waiting_for_amount)
async def withdraw_all(callback: CallbackQuery, state: FSMContext):
    """Вывести всю сумму"""
    amount_str = callback.data.split(":")[1]
    amount = float(amount_str)
    
    await state.update_data(amount=amount)
    
    # Запрашиваем реквизиты
    data = await state.get_data()
    payment_system = data.get("payment_system")
    
    text = (
        f"💳 <b>Введите реквизиты для {PAYMENT_SYSTEM_NAMES[payment_system]}</b>\n\n"
        f"Сумма вывода: <b>{format_money(amount)}</b>\n\n"
        f"Укажите ваши реквизиты (например, @username или номер карты):"
    )
    
    await callback.message.edit_text(text)
    await state.set_state(WithdrawalStates.waiting_for_requisites)
    await callback.answer()


@router.message(WithdrawalStates.waiting_for_amount)
async def process_withdrawal_amount(message: Message, state: FSMContext):
    """Обработка суммы вывода"""
    try:
        amount = float(message.text.replace(",", ".").replace(" ", ""))
    except ValueError:
        await message.answer("❌ Неверный формат суммы. Введите число:")
        return
    
    user_id = message.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await message.answer("❌ Профиль не найден")
            await state.clear()
            return
        
        # Проверки
        if amount < settings.MIN_WITHDRAWAL_AMOUNT:
            await message.answer(f"❌ Минимальная сумма: {format_money(settings.MIN_WITHDRAWAL_AMOUNT)}")
            return
        
        if amount > partner.balance:
            await message.answer(f"❌ Недостаточно средств. Ваш баланс: {format_money(partner.balance)}")
            return
        
        await state.update_data(amount=amount)
        
        # Запрашиваем реквизиты
        data = await state.get_data()
        payment_system = data.get("payment_system")
        
        text = (
            f"💳 <b>Введите реквизиты для {PAYMENT_SYSTEM_NAMES[payment_system]}</b>\n\n"
            f"Сумма вывода: <b>{format_money(amount)}</b>\n\n"
            f"Укажите ваши реквизиты (например, @username или номер карты):"
        )
        
        await message.answer(text)
        await state.set_state(WithdrawalStates.waiting_for_requisites)


@router.message(WithdrawalStates.waiting_for_requisites)
async def process_withdrawal_requisites(message: Message, state: FSMContext):
    """Обработка реквизитов"""
    requisites = message.text.strip()
    user_id = message.from_user.id
    
    data = await state.get_data()
    amount = data.get("amount")
    payment_system = data.get("payment_system")
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await message.answer("❌ Профиль не найден")
            await state.clear()
            return
        
        # Создаём заявку на вывод
        withdrawal = WithdrawalModel(
            partner_id=partner.id,
            amount=amount,
            payment_system=payment_system,
            requisites=requisites,
            status=WithdrawalStatus.PENDING,
            partner_username=partner.username,
            partner_commission=partner.get_commission(),
            partner_turnover=partner.total_turnover,
            partner_total_withdrawn=partner.total_withdrawn
        )
        
        session.add(withdrawal)
        
        # Вычитаем из баланса
        partner.balance -= amount
        
        await session.commit()
        
        # Отправляем уведомление в группу выводов
        bot = Bot(token=settings.MAIN_BOT_TOKEN)
        
        notification_text = format_withdrawal_notification(
            username=partner.username,
            telegram_id=partner.telegram_id,
            amount=amount,
            payment_system=PAYMENT_SYSTEM_NAMES[payment_system],
            requisites=requisites,
            commission=partner.get_commission(),
            turnover=partner.total_turnover,
            total_withdrawn=partner.total_withdrawn
        )
        
        # Кнопки для админов
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve_withdrawal:{withdrawal.id}"),
                InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_withdrawal:{withdrawal.id}")
            ]
        ])
        
        await bot.send_message(
            settings.WITHDRAWALS_CHAT_ID,
            notification_text,
            reply_markup=keyboard
        )
        
        await bot.session.close()
        
        # Уведомление пользователю
        await message.answer(
            "✅ <b>Заявка на вывод создана!</b>\n\n"
            f"Сумма: <b>{format_money(amount)}</b>\n"
            f"Система: <b>{PAYMENT_SYSTEM_NAMES[payment_system]}</b>\n\n"
            "Ожидайте обработки. Обычно это занимает несколько минут."
        )
    
    await state.clear()


# ============= АВТОВЫВОД =============
@router.callback_query(F.data == "auto_withdrawal")
async def show_auto_withdrawal(callback: CallbackQuery):
    """Показать автовывод"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        text = get_auto_withdrawal_text(
            enabled=partner.auto_withdrawal_enabled,
            payment_system=partner.auto_withdrawal_system,
            requisites=partner.auto_withdrawal_requisites
        )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_auto_withdrawal_menu(partner.auto_withdrawal_enabled)
        )
        await callback.answer()


@router.callback_query(F.data == "setup_auto_withdrawal")
async def setup_auto_withdrawal(callback: CallbackQuery):
    """Настроить автовывод"""
    text = "💳 <b>Настройка автовывода</b>\n\nВыберите платёжную систему:"
    await callback.message.edit_text(text, reply_markup=get_payment_systems_keyboard())
    await callback.answer()
    
    # TODO: Добавить FSM для настройки автовывода


@router.callback_query(F.data == "disable_auto_withdrawal")
async def disable_auto_withdrawal(callback: CallbackQuery):
    """Отключить автовывод"""
    user_id = callback.from_user.id
    
    async with db.session() as session:
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            await callback.answer("❌ Профиль не найден", show_alert=True)
            return
        
        partner.auto_withdrawal_enabled = False
        await session.commit()
        
        await callback.answer("✅ Автовывод отключён", show_alert=True)
        await show_auto_withdrawal(callback)


# ============= ОДОБРЕНИЕ/ОТКЛОНЕНИЕ ВЫВОДОВ (ДЛЯ АДМИНОВ) =============
@router.callback_query(F.data.startswith("approve_withdrawal:"))
async def approve_withdrawal(callback: CallbackQuery):
    """Одобрить вывод (для админов)"""
    if callback.from_user.id not in settings.admin_ids_list:
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    withdrawal_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(WithdrawalModel).where(WithdrawalModel.id == withdrawal_id)
        result = await session.execute(stmt)
        withdrawal = result.scalar_one_or_none()
        
        if not withdrawal:
            await callback.answer("❌ Заявка не найдена", show_alert=True)
            return
        
        if withdrawal.status != WithdrawalStatus.PENDING:
            await callback.answer("⚠️ Заявка уже обработана", show_alert=True)
            return
        
        # Обновляем статус
        withdrawal.status = WithdrawalStatus.APPROVED
        withdrawal.processed_at = datetime.now()
        
        # Обновляем статистику партнёра
        stmt = select(Partner).where(Partner.id == withdrawal.partner_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if partner:
            partner.total_withdrawn += withdrawal.amount
        
        await session.commit()
        
        # Уведомляем партнёра
        bot = Bot(token=settings.MAIN_BOT_TOKEN)
        
        success_text = format_withdrawal_success(
            amount=withdrawal.amount,
            payment_system=PAYMENT_SYSTEM_NAMES[withdrawal.payment_system],
            requisites=withdrawal.requisites
        )
        
        try:
            await bot.send_message(partner.telegram_id, success_text)
        except Exception as e:
            import logging
            logging.error(f"Error sending approval notification: {e}")
        
        # Отправляем в канал выплат
        payment_notification = (
            f"💰 <b>Выплата</b>\n\n"
            f"Партнёр: @{partner.username or partner.telegram_id}\n"
            f"Сумма: {format_money(withdrawal.amount)}\n"
            f"Система: {PAYMENT_SYSTEM_NAMES[withdrawal.payment_system]}"
        )
        
        try:
            await bot.send_message(settings.PAYMENTS_CHANNEL, payment_notification)
        except Exception:
            pass
        
        await bot.session.close()
        
        # Обновляем сообщение
        await callback.message.edit_text(
            callback.message.text + "\n\n✅ <b>ОДОБРЕНО</b>",
            reply_markup=None
        )
        await callback.answer("✅ Выплата одобрена", show_alert=True)


@router.callback_query(F.data.startswith("reject_withdrawal:"))
async def reject_withdrawal(callback: CallbackQuery):
    """Отклонить вывод (для админов)"""
    if callback.from_user.id not in settings.admin_ids_list:
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    withdrawal_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        stmt = select(WithdrawalModel).where(WithdrawalModel.id == withdrawal_id)
        result = await session.execute(stmt)
        withdrawal = result.scalar_one_or_none()
        
        if not withdrawal:
            await callback.answer("❌ Заявка не найдена", show_alert=True)
            return
        
        if withdrawal.status != WithdrawalStatus.PENDING:
            await callback.answer("⚠️ Заявка уже обработана", show_alert=True)
            return
        
        # Обновляем статус
        withdrawal.status = WithdrawalStatus.REJECTED
        withdrawal.processed_at = datetime.now()
        
        # Возвращаем деньги партнёру
        stmt = select(Partner).where(Partner.id == withdrawal.partner_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if partner:
            partner.balance += withdrawal.amount
        
        await session.commit()
        
        # Уведомляем партнёра
        bot = Bot(token=settings.MAIN_BOT_TOKEN)
        
        reject_text = (
            "❌ <b>Заявка на вывод отклонена</b>\n\n"
            f"Сумма: {format_money(withdrawal.amount)}\n\n"
            "Средства возвращены на ваш баланс.\n"
            "Для уточнения причины обратитесь в поддержку."
        )
        
        try:
            await bot.send_message(partner.telegram_id, reject_text)
        except Exception as e:
            import logging
            logging.error(f"Error sending rejection notification: {e}")
        
        await bot.session.close()
        
        # Обновляем сообщение
        await callback.message.edit_text(
            callback.message.text + "\n\n❌ <b>ОТКЛОНЕНО</b>",
            reply_markup=None
        )
        await callback.answer("❌ Выплата отклонена", show_alert=True)