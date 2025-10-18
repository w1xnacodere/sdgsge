"""
AURORA Platform - Partner Bot Texts
"""
from config.settings import settings


# ============= ГЛАВНОЕ МЕНЮ =============
START_MESSAGE = """
👋 Добро пожаловать в <b>AURORA</b>!

Создавайте свои магазины с готовыми товарами и зарабатывайте с каждой продажи.

Выберите действие в меню ниже:
"""


# ============= FAQ =============
FAQ_TEXT = """
❓ <b>ЧАСТО ЗАДАВАЕМЫЕ ВОПРОСЫ</b>

В данном разделе собраны ответы на наиболее популярные вопросы наших партнеров.

🔸 <b>Как стать партнёром и начать зарабатывать?</b>
Для начала работы достаточно определиться с направлением, затем создать бота, установить наценку и начать привлекать пользователей.

🔸 <b>Какие инструменты предоставляются для работы?</b>
Каждый партнер получает полный набор инструментов: готовые рекламные материалы, баннеры и креативы, обучающие гайды, детальную статистику в реальном времени, техническую поддержку и многое другое.

🔸 <b>Можно ли изменить наценку после создания бота?</b>
Наценку можно корректировать в любое время через панель управления, изменения вступают в силу мгновенно и применяются ко всем новым заказам.

🔸 <b>Какая комиссия берется с выводимых средств?</b>
Комиссия с нашей стороны за вывод полностью отсутствует, однако некоторые платежные системы при выводе могут взимать комиссию от 1% до 9%.

🔸 <b>Есть ли ограничения по количеству ботов?</b>
Ограничения отсутствуют — вы можете создать неограниченное количество ботов.

❗️ <b>Не нашли ответ на свой вопрос?</b> ⤵️
Обратитесь к своему менеджеру или напишите в поддержку. Мы оперативно поможем решить любую возникшую проблему и предоставим подробную консультацию по всем аспектам партнерской программы.
"""


# ============= СУБПАРТНЁРСТВО =============
def get_subpartnership_text(
    ref_link: str,
    total_subpartners: int,
    active_monthly: int,
    subpartner_revenue: float,
    my_earnings: float,
    top_subpartners: list
) -> str:
    """
    Текст раздела субпартнёрства
    top_subpartners = [(username, turnover), ...]
    """
    from utils.formatters import format_money, create_box_text
    
    text = "🤝 <b>Субпартнерство</b>\n\n"
    text += "Приглашайте новых партнеров и получайте <b>5%</b> с их прибыли!\n\n"
    
    text += "🔗 <b>Ваша реферальная ссылка:</b>\n"
    text += f"<code>{ref_link}</code>\n\n"
    
    text += "📊 <b>Ваша статистика</b>\n"
    text += create_box_text([
        ("Приглашено партнеров", f"<b>{total_subpartners}</b>"),
        ("Активных за этот месяц", f"<b>{active_monthly}</b>"),
        ("Общий доход субпартнеров", format_money(subpartner_revenue)),
        ("Ваш доход с субпартнеров", format_money(my_earnings))
    ])
    
    if top_subpartners:
        text += "\n\n📈 <b>Топ ваших субпартнеров:</b>\n"
        medals = ["🥇", "🥈", "🥉"]
        for i, (username, turnover) in enumerate(top_subpartners[:3]):
            medal = medals[i] if i < 3 else "▫️"
            text += f"┣ {medal} <b>{username}</b> — {format_money(turnover)} общего оборота\n"
        # Заменяем последний ┣ на ┗
        if text.endswith("┣"):
            text = text[:-1] + "┗"
    
    return text


MIRRORS_TEXT = """
🪞 <b>Зеркала</b>

🔸 <b>Как это работает:</b>
Вы создаете копию главного бота под своим брендом, после чего все пользователи вашего зеркала автоматически становятся вашими субпартнерами — вы получаете <b>5%</b> с их доходов без дополнительных усилий, при этом зеркало полностью повторяет функционал основного бота.

💰 <b>Преимущества зеркал</b>
┣ Автоматическое привлечение субпартнеров
┣ Персонализация под ваш бренд
┣ Увеличение узнаваемости вашего проекта
┗ Доп. источник пассивного дохода
"""


