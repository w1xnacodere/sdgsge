"""
AURORA Platform - Security Middleware
"""
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
import logging
import asyncio

logger = logging.getLogger(__name__)


class SecurityMiddleware(BaseMiddleware):
    """Middleware для безопасности и антифрода"""
    
    def __init__(self):
        self.blocked_users: set = set()
        self.suspicious_activity: Dict[int, int] = {}
        super().__init__()
    
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        user_id = event.from_user.id
        
        # Проверка заблокированных пользователей
        if user_id in self.blocked_users:
            if isinstance(event, CallbackQuery):
                await event.answer("❌ Доступ запрещен", show_alert=True)
            return
        
        # Счётчик подозрительной активности
        if user_id not in self.suspicious_activity:
            self.suspicious_activity[user_id] = 0
        
        # Увеличиваем счётчик
        self.suspicious_activity[user_id] += 1
        
        # Если слишком много действий за короткое время
        if self.suspicious_activity[user_id] > 100:
            logger.warning(f"Suspicious activity detected: User {user_id}")
            self.blocked_users.add(user_id)
            
            if isinstance(event, CallbackQuery):
                await event.answer("⚠️ Обнаружена подозрительная активность", show_alert=True)
            return
        
        # Сброс счётчика через некоторое время
        async def reset_counter():
            await asyncio.sleep(60)  # 1 минута
            if user_id in self.suspicious_activity:
                self.suspicious_activity[user_id] = max(0, self.suspicious_activity[user_id] - 50)
        
        asyncio.create_task(reset_counter())
        
        return await handler(event, data)