"""
Start handler: приветствие, главное меню, навигация.
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command

from database import get_user
from utils.keyboards import main_menu_kb, main_menu_inline_kb, back_kb
from utils.md_sanitize import sanitize_md

logger = logging.getLogger(__name__)
start_router = Router()


async def _safe_edit(message, text, reply_markup=None):
    """Безопасное редактирование с fallback."""
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except Exception:
        await message.answer(text, reply_markup=reply_markup)


@start_router.message(CommandStart())
async def cmd_start(message: Message):
    """Приветствие."""
    user = await get_user(telegram_id=message.from_user.id)
    name = message.from_user.first_name or "друг"

    await message.answer(
        sanitize_md(
            f"🌟 *Добро пожаловать в Рунолог!*\n\n"
            f"Привет, {name}! Я — бот по рунам Старшего Футарка. "
            f"Могу рассказать о значении каждой руны, сделать расклад, "
            f"провести обучение и многое другое.\n\n"
            f"🗡 Выбери раздел в меню:"
        ),
        reply_markup=main_menu_kb(),
    )
    await message.answer("👇 *Навигация:*", reply_markup=main_menu_inline_kb())


@start_router.message(Command("help"))
async def cmd_help(message: Message):
    """Помощь."""
    text = (
        "❓ *Помощь по Рунологу*\n\n"
        "ᚠ */daily* — Руна дня\n"
        "🔍 */rune [название]* — Значение руны\n"
        "🔮 */spread* — Сделать расклад\n"
        "📚 */learn* — Обучение\n"
        "🎮 */quiz* — Тест на знание рун\n"
        "👤 */profile* — Мой профиль\n"
        "📖 */glossary* — Словарь рун\n"
        "👨‍🏫 */masters* — Консультации рунологов\n"
        "⭐ */subscribe* — Премиум\n\n"
        "Просто напиши название руны — я найду её значение! 🪄"
    )
    await message.answer(text, reply_markup=back_kb())


# ─── Текстовые команды меню ─────────────────────────────────────────────

@start_router.message(Command("menu"))
@start_router.message(F.text == "◀️ Главное меню")
@start_router.message(F.text.in_({"🔮 Расклады", "📚 Обучение", "🎮 Игры", "📖 Словарь рун",
                                   "ᚠ Руна дня", "👤 Профиль", "⭐ Премиум",
                                   "🔍 Поиск руны", "📜 История",
                                   "👨‍🏫 Мастера"}))
async def main_menu_nav(message: Message):
    """Навигация по Reply-клавиатуре."""
    text = message.text

    if text == "🔮 Расклады":
        from handlers.spread import show_spreads_menu
        await show_spreads_menu(message)
    elif text == "📚 Обучение":
        from handlers.learning import callback_learning_menu
        await callback_learning_menu(message)
    elif text == "🎮 Игры":
        from handlers.games import show_games_menu
        await show_games_menu(message)
    elif text == "📖 Словарь рун":
        from handlers.cards import cmd_glossary
        await cmd_glossary(message)
    elif text == "ᚠ Руна дня":
        from handlers.daily import cmd_daily
        await cmd_daily(message)
    elif text == "👤 Профиль":
        from handlers.profile import cmd_profile
        await cmd_profile(message)
    elif text == "⭐ Премиум":
        from handlers.premium import cmd_premium
        await cmd_premium(message)
    elif text == "🔍 Поиск руны":
        from handlers.cards import cmd_search_rune
        await cmd_search_rune(message)
    elif text == "📜 История":
        from database import get_user, get_spread_history
        from utils.keyboards import back_kb
        user = await get_user(telegram_id=message.from_user.id)
        history = await get_spread_history(user.id, limit=10)
        if not history:
            await message.answer(
                "📜 *История раскладов*\n\nУ тебя пока нет сохранённых раскладов.",
                reply_markup=back_kb(),
            )
        else:
            lines = ["📜 *История раскладов*\n"]
            for h in history:
                date_str = h.created_at.strftime("%d.%m.%Y %H:%M")
                q = f" — {h.question[:50]}..." if h.question else ""
                lines.append(f"• *{h.spread_name}*{q} ({date_str})")
            await message.answer(
                "\n".join(lines),
                reply_markup=back_kb(),
            )
    elif text == "👨‍🏫 Мастера":
        from handlers.masters import show_masters_list
        await show_masters_list(message)


# ─── Inline callback: menu:xxx ───────────────────────────────────────────

@start_router.callback_query(F.data.startswith("menu:"))
async def callback_menu_sections(callback: CallbackQuery):
    """Обработка callback-ов главного меню."""
    section = callback.data.split(":")[1]
    await callback.answer()

    handlers_map = {
        "daily": ("handlers.daily", "callback_daily_menu"),
        "spreads": ("handlers.spread", "show_spreads_menu"),
        "learning": ("handlers.learning", "callback_learning_menu"),
        "games": ("handlers.games", "show_games_menu"),
        "card_search": ("handlers.cards", "show_search_menu"),
        "profile": ("handlers.profile", "callback_profile_menu"),
        "subscribe": ("handlers.premium", "callback_subscribe_menu"),
    }

    handler_info = handlers_map.get(section)
    if handler_info:
        module_path, func_name = handler_info
        import importlib
        mod = importlib.import_module(module_path)
        func = getattr(mod, func_name)
        await func(callback)
        return

    # fallback
    await _safe_edit(
        callback.message,
        "🌟 *Рунолог*\n\nРаздел в разработке.",
        reply_markup=back_kb("menu_main"),
    )


@start_router.callback_query(F.data == "menu_main")
async def callback_main_menu(callback: CallbackQuery):
    """Вернуться в главное меню."""
    await callback.answer()
    await _safe_edit(
        callback.message,
        "🌟 *Рунолог*\n\nВыбери раздел:",
        reply_markup=main_menu_inline_kb(),
    )


@start_router.message(Command("start"))
async def cmd_fallback_start(message: Message):
    """Fallback для /start."""
    await cmd_start(message)