def get_mirror_info_text(
    username: str,
    total_subpartners: int,
    monthly_active: int,
    total_earnings: float
) -> str:
    """Информация о конкретном зеркале"""
    from utils.formatters import format_money, create_box_text
    
    text = f"🤖 Зеркало: <b>@{username}</b>\n\n"
    text += "📊 <b>Статистика зеркала</b>\n"
    text += create_box_text([
        ("Всего субпартнеров", f"<b>{total_subpartners}</b>"),
        ("Активных за месяц", f"<b>{monthly_active}</b>"),
        ("Доход с зеркала", format_money(total_earnings))
    ])
    
    return text


# ============= АВТОВЫВОД =============
def get_auto_withdrawal_text(
    enabled: bool,
    payment_system: str = None,
    requisites: str = None
) -> str:
    """Текст автовывода"""
    text = "💳 <b>Автовывод средств</b>\n\n"
    text += "Настройте автоматический вывод средств для получения выплат без дополнительных действий с вашей стороны.\n\n"
    
    text += "🔸 <b>Как работает автовывод:</b>\n"
    text += "При достижении <b>2000₽</b> на вашем балансе система автоматически создает заявку на вывод в ближайшую пятницу с 6:00 до 21:00 МСК на указанные реквизиты.\n\n"
    
    from utils.formatters import create_box_text
    
    status = "✅ <b>Включен</b>" if enabled else "❌ <b>Отключен</b>"
    system = f"<b>{payment_system}</b>" if payment_system else "<b>Не выбран</b>"
    reqs = f"<b>{requisites}</b>" if requisites else "<b>Не указаны</b>"
    
    text += "⚙️ <b>Текущие настройки</b>\n"
    text += create_box_text([
        ("Статус", status),
        ("Способ вывода", system),
        ("Реквизиты", reqs)
    ])
    
    text += "\n\n⚠️ <b>Автовывод работает только по пятницам!</b>"
    
    return text


# ============= ВОССТАНОВЛЕНИЕ АККАУНТА =============
def get_recovery_text(recovery_code: str) -> str:
    """Текст восстановления аккаунта"""
    text = "🔐 <b>ВОССТАНОВЛЕНИЕ АККАУНТА</b>\n\n"
    text += "⚠️ <b>ВНИМАНИЕ!</b>\n"
    text += "Функция восстановления предназначена для переноса данных с утерянного аккаунта на текущий. При успешном восстановлении вся статистика, баланс и настройки будут полностью перенесены.\n\n"
    
    text += "🔐 <b>Ваш код для восстановления:</b>\n"
    text += f"<code>{recovery_code}</code>\n\n"
    
    text += "❗️ <b>Критически важно:</b>\n"
    from utils.formatters import create_box_text
    text += create_box_text([
        ("Сохраните этот код в надежном месте", ""),
        ("Не передавайте третьим лицам", "")
    ]).replace(": ", "")
    
    text += "\n\n🔄 <b>Что будет восстановлено:</b>\n"
    text += create_box_text([
        ("Полный баланс и ранг партнера", ""),
        ("Все созданные боты и их настройки", ""),
        ("Статистика доходов и рефералов", ""),
        ("Настройки и реквизиты", ""),
        ("Субпартнеры и структура", "")
    ]).replace(": ", "")
    
    return text


# ============= УВЕДОМЛЕНИЯ =============
def get_notification_setting_text(setting_name: str, enabled: bool) -> str:
    """Текст настройки уведомления"""
    status = "Включено ✅" if enabled else "Отключено ❌"
    
    text = f"🔔 <b>{setting_name}</b>\n"
    from utils.formatters import create_box_text
    text += create_box_text([("Статус", status)])
    text += "\n\nУведомления будут приходить вам в данного бота."
    
    return text


