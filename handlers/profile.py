"""
Профиль пользователя.
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command

from database import get_user, get_user_stats, get_studied_count
from utils.keyboards import profile_kb, back_kb
from utils.md_sanitize import sanitize_md
from handlers.start import _safe_edit

logger = logging.getLogger(__name__)
profile_router = Router()


async def callback_profile_menu(callback: CallbackQuery):
    """Показать профиль."""
    user = await get_user(telegram_id=callback.from_user.id)
    stats = await get_user_stats(user.id)
    studied = await get_studied_count(user.id)

    sub_status = "⭐ Премиум" if user.subscription_status == "premium" else "🆓 Бесплатный"

    text = (
        f"👤 *Профиль*\n\n"
        f"ID: `{user.telegram_id}`\n"
        f"Статус: *{sub_status}*\n"
        f"Раскладов: *{stats.total_spreads}*\n"
        f"Тестов пройдено: *{stats.total_quizzes}*\n"
        f"Рун изучено: *{studied}*\n"
        f"Уровень: *{stats.level}*\n\n"
    )

    if user.subscription_until:
        text += f"📅 Премиум до: {user.subscription_until.strftime('%d.%m.%Y')}"

    await callback.answer()
    await _safe_edit(callback.message, sanitize_md(text), reply_markup=profile_kb())


@profile_router.message(Command("profile"))
async def cmd_profile(message: Message):
    """Команда /profile."""
    user = await get_user(telegram_id=message.from_user.id)
    stats = await get_user_stats(user.id)
    studied = await get_studied_count(user.id)

    sub_status = "⭐ Premium" if user.subscription_status == "premium" else "Free"

    text = (
        f"*Profile*\n\n"
        f"Status: {sub_status}\n"
        f"Spreads: {stats.total_spreads}\n"
        f"Quizzes: {stats.total_quizzes}\n"
        f"Runes studied: {studied}\n"
        f"Level: {stats.level}"
    )

    await message.answer(text, reply_markup=profile_kb())


@profile_router.callback_query(F.data == "profile:stats")
async def callback_profile_stats(callback: CallbackQuery):
    """Детальная статистика."""
    user = await get_user(telegram_id=callback.from_user.id)
    stats = await get_user_stats(user.id)

    text = (
        f"📊 *Моя статистика*\n\n"
        f"📜 Раскладов: *{stats.total_spreads}*\n"
        f"📝 Тестов: *{stats.total_quizzes}*\n"
        f"✅ Правильных ответов: *{stats.total_correct}*\n"
        f"📖 Изучено рун: *{await get_studied_count(user.id)}*\n"
        f"🔥 Серия дней: *{stats.streak_days}*\n"
        f"🏆 Уровень: *{stats.level}*"
    )

    await callback.answer()
    await _safe_edit(callback.message, text, reply_markup=back_kb("menu:profile"))
