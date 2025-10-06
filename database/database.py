import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    create_async_engine, 
    AsyncSession, 
    async_sessionmaker,
    AsyncEngine
)
from sqlalchemy.pool import NullPool

from config import config
from .models import Base

logger = logging.getLogger(__name__)

engine: AsyncEngine = None
async_session_factory: async_sessionmaker = None


async def init_db() -> None:
    global engine, async_session_factory

    try:
        db_url = config.DATABASE_URL.replace('postgresql://', 'postgresql+asyncpg://')
        
        ssl_mode = None
        if '?' in db_url:
            base_url, params = db_url.split('?', 1)
            param_dict = {}
            for param in params.split('&'):
                if '=' in param:
                    key, value = param.split('=', 1)
                    param_dict[key] = value
            
            if 'sslmode' in param_dict:
                ssl_mode = param_dict.pop('sslmode')
            
            param_dict.pop('channel_binding', None)
            
            remaining_params = '&'.join([f"{k}={v}" for k, v in param_dict.items()])
            db_url = base_url if not remaining_params else f"{base_url}?{remaining_params}"
        
        connect_args = {}
        if ssl_mode == 'require' or 'neon.tech' in db_url:
            connect_args["ssl"] = True
        
        engine = create_async_engine(
            db_url,
            echo=config.DEBUG,
            poolclass=NullPool if config.DEBUG else None,
            pool_pre_ping=True,
            pool_recycle=3600,
            connect_args=connect_args
        )

        async_session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        logger.info("Database initialized successfully")

    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


async def close_db() -> None:
    global engine

    if engine:
        await engine.dispose()
        logger.info("Database connection closed")


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    if not async_session_factory:
        raise RuntimeError("Database not initialized. Call init_db() first.")

    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with get_session() as session:
        yield session