# ============= СТАТИСТИКА =============
def get_statistics_text(
    period_name: str,
    total_income: float,
    month_income: float,
    week_income: float,
    today_income: float,
    avg_daily: float
) -> str:
    """Финансовая статистика партнёра"""
    from utils.formatters import format_money, create_box_text
    
    text = f"📊 <b>Общая статистика {period_name}</b>\n\n"
    text += "💰 <b>Финансы:</b>\n"
    text += create_box_text([
        ("Общий доход", format_money(total_income)),
        ("Доход за месяц", format_money(month_income)),
        ("Доход за неделю", format_money(week_income)),
        ("Доход за сегодня", format_money(today_income)),
        ("Средний доход в день", format_money(avg_daily))
    ])
    
    return text


def get_general_stats_text(
    period_name: str,
    revenue: float,
    net_profit: float,
    sales_count: int,
    avg_check: float,
    subpartner_income: float,
    new_users: int,
    new_subpartners: int
) -> str:
    """Общая статистика"""
    from utils.formatters import format_money, create_box_text
    
    text = f"📊 <b>Общая статистика {period_name}</b>\n\n"
    
    text += "💰 <b>Финансы</b>\n"
    text += create_box_text([
        ("Оборот продаж", format_money(revenue)),
        ("Чистая прибыль", format_money(net_profit)),
        ("Количество продаж", f"<b>{sales_count}</b>"),
        ("Средний чек", format_money(avg_check)),
        ("Доход с субпартнеров", format_money(subpartner_income))
    ])
    
    text += "\n\n👤 <b>Пользователи</b>\n"
    text += create_box_text([
        ("Новых юзеров в ботах", f"<b>{new_users}</b>"),
        ("Новых субпартнеров", f"<b>{new_subpartners}</b>")
    ])
    
    return text


# ============= МОИ БОТЫ =============
def get_bot_info_text(
    username: str,
    status: str,
    direction: str,
    users_count: int,
    markup: int,
    created_at: str
) -> str:
    """Информация о боте"""
    from utils.formatters import create_box_text
    
    status_emoji = "🟢" if status == "active" else "🔴"
    
    text = f"🤖 <b>Бот @{username}</b>\n"
    text += create_box_text([
        ("Статус", f"{status_emoji} <b>Активен</b>" if status == "active" else f"{status_emoji} <b>Неактивен</b>"),
        ("Направление", f"<b>{direction}</b>"),
        ("Пользователей", f"<b>{users_count}</b>"),
        ("Наценка", f"<b>{markup}%</b>"),
        ("Создан", created_at)
    ])
    
    return text


def get_bot_stats_text(
    username: str,
    period_name: str,
    revenue: float,
    net_profit: float,
    sales_count: int,
    avg_check: float,
    new_users: int
) -> str:
    """Статистика бота"""
    from utils.formatters import format_money, create_box_text
    
    text = f"📊 <b>Общая статистика {period_name}</b>\n\n"
    text += f"🤖 <b>Бот:</b> @{username}\n\n"
    
    text += "💰 <b>Финансы</b>\n"
    text += create_box_text([
        ("Оборот продаж", format_money(revenue)),
        ("Чистая прибыль", format_money(net_profit)),
        ("Количество продаж", f"<b>{sales_count}</b>"),
        ("Средний чек", format_money(avg_check))
    ])
    
    text += "\n\n👤 <b>Пользователи</b>\n"
    text += create_box_text([
        ("Новых юзеров в ботах", f"<b>{new_users}</b>")
    ])
    
    return text


