"""
AURORA Platform - Text Formatters
"""
from datetime import datetime
from typing import Optional
import pytz

from config.settings import settings
from config.constants import RANK_REQUIREMENTS, PartnerRank


def format_number(number: float, decimals: int = 0) -> str:
    """
    Форматирование числа с разделителями
    123456.78 -> 123,456.78
    """
    if decimals == 0:
        return f"{int(number):,}".replace(",", " ")
    return f"{number:,.{decimals}f}".replace(",", " ")


def format_money(amount: float, currency: str = "₽") -> str:
    """
    Форматирование денежной суммы
    12345.67 -> 12 345₽
    """
    formatted = format_number(amount, 0)
    return f"{formatted}{currency}"


def format_percentage(value: float) -> str:
    """
    Форматирование процента
    50 -> 50%
    """
    return f"{int(value)}%"


def format_date(dt: datetime, format_str: str = "%d.%m.%Y") -> str:
    """
    Форматирование даты
    """
    if not dt:
        return "—"
    
    # Конвертируем в нужную timezone
    if dt.tzinfo is None:
        dt = pytz.UTC.localize(dt)
    
    dt_local = dt.astimezone(settings.tz)
    return dt_local.strftime(format_str)


def format_datetime(dt: datetime, format_str: str = "%d.%m.%Y %H:%M") -> str:
    """
    Форматирование даты и времени
    """
    return format_date(dt, format_str)


def format_username(username: Optional[str], telegram_id: int) -> str:
    """
    Форматирование username
    Если нет username, возвращает ID
    """
    if username:
        return f"@{username}" if not username.startswith("@") else username
    return f"ID: {telegram_id}"


def escape_html(text: str) -> str:
    """
    Экранирование HTML символов
    """
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def create_box_text(lines: list, use_bold: bool = True) -> str:
    """
    Создание текста с символами ┏ ┣ ┗
    
    lines = [
        ("Ключ 1", "Значение 1"),
        ("Ключ 2", "Значение 2"),
        ("Ключ 3", "Значение 3"),
    ]
    
    Результат:
    ┏ Ключ 1: Значение 1
    ┣ Ключ 2: Значение 2
    ┗ Ключ 3: Значение 3
    """
    if not lines:
        return ""
    
    result = []
    for i, line in enumerate(lines):
        if isinstance(line, tuple):
            key, value = line
            if use_bold:
                text = f"{key}: <b>{value}</b>"
            else:
                text = f"{key}: {value}"
        else:
            text = line
        
        if i == 0:
            prefix = "┏"
        elif i == len(lines) - 1:
            prefix = "┗"
        else:
            prefix = "┣"
        
        result.append(f"{prefix} {text}")
    
    return "\n".join(result)


def format_rank_info(rank: PartnerRank, current_turnover: float) -> str:
    """
    Форматирование информации о ранге
    """
    info = RANK_REQUIREMENTS[rank]
    
    text = f"{info['emoji']} <b>{info['name']}</b>\n"
    text += create_box_text([
        ("Требования", f"{format_money(info['turnover'])} общего оборота"),
        ("Процентная ставка", f"<code>{info['commission']}%</code>"),
        ("Поддержка", f"<b>{info['support']}</b>")
    ])
    
    # Дополнительные привилегии
    if info.get("chat_access"):
        text += "\n┣ Доступ к чату <b>ТОП партнёров</b>"
    
    if rank == PartnerRank.LEGEND:
        text += "\n┣ Эксклюзивные мануалы"
        text += "\n┣ Особые условия: <b>доля в прибыли</b>"
        text += "\n┗ Статус: <b>пожизненные привилегии</b>"
    
    return text


def format_all_ranks_info(current_rank: PartnerRank, current_turnover: float) -> str:
    """
    Форматирование информации о всех рангах
    """
    text = "⭐️ <b>ДОСТУПНЫЕ РАНГИ</b>\n\n"
    
    ranks_text = []
    for rank in PartnerRank:
        ranks_text.append(format_rank_info(rank, current_turnover))
    
    text += "\n\n".join(ranks_text)
    
    text += "\n\n❗️ <b>Важная информация:</b>\n"
    text += "Повышение ранга происходит автоматически при достижении необходимых показателей. "
    text += "Все изменения вступают в силу в течение 24 часов после обновления статистики.\n\n"
    text += f"⭐️ Ваш текущий ранг: <b>{current_rank.value}</b>\n"
    text += f"💰 Ваш общий оборот: <b>{format_money(current_turnover)}</b>"
    
    return text


def format_profile(
    username: Optional[str],
    telegram_id: int,
    rank: PartnerRank,
    balance: float,
    commission: int,
    created_at: datetime
) -> str:
    """
    Форматирование профиля партнёра
    """
    text = f"🧑🏻‍💻 <b>Кабинет</b> <b>{format_username(username, telegram_id)}</b>\n\n"
    
    text += create_box_text([
        ("Telegram ID", f"<code>{telegram_id}</code>"),
        ("Ранг", f"<b>{rank.value}</b>")
    ])
    
    text += f"\n\n<i>Партнер с {format_date(created_at)}</i>\n\n"
    text += f"📈 Процентная ставка: <b>{commission}%</b>\n\n"
    text += f"💰 Баланс: <b>{format_money(balance)}</b>"
    
    return text


def format_withdrawal_notification(
    username: Optional[str],
    telegram_id: int,
    amount: float,
    payment_system: str,
    requisites: str,
    commission: int,
    turnover: float,
    total_withdrawn: float
) -> str:
    """
    Форматирование уведомления о выводе для админов
    """
    text = "💳 <b>Новый вывод</b>\n\n"
    text += f"Пользователь: <b>{format_username(username, telegram_id)}</b>\n"
    text += f"Идентификатор: <code>{telegram_id}</code>\n"
    text += f"Процентная ставка: <b>{commission}%</b>\n\n"
    
    text += "💰 <b>Информация о выводе</b>\n"
    text += create_box_text([
        ("Сумма вывода", format_money(amount)),
        ("Платежная система", f"<b>{payment_system}</b>"),
        ("Реквизиты", f"<b>{requisites}</b>")
    ])
    
    text += "\n\n👤 <b>Информация о юзере</b>\n"
    text += create_box_text([
        ("Общий оборот", format_money(turnover)),
        ("Всего выведено", format_money(total_withdrawn))
    ])
    
    return text


def format_withdrawal_success(
    amount: float,
    payment_system: str,
    requisites: str
) -> str:
    """
    Уведомление об успешном выводе для партнёра
    """
    text = "✅ <b>Выплата осуществлена</b>\n"
    text += create_box_text([
        ("Сумма вывода", format_money(amount)),
        ("Платежная система", f"<b>{payment_system}</b>"),
        ("Реквизиты", f"<b>{requisites}</b>")
    ])
    
    return text


def format_subpartner_income(username: Optional[str], amount: float) -> str:
    """
    Уведомление о доходе от субпартнёра
    """
    text = "💰 <b>Новый доход от субпартнера</b>\n"
    text += create_box_text([
        ("Субпартнер", f"<b>{username or 'Без username'}</b>"),
        ("Сумма дохода", format_money(amount))
    ])
    
    return text