"""
AURORA Platform - Throttling Middleware
"""
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from datetime import datetime, timedelta

from config.settings import settings


class ThrottlingMiddleware(BaseMiddleware):
    """Middleware для rate limiting"""
    
    def __init__(self, rate_limit: int = None):
        self.rate_limit = rate_limit or settings.RATE_LIMIT_REQUESTS
        self.user_timings: Dict[int, datetime] = {}
        super().__init__()
    
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        user_id = event.from_user.id
        current_time = datetime.now()
        
        # Проверка последнего действия пользователя
        if user_id in self.user_timings:
            time_passed = (current_time - self.user_timings[user_id]).total_seconds()
            
            if time_passed < 1:  # Меньше секунды
                # Игнорируем слишком частые запросы
                if isinstance(event, CallbackQuery):
                    await event.answer("⚠️ Слишком быстро! Подождите немного.", show_alert=True)
                return
        
        # Обновляем время последнего действия
        self.user_timings[user_id] = current_time
        
        # Очистка старых записей (каждые 10 минут)
        if len(self.user_timings) > 1000:
            cutoff_time = current_time - timedelta(minutes=10)
            self.user_timings = {
                uid: time for uid, time in self.user_timings.items()
                if time > cutoff_time
            }
        
        return await handler(event, data)