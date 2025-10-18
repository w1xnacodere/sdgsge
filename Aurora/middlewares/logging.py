"""
AURORA Platform - Logging Middleware
"""
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
import logging

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseMiddleware):
    """Middleware для логирования действий"""
    
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        user_id = event.from_user.id
        username = event.from_user.username
        
        if isinstance(event, Message):
            event_type = "message"
            event_data = event.text or "[media]"
        else:
            event_type = "callback"
            event_data = event.data
        
        logger.info(
            f"[{event_type}] User {user_id} (@{username}): {event_data}"
        )
        
        return await handler(event, data)