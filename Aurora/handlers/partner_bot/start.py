"""
AURORA Platform - Start Handler
"""
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy import select
import secrets
import string

from database.connection import db
from database.models import Partner, MirrorBot
from keyboards.partner_keyboards import get_main_menu
from texts.partner_texts import START_MESSAGE
from config.constants import PartnerRank

router = Router()


def generate_recovery_code(length: int = 16) -> str:
    """Генерация кода восстановления"""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


@router.message(CommandStart())
async def cmd_start(message: Message):
    """Команда /start"""
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    # Проверяем реферальную ссылку
    referrer_id = None
    if message.text and len(message.text.split()) > 1:
        args = message.text.split()[1]
        
        # Если ссылка реферальная
        if args.startswith("ref_u"):
            try:
                referrer_id = int(args.replace("ref_u", ""))
            except ValueError:
                pass
        
        # Если это зеркало
        elif args.startswith("mirror_"):
            mirror_username = args.replace("mirror_", "")
            async with db.session() as session:
                # Находим зеркало
                stmt = select(MirrorBot).where(MirrorBot.username == mirror_username)
                result = await session.execute(stmt)
                mirror = result.scalar_one_or_none()
                
                if mirror:
                    referrer_id = mirror.owner_id
    
    async with db.session() as session:
        # Проверяем, есть ли партнёр
        stmt = select(Partner).where(Partner.telegram_id == user_id)
        result = await session.execute(stmt)
        partner = result.scalar_one_or_none()
        
        if not partner:
            # Создаём нового партнёра
            new_partner = Partner(
                telegram_id=user_id,
                username=username,
                first_name=first_name,
                rank=PartnerRank.STARTER,
                recovery_code=generate_recovery_code(),
                referrer_id=referrer_id
            )
            
            session.add(new_partner)
            await session.commit()
            
            # Уведомление рефереру о новом субпартнёре
            if referrer_id:
                try:
                    from aiogram import Bot
                    from config.settings import settings
                    bot = Bot(token=settings.MAIN_BOT_TOKEN)
                    
                    # Получаем реферера
                    stmt = select(Partner).where(Partner.id == referrer_id)
                    result = await session.execute(stmt)
                    referrer = result.scalar_one_or_none()
                    
                    if referrer and referrer.notify_new_subpartners:
                        ref_username = f"@{username}" if username else f"ID: {user_id}"
                        text = (
                            "🎉 <b>Новый субпартнёр!</b>\n\n"
                            f"Пользователь {ref_username} присоединился по вашей реферальной ссылке."
                        )
                        await bot.send_message(referrer.telegram_id, text)
                    
                    await bot.session.close()
                except Exception as e:
                    import logging
                    logging.error(f"Error sending referrer notification: {e}")
        else:
            # Обновляем данные партнёра
            partner.username = username
            partner.first_name = first_name
            await session.commit()
    
    # Отправляем приветственное сообщение
    await message.answer(
        START_MESSAGE,
        reply_markup=get_main_menu()
    )


@router.message(F.text == "🏠 Главное меню")
async def main_menu(message: Message):
    """Возврат в главное меню"""
    await message.answer(
        START_MESSAGE,
        reply_markup=get_main_menu()
    )