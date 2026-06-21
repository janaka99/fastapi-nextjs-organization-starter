from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url,echo=settings.debug, pool_pre_ping=True)
async_session_maker = async_sessionmaker(bind=engine,class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    """All ORM models (Part B) inherit from this."""
    pass

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: yields a session, closes it after the request."""
    async with async_session_maker() as session:
        yield session