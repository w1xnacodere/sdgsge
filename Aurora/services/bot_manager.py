"""
AURORA Platform - Bot Manager
Управление запуском и мониторингом созданных ботов
"""
import asyncio
import logging
from typing import Dict, Optional
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from sqlalchemy import select

from database.connection import db
from database.models import PartnerBot
from config.constants import BotStatus

logger = logging.getLogger(__name__)


class BotInstance:
    """Экземпляр запущенного бота"""
    
    def __init__(self, bot_id: int, token: str, username: str):
        self.bot_id = bot_id
        self.token = token
        self.username = username
        self.bot: Optional[Bot] = None
        self.dispatcher: Optional[Dispatcher] = None
        self.task: Optional[asyncio.Task] = None
        self.is_running = False
    
    async def start(self):
        """Запустить бота"""
        try:
            # Создаём бота
            self.bot = Bot(
                token=self.token,
                default=DefaultBotProperties(parse_mode=ParseMode.HTML)
            )
            
            # Создаём диспетчер
            self.dispatcher = Dispatcher()
            
            # Подключаем хэндлеры магазина
            from handlers.shop_bot import (
                start as shop_start,
                catalog as shop_catalog,
                profile as shop_profile,
                referral as shop_referral,
                payments as shop_payments,
                support as shop_support
            )
            
            self.dispatcher.include_router(shop_start.router)
            self.dispatcher.include_router(shop_catalog.router)
            self.dispatcher.include_router(shop_profile.router)
            self.dispatcher.include_router(shop_referral.router)
            self.dispatcher.include_router(shop_payments.router)
            self.dispatcher.include_router(shop_support.router)
            
            logger.info(f"Starting bot @{self.username} (ID: {self.bot_id})")
            
            # Удаляем вебхук
            await self.bot.delete_webhook(drop_pending_updates=True)
            
            # Запускаем polling в фоне
            self.task = asyncio.create_task(
                self.dispatcher.start_polling(
                    self.bot,
                    allowed_updates=self.dispatcher.resolve_used_update_types()
                )
            )
            
            self.is_running = True
            logger.info(f"✅ Bot @{self.username} started successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to start bot @{self.username}: {e}")
            self.is_running = False
            raise
    
    async def stop(self):
        """Остановить бота"""
        try:
            logger.info(f"Stopping bot @{self.username}")
            
            if self.task and not self.task.done():
                self.task.cancel()
                try:
                    await self.task
                except asyncio.CancelledError:
                    pass
            
            if self.bot:
                await self.bot.session.close()
            
            self.is_running = False
            logger.info(f"✅ Bot @{self.username} stopped")
            
        except Exception as e:
            logger.error(f"Error stopping bot @{self.username}: {e}")
    
    async def restart(self):
        """Перезапустить бота"""
        await self.stop()
        await asyncio.sleep(1)
        await self.start()


class BotManager:
    """Менеджер для управления всеми ботами"""
    
    def __init__(self):
        self.bots: Dict[int, BotInstance] = {}
        self.monitor_task: Optional[asyncio.Task] = None
    
    async def start_bot(self, bot_id: int, token: str, username: str) -> bool:
        """
        Запустить конкретного бота
        
        Returns:
            bool: True если успешно запущен
        """
        # Проверяем, не запущен ли уже
        if bot_id in self.bots and self.bots[bot_id].is_running:
            logger.warning(f"Bot @{username} is already running")
            return True
        
        try:
            # Создаём экземпляр
            bot_instance = BotInstance(bot_id, token, username)
            
            # Запускаем
            await bot_instance.start()
            
            # Сохраняем
            self.bots[bot_id] = bot_instance
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to start bot {bot_id} (@{username}): {e}")
            return False
    
    async def stop_bot(self, bot_id: int) -> bool:
        """
        Остановить конкретного бота
        
        Returns:
            bool: True если успешно остановлен
        """
        if bot_id not in self.bots:
            logger.warning(f"Bot {bot_id} not found in running bots")
            return False
        
        try:
            bot_instance = self.bots[bot_id]
            await bot_instance.stop()
            del self.bots[bot_id]
            return True
            
        except Exception as e:
            logger.error(f"Failed to stop bot {bot_id}: {e}")
            return False
    
    async def restart_bot(self, bot_id: int) -> bool:
        """
        Перезапустить конкретного бота
        
        Returns:
            bool: True если успешно перезапущен
        """
        if bot_id not in self.bots:
            logger.warning(f"Bot {bot_id} not found")
            return False
        
        try:
            await self.bots[bot_id].restart()
            return True
        except Exception as e:
            logger.error(f"Failed to restart bot {bot_id}: {e}")
            return False
    
    async def start_all_active_bots(self):
        """Запустить все активные боты из БД"""
        logger.info("Starting all active bots from database...")
        
        async with db.session() as session:
            # Получаем все активные боты
            stmt = select(PartnerBot).where(PartnerBot.status == BotStatus.ACTIVE)
            result = await session.execute(stmt)
            active_bots = result.scalars().all()
            
            logger.info(f"Found {len(active_bots)} active bots")
            
            # Запускаем каждого
            for bot in active_bots:
                try:
                    await self.start_bot(bot.id, bot.token, bot.username)
                    await asyncio.sleep(0.5)  # Небольшая задержка между запусками
                except Exception as e:
                    logger.error(f"Error starting bot {bot.id}: {e}")
                    continue
        
        logger.info(f"✅ Started {len(self.bots)} bots successfully")
    
    async def stop_all_bots(self):
        """Остановить все боты"""
        logger.info("Stopping all bots...")
        
        bot_ids = list(self.bots.keys())
        for bot_id in bot_ids:
            await self.stop_bot(bot_id)
        
        logger.info("✅ All bots stopped")
    
    async def monitor_bots(self):
        """Мониторинг работоспособности ботов"""
        logger.info("Starting bot monitoring...")
        
        while True:
            try:
                await asyncio.sleep(60)  # Проверка каждую минуту
                
                # Проверяем каждого бота
                for bot_id, bot_instance in list(self.bots.items()):
                    # Проверяем, что task не упал
                    if bot_instance.task and bot_instance.task.done():
                        exception = bot_instance.task.exception()
                        if exception:
                            logger.error(f"Bot {bot_id} crashed: {exception}")
                            logger.info(f"Restarting bot {bot_id}...")
                            await self.restart_bot(bot_id)
                        else:
                            logger.warning(f"Bot {bot_id} stopped unexpectedly")
                            bot_instance.is_running = False
                
            except Exception as e:
                logger.error(f"Error in bot monitoring: {e}")
    
    async def start_monitoring(self):
        """Запустить мониторинг"""
        self.monitor_task = asyncio.create_task(self.monitor_bots())
    
    async def stop_monitoring(self):
        """Остановить мониторинг"""
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
    
    def get_running_bots_count(self) -> int:
        """Получить количество запущенных ботов"""
        return len([b for b in self.bots.values() if b.is_running])
    
    def is_bot_running(self, bot_id: int) -> bool:
        """Проверить, запущен ли бот"""
        return bot_id in self.bots and self.bots[bot_id].is_running


# Глобальный экземпляр менеджера
bot_manager = BotManager()