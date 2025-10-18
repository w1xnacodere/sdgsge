"""
AURORA Platform - Database Connection
"""
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
    AsyncEngine
)
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from config.settings import settings
from database.models import Base


class Database:
    """Класс для управления подключением к БД"""
    
    def __init__(self):
        self.engine: AsyncEngine = None
        self.session_maker: async_sessionmaker = None
    
    def init(self):
        """Инициализация подключения"""
        self.engine = create_async_engine(
            settings.database_url,
            echo=False,  # True для дебага SQL запросов
            pool_pre_ping=True,
        )
        
        self.session_maker = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False
        )
    
    async def create_tables(self):
        """Создание всех таблиц"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def drop_tables(self):
        """Удаление всех таблиц (осторожно!)"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    
    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Контекстный менеджер для сессий"""
        async with self.session_maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()
    
    async def close(self):
        """Закрытие подключения"""
        if self.engine:
            await self.engine.dispose()


# Глобальный экземпляр
db = Database()