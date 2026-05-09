"""
Админ-панель.
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from database import get_user
from handlers.start import _safe_edit

logger = logging.getLogger(__name__)
admin_router = Router()


@admin_router.message(Command("admin"))
async def cmd_admin(message: Message):
    """Админ-панель."""
    user = await get_user(telegram_id=message.from_user.id)
    from config import config

    if message.from_user.id not in config.admin_ids:
        await message.answer("❌ Нет доступа")
        return

    from database import get_user, get_session
    from sqlalchemy import select, func
    from models import User, SpreadHistory, ConsultationBooking

    async with get_session() as session:
        total_users = (await session.execute(select(func.count(User.id)))).scalar()
        total_spreads = (await session.execute(select(func.count(SpreadHistory.id)))).scalar()
        total_consultations = (await session.execute(select(func.count(ConsultationBooking.id)))).scalar()

    text = (
        f"👨‍💻 *Админ-панель Рунолога*\n\n"
        f"👥 Пользователей: *{total_users}*\n"
        f"🔮 Раскладов: *{total_spreads}*\n"
        f"📋 Консультаций: *{total_consultations}*"
    )
    await message.answer(text)
