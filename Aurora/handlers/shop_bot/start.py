"""
AURORA Platform - Shop Bot Start Handler
"""
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select

from database.connection import db
from database.models import ShopUser, PartnerBot, RequiredChannel
from keyboards.shop_keyboards import get_shop_main_menu, get_subscription_check_keyboard
from utils.formatters import format_username

router = Router()


async def check_subscriptions(user_id: int, bot_id: int, bot) -> tuple[bool, list]:
    """
    Проверка подписок пользователя
    Returns: (all_subscribed, channels_to_subscribe)
    """
    async with db.session() as session:
        # Получаем обязательные каналы
        stmt = select(RequiredChannel).where(
            RequiredChannel.bot_id == bot_id,
            RequiredChannel.check_subscription == True
        ).order_by(RequiredChannel.position)
        
        result = await session.execute(stmt)
        required_channels = result.scalars().all()
        
        if not required_channels:
            return True, []
        
        channels_to_subscribe = []
        
        for channel in required_channels:
            try:
                member = await bot.get_chat_member(channel.channel_id, user_id)
                
                # Если не подписан
                if member.status in ['left', 'kicked']:
                    # Формируем ссылку
                    if channel.channel_username:
                        url = f"https://t.me/{channel.channel_username.replace('@', '')}"
                    else:
                        # Для приватных каналов нужна invite ссылка
                        url = f"https://t.me/c/{str(channel.channel_id)[4:]}"
                    
                    channels_to_subscribe.append((url, channel.channel_title))
            except Exception:
                # Если ошибка проверки - пропускаем
                continue
        
        return len(channels_to_subscribe) == 0, channels_to_subscribe


@router.message(CommandStart())
async def shop_start(message: Message):
    """Команда /start в магазине"""
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    # Получаем bot_id из контекста (устанавливается при запуске)
    bot_id = message.bot.id  # Это нужно будет передавать через data
    
    # TODO: Получить bot_id из базы по токену бота
    # Пока заглушка
    async with db.session() as session:
        # Находим бота по username
        bot_info = await message.bot.get_me()
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            await message.answer("❌ Бот не найден в системе")
            return
        
        bot_id = partner_bot.id
        
        # Проверяем подписки
        subscribed, channels = await check_subscriptions(user_id, bot_id, message.bot)
        
        if not subscribed:
            text = (
                "👋 Добро пожаловать!\n\n"
                "📢 Для доступа к боту подпишитесь на наши каналы:"
            )
            await message.answer(
                text,
                reply_markup=get_subscription_check_keyboard(channels)
            )
            return
        
        # Проверяем пользователя
        stmt = select(ShopUser).where(
            ShopUser.telegram_id == user_id,
            ShopUser.bot_id == bot_id
        )
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        
        # Обработка реферальной ссылки и UTM
        referrer_id = None
        utm_code = None
        
        if message.text and len(message.text.split()) > 1:
            args = message.text.split()[1]
            
            # Реферальная ссылка
            if args.startswith("ref"):
                try:
                    referrer_id = int(args.replace("ref", ""))
                except ValueError:
                    pass
            
            # UTM метка
            elif args.startswith("utm"):
                utm_code = args.replace("utm", "")
        
        if not user:
            # Создаём нового пользователя
            new_user = ShopUser(
                telegram_id=user_id,
                bot_id=bot_id,
                username=username,
                first_name=first_name,
                referrer_id=referrer_id,
                utm_code=utm_code
            )
            
            session.add(new_user)
            await session.commit()
            
            # Увеличиваем счётчик пользователей бота
            partner_bot.total_users += 1
            await session.commit()
            
            # Уведомление рефереру
            if referrer_id:
                stmt = select(ShopUser).where(
                    ShopUser.id == referrer_id,
                    ShopUser.bot_id == bot_id
                )
                result = await session.execute(stmt)
                referrer = result.scalar_one_or_none()
                
                if referrer:
                    ref_text = (
                        f"🎉 У вас новый реферал!\n\n"
                        f"Пользователь {format_username(username, user_id)} "
                        f"присоединился по вашей ссылке."
                    )
                    try:
                        await message.bot.send_message(referrer.telegram_id, ref_text)
                    except Exception:
                        pass
        else:
            # Обновляем данные
            user.username = username
            user.first_name = first_name
            user.last_activity = func.now()
            await session.commit()
        
        # Отправляем приветствие
        greeting_text = partner_bot.greeting_text or (
            f"👋 Добро пожаловать, {first_name}!\n\n"
            f"🛍 Выберите нужный раздел в меню:"
        )
        
        await message.answer(
            greeting_text,
            reply_markup=get_shop_main_menu()
        )


@router.callback_query(F.data == "check_subscriptions")
async def verify_subscriptions(callback: CallbackQuery):
    """Проверка подписок"""
    user_id = callback.from_user.id
    
    # Получаем bot_id
    bot_info = await callback.bot.get_me()
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            await callback.answer("❌ Ошибка", show_alert=True)
            return
        
        # Проверяем подписки
        subscribed, channels = await check_subscriptions(user_id, partner_bot.id, callback.bot)
        
        if not subscribed:
            await callback.answer(
                "❌ Вы ещё не подписались на все каналы!",
                show_alert=True
            )
            return
        
        # Если подписан - показываем главное меню
        greeting_text = partner_bot.greeting_text or (
            f"👋 Добро пожаловать!\n\n"
            f"🛍 Выберите нужный раздел в меню:"
        )
        
        await callback.message.edit_text(
            greeting_text,
            reply_markup=None
        )
        
        await callback.message.answer(
            "✅ Спасибо за подписку!",
            reply_markup=get_shop_main_menu()
        )
        
        await callback.answer()


@router.callback_query(F.data == "shop_main")
@router.message(F.text == "🏠 Главное меню")
async def shop_main_menu(event: Message | CallbackQuery):
    """Главное меню магазина"""
    text = "🏠 Главное меню\n\nВыберите нужный раздел:"
    
    if isinstance(event, CallbackQuery):
        await event.message.edit_text(text)
        await event.message.answer("Выберите раздел:", reply_markup=get_shop_main_menu())
        await event.answer()
    else:
        await event.answer(text, reply_markup=get_shop_main_menu())