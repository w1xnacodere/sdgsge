"""
AURORA Platform - Main Launcher
Главный файл запуска всей платформы
"""
import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from config.settings import settings
from database.connection import db
from services.bot_manager import bot_manager

# Импорт хэндлеров партнёрского бота
from handlers.partner_bot import (
    start,
    profile,
    statistics,
    my_bots,
    information,
    create_bot,
    withdrawal,
    subpartnership,
    mailings,
    bot_settings
)

# Middlewares
from middlewares.throttling import ThrottlingMiddleware
from middlewares.logging import LoggingMiddleware

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(name)s - %(message)s',
    handlers=[
        logging.FileHandler('aurora.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


async def on_startup():
    """Действия при запуске"""
    logger.info("=" * 50)
    logger.info("🚀 Starting AURORA Platform...")
    logger.info("=" * 50)
    
    try:
        # Инициализация БД
        logger.info("📊 Initializing database...")
        db.init()
        await db.create_tables()
        logger.info("✅ Database initialized")
        
        # Запуск всех активных ботов партнёров
        logger.info("🤖 Starting partner bots...")
        await bot_manager.start_all_active_bots()
        logger.info(f"✅ Started {bot_manager.get_running_bots_count()} bots")
        
        # Запуск мониторинга ботов
        logger.info("👀 Starting bot monitoring...")
        await bot_manager.start_monitoring()
        logger.info("✅ Monitoring started")
        
        logger.info("=" * 50)
        logger.info("✅ AURORA Platform started successfully!")
        logger.info("=" * 50)
        
    except Exception as e:
        logger.error(f"❌ Error during startup: {e}", exc_info=True)
        raise


async def on_shutdown():
    """Действия при остановке"""
    logger.info("=" * 50)
    logger.info("🛑 Shutting down AURORA Platform...")
    logger.info("=" * 50)
    
    try:
        # Остановка мониторинга
        logger.info("👀 Stopping bot monitoring...")
        await bot_manager.stop_monitoring()
        logger.info("✅ Monitoring stopped")
        
        # Остановка всех ботов
        logger.info("🤖 Stopping all partner bots...")
        await bot_manager.stop_all_bots()
        logger.info("✅ All bots stopped")
        
        # Закрытие БД
        logger.info("📊 Closing database connection...")
        await db.close()
        logger.info("✅ Database closed")
        
        logger.info("=" * 50)
        logger.info("✅ AURORA Platform stopped successfully")
        logger.info("=" * 50)
        
    except Exception as e:
        logger.error(f"❌ Error during shutdown: {e}", exc_info=True)


async def main():
    """Главная функция"""
    
    # Проверка конфигурации
    if not settings.MAIN_BOT_TOKEN:
        logger.error("❌ MAIN_BOT_TOKEN not set in .env file!")
        return
    
    logger.info("🔧 Configuration loaded")
    logger.info(f"   Database: {settings.database_url}")
    logger.info(f"   Admins: {settings.admin_ids_list}")
    
    # Создание главного бота
    bot = Bot(
        token=settings.MAIN_BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Диспетчер
    dp = Dispatcher()
    
    # Регистрация middlewares
    logger.info("⚙️ Registering middlewares...")
    dp.message.middleware(ThrottlingMiddleware())
    dp.callback_query.middleware(ThrottlingMiddleware())
    dp.message.middleware(LoggingMiddleware())
    dp.callback_query.middleware(LoggingMiddleware())
    
    # Регистрация роутеров
    logger.info("📡 Registering handlers...")
    dp.include_router(start.router)
    dp.include_router(profile.router)
    dp.include_router(statistics.router)
    dp.include_router(my_bots.router)
    dp.include_router(information.router)
    dp.include_router(create_bot.router)
    dp.include_router(withdrawal.router)
    dp.include_router(subpartnership.router)
    
    # Startup и shutdown callbacks
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    try:
        # Удаление вебхука (если был)
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("🔄 Webhook deleted")
        
        # Получение информации о боте
        me = await bot.get_me()
        logger.info(f"🤖 Bot @{me.username} (ID: {me.id})")
        
        # Запуск polling
        logger.info("🔄 Starting polling...")
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types()
        )
        
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}", exc_info=True)
        raise
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("👋 Bot stopped by user")
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}", exc_info=True)
        sys.exit(1)