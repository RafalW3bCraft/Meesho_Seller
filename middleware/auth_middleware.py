import logging
from typing import Callable, Dict, Any, Awaitable, Optional, List
from datetime import datetime, timezone
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database.models import User, Employee, Company
from utils.validators import is_valid_telegram_user

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        telegram_user = None
        if isinstance(event, (Message, CallbackQuery)):
            telegram_user = event.from_user

        if not is_valid_telegram_user(telegram_user):
            logger.warning(f"Invalid user in event: {event}")
            return

        session = data.get("session")
        if not session or not isinstance(session, AsyncSession):
            logger.error("No database session in middleware data")
            return

        user = await self._get_or_create_user(session, telegram_user)
        if not user:
            telegram_id = telegram_user.id if telegram_user else "unknown"
            logger.error(f"Failed to get/create user for Telegram ID {telegram_id}")
            return

        user.last_active = datetime.now(timezone.utc)
        await session.commit()

        data["user"] = user
        data["telegram_user"] = telegram_user

        companies = await self._get_user_companies(session, user.id)
        data["user_companies"] = companies

        current_company = None
        if companies:
            current_company = companies[0]

        data["current_company"] = current_company

        if current_company:
            employee = await self._get_employee(session, user.id, current_company.id)
            data["employee"] = employee
            data["permissions"] = employee.permissions if employee else {}
        else:
            data["employee"] = None
            data["permissions"] = {}

        return await handler(event, data)

    async def _get_or_create_user(
        self, 
        session: AsyncSession, 
        telegram_user
    ) -> Optional[User]:
        try:
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_user.id)
            )
            user = result.scalar_one_or_none()

            if user:
                updated = False
                if user.username != telegram_user.username:
                    user.username = telegram_user.username
                    updated = True
                if user.first_name != telegram_user.first_name:
                    user.first_name = telegram_user.first_name
                    updated = True
                if user.last_name != telegram_user.last_name:
                    user.last_name = telegram_user.last_name
                    updated = True
                if user.language_code != telegram_user.language_code:
                    user.language_code = telegram_user.language_code
                    updated = True

                if updated:
                    await session.commit()

                return user
            else:
                user = User(
                    telegram_id=telegram_user.id,
                    username=telegram_user.username,
                    first_name=telegram_user.first_name,
                    last_name=telegram_user.last_name,
                    language_code=telegram_user.language_code
                )
                session.add(user)
                await session.commit()
                await session.refresh(user)
                return user

        except Exception as e:
            logger.error(f"Error in _get_or_create_user: {e}")
            await session.rollback()
            return None

    async def _get_user_companies(
        self, 
        session: AsyncSession, 
        user_id: int
    ) -> List[Company]:
        try:
            result = await session.execute(
                select(Company)
                .join(Employee)
                .where(
                    Employee.user_id == user_id,
                    Employee.is_active == True,
                    Company.is_active == True
                )
                .order_by(Company.created_at.desc())
            )
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"Error getting user companies: {e}")
            return []

    async def _get_employee(
        self, 
        session: AsyncSession, 
        user_id: int, 
        company_id: int
    ) -> Optional[Employee]:
        try:
            result = await session.execute(
                select(Employee).where(
                    Employee.user_id == user_id,
                    Employee.company_id == company_id,
                    Employee.is_active == True
                )
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting employee: {e}")
            return None