# ============= НАЦЕНКА =============
def get_markup_text(current_markup: int, username: str) -> str:
    """Текст настройки наценки"""
    text = f"💹 <b>Наценка @{username}</b>\n\n"
    text += f"📈 <b>Текущая наценка:</b> +{current_markup}%\n\n"
    
    text += "Наценка позволяет вам увеличивать стоимость товаров в вашем боте, добавляя определенный процент к базовой цене. "
    text += "Это ваш основной источник дохода с каждой продажи - чем выше наценка, тем больше вы зарабатываете с каждого заказа.\n\n"
    
    text += "<b>Как работает система доходов:</b>\n"
    text += "При установке наценки 75% вы получаете эти проценты с каждой продажи. Например, если базовая цена товара составляет 1000 рублей, "
    text += "а ваша наценка 75%, то итоговая цена для покупателя будет 1750 рублей. Из этой суммы 750 рублей поступит на ваш баланс.\n\n"
    
    text += "Важно найти баланс между доходностью и конверсией. Слишком высокая наценка может отпугнуть покупателей и снизить количество заказов. "
    text += "Оптимальной считается наценка в диапазоне 100-200%, которая обеспечивает хороший доход при сохранении привлекательности цен для клиентов.\n\n"
    
    text += "⚠️ <b>Важная информация</b>\n"
    from utils.formatters import create_box_text
    text += create_box_text([
        ("Изменение наценки применяется ко всем товарам", ""),
        ("Высокая наценка может снизить продажи", "")
    ]).replace(": ", "")
    
    return text


# ============= UTM ССЫЛКИ =============
def get_utm_section_text(total_links: int) -> str:
    """Текст раздела UTM"""
    text = "🔗 <b>UTM ссылки</b>\n\n"
    text += "UTM ссылки — это специальные ссылки на ваш бот с уникальными метками, которые позволяют отслеживать эффективность различных источников трафика. "
    text += "Каждая UTM ссылка содержит параметры, которые показывают, откуда именно пришел пользователь.\n\n"
    
    text += "<b>Как работает отслеживание:</b>\n"
    text += "Когда пользователь переходит по UTM ссылке, система автоматически фиксирует источник перехода и привязывает все его действия к этому источнику. "
    text += "Это позволяет вам видеть, какие ресурсы привлечения приносят больше клиентов, заказов и дохода, а какие работают неэффективно.\n\n"
    
    text += f"🔗 <b>Созданных UTM ссылок:</b> {total_links}"
    
    return text


def get_utm_link_stats(
    name: str,
    bot_username: str,
    link: str,
    unique_visits: int,
    total_visits: int,
    revenue: float,
    net_profit: float,
    sales_count: int
) -> str:
    """Статистика UTM ссылки"""
    from utils.formatters import format_money, create_box_text
    
    text = f"🔗 <b>Название ссылки:</b> {name}\n\n"
    text += f"🤖 <b>Бот:</b> @{bot_username}\n\n"
    text += f"🔗 <b>Ссылка:</b>\n<code>{link}</code>\n\n"
    
    text += "📊 <b>Статистика</b>\n"
    text += create_box_text([
        ("Уникальных переходов", f"<b>{unique_visits}</b>"),
        ("Всего переходов", f"<b>{total_visits}</b>"),
        ("Оборот продаж", format_money(revenue)),
        ("Чистая прибыль", format_money(net_profit)),
        ("Количество продаж", f"<b>{sales_count}</b>")
    ])
    
    return text


# ============= ВЫВОД СРЕДСТВ =============
WITHDRAWAL_UNAVAILABLE = "⚠️ Выплаты доступны только по пятницам с 6:00 до 21:00 (МСК)"

WITHDRAWAL_MIN_AMOUNT = "⚠️ Минимальная сумма для вывода: <b>2000₽</b>"

def get_withdrawal_info_text(balance: float) -> str:
    """Информация о выводе"""
    from utils.formatters import format_money
    
    text = "💳 <b>Вывод средств</b>\n\n"
    text += f"Ваш баланс: <b>{format_money(balance)}</b>\n\n"
    text += "Выплаты осуществляются каждую пятницу с 6:00 до 21:00 (МСК)\n"
    text += "Минимальная сумма вывода: <b>2000₽</b>\n\n"
    text += "Комиссия платформы: <b>0%</b>\n"
    text += "Комиссия платёжных систем: <b>от 1% до 9%</b>"
    
    return text


# ============= РАССЫЛКИ =============
MAILING_CREATE_NAME = "📝 Введите название рассылки\n\n<i>Это название будет видно только вам</i>"

MAILING_SELECT_TIME = "⏰ Выберите время для рассылки:"

MAILING_ENTER_TIME = """
⏰ <b>Введите время начала рассылки</b>

Например: <code>14:00</code>

Текущее время на сервере: <b>{current_time}</b>
"""

MAILING_SEND_CONTENT = """
📨 <b>Отправьте контент для рассылки</b>

Вы можете отправить:
▫️ Текст с любым форматированием
▫️ Фото/Видео с описанием
▫️ Документы

Также можете добавить кнопки
"""

MAILING_CREATED = "✅ Рассылка успешно создана и запланирована!"

# ============= НАПРАВЛЕНИЯ =============
NO_BOTS_CREATED = """
У вас нет созданных ботов.

Создайте своего первого бота и начните зарабатывать!
"""

# ============= СОЗДАНИЕ БОТА =============
SELECT_DIRECTION = """
🤖 <b>Создание бота</b>

Выберите направление для вашего бота:
"""

def get_direction_info(name: str, description: str) -> str:
    """Информация о направлении"""
    text = f"⚜️ <b>{name}</b>\n\n"
    text += f"{description}\n\n"
    text += "Выберите это направление или вернитесь назад для выбора другого."
    return text


ENTER_BOT_TOKEN = """
🔑 <b>Отправьте токен бота</b>

Как получить токен:
1. Напишите @BotFather
2. Отправьте команду /newbot
3. Следуйте инструкциям
4. Скопируйте полученный токен и отправьте сюда

Токен выглядит примерно так:
<code>123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ</code>
"""

BOT_CREATED_SUCCESS = """
✅ <b>Бот успешно создан!</b>

Теперь вы можете настроить его и начать работу.
"""

BOT_TOKEN_INVALID = "❌ Неверный токен бота. Попробуйте ещё раз."

BOT_ALREADY_EXISTS = "❌ Этот бот уже используется в системе."

# ============= ЧАТ ПАРТНЁРОВ =============
def get_partners_chat_unavailable(required_turnover: float, current_turnover: float) -> str:
    """Недоступен чат партнёров"""
    from utils.formatters import format_money
    
    text = f"⚠️ Чат доступен только для <b>«TOP PARTNERS»</b>.\n\n"
    text += f"Ваш общий оборот со всех направлений должен составлять минимум <b>{format_money(required_turnover)}</b>\n\n"
    text += f"Ваш текущий оборот: <b>{format_money(current_turnover)}</b>"
    
    return text


# ============= ОШИБКИ =============
ERROR_GENERIC = "❌ Произошла ошибка. Попробуйте позже."

ERROR_ACCESS_DENIED = "❌ У вас нет доступа к этой функции."

ERROR_BOT_NOT_FOUND = "❌ Бот не найден."

ERROR_INVALID_INPUT = "❌ Неверный формат данных. Попробуйте ещё раз."

# ============= ПОДТВЕРЖДЕНИЯ =============
CONFIRM_DELETE_BOT = """
⚠️ <b>Вы уверены, что хотите удалить бота?</b>

Это действие необратимо. Бот будет полностью удалён вместе со всеми данными.

Введите <code>ДА</code> для подтверждения или нажмите "Отмена"
"""

CONFIRM_TRANSFER_DATA = """
⚠️ <b>ВНИМАНИЕ!</b>

Вы собираетесь перенести все данные со старого аккаунта.

Это действие:
▫️ Полностью удалит данные старого аккаунта
▫️ Перенесёт всю статистику в текущий аккаунт
▫️ <b>НЕОБРАТИМО</b>

Вы уверены? Введите <code>ДА</code> для подтверждения.
"""