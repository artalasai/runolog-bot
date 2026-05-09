"""
Игры и викторины по рунам.
"""

import random
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

from database import get_user
from knowledge.runes import get_all_runes, get_rune_by_id, get_runes_by_category
from utils.keyboards import games_menu_kb, back_kb
from utils.md_sanitize import sanitize_md
from handlers.start import _safe_edit

logger = logging.getLogger(__name__)
games_router = Router()

# In-memory session storage for games
_game_sessions: dict = {}


async def show_games_menu(event):
    """Показать меню игр."""
    msg = event if not hasattr(event, "message") else event.message
    if hasattr(event, "answer"):
        await event.answer()
    await _safe_edit(
        msg,
        "🎮 *Игры и викторины по рунам*\n\n"
        "Проверь свои знания в увлекательной форме!\n"
        "⭐ — премиум-игры с расширенными режимами.",
        reply_markup=games_menu_kb(),
    )


@games_router.callback_query(F.data.startswith("game:"))
async def callback_game_start(callback: CallbackQuery):
    """Запустить игру."""
    game_key = callback.data.split(":", 1)[1]
    user = await get_user(telegram_id=callback.from_user.id)

    # Проверка премиум
    premium_games = {"speed_quiz", "ettir_master"}
    if game_key in premium_games and user.subscription_status != "premium":
        await callback.answer("❌ Эта игра для Премиум. /subscribe", show_alert=True)
        return

    games = {
        "guess_rune": _start_guess_rune,
        "match_meaning": _start_match_meaning,
        "speed_quiz": _start_speed_quiz,
        "ettir_master": _start_ettir_master,
    }

    func = games.get(game_key)
    if func:
        await func(callback)
    else:
        await callback.answer("Игра не найдена")


async def _start_guess_rune(callback: CallbackQuery):
    """Угадай руну по описанию."""
    runes = list(get_all_runes())
    rune = random.choice(runes)
    session_key = f"guess:{callback.from_user.id}"

    # 4 варианта ответа
    all_ids = [r["id"] for r in runes]
    wrong = random.sample([r for r in all_ids if r != rune["id"]], 3)
    options = [rune["id"]] + wrong
    random.shuffle(options)

    _game_sessions[session_key] = {"rune_id": rune["id"], "correct": 0, "total": 0}

    text = (
        f"🎯 *Угадай руну!*\n\n"
        f"{rune['interpretation'][:200]}...\n\n"
        f"*Какая это руна?*"
    )

    buttons = []
    for opt in options:
        r = get_rune_by_id(opt)
        if r:
            buttons.append([InlineKeyboardButton(
                text=r["name"],
                callback_data=f"guess_answer:{session_key}:{rune['id']}:{opt}",
            )])

    await callback.answer()
    await _safe_edit(callback.message, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))


@games_router.callback_query(F.data.startswith("guess_answer:"))
async def callback_guess_answer(callback: CallbackQuery):
    """Ответ в игре «Угадай руну»."""
    parts = callback.data.split(":")
    session_key = f"guess:{callback.from_user.id}"
    correct_id = parts[2]
    chosen_id = parts[3]

    rune = get_rune_by_id(correct_id)
    correct_name = rune["name"] if rune else "?"

    is_correct = correct_id == chosen_id
    session = _game_sessions.get(session_key)
    if session:
        session["total"] += 1
        if is_correct:
            session["correct"] += 1

    feedback = f"{'✅' if is_correct else '❌'} *{correct_name}* — {rune['meaning'] if rune else '?'}"

    score = session.get("correct", 0) if session else 0
    total = session.get("total", 1) if session else 1

    await _safe_edit(
        callback.message,
        f"{feedback}\n\nСчёт: {score}/{total}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Ещё", callback_data="game:guess_rune")],
            [InlineKeyboardButton(text="◀️ К играм", callback_data="menu:games")],
        ]),
    )
    await callback.answer()


async def _start_match_meaning(callback: CallbackQuery):
    """Найди значение руны."""
    runes = list(get_all_runes())
    rune = random.choice(runes)

    # Собираем 4 варианта значений
    meanings = [rune["meaning"]]
    other = [r for r in runes if r["id"] != rune["id"]]
    if len(other) >= 3:
        meanings.extend(random.choice(other)["meaning"] for _ in range(3))
        random.shuffle(meanings)

    session_key = f"match:{callback.from_user.id}"
    _game_sessions[session_key] = {"rune_id": rune["id"], "correct_meaning": rune["meaning"]}

    text = f"🧩 *Найди значение*\n\nКакое значение у руны *{rune['name']}*?"

    buttons = []
    for m in meanings:
        buttons.append([InlineKeyboardButton(
            text=m,
            callback_data=f"match_answer:{session_key}:{rune['id']}:{m}",
        )])

    await callback.answer()
    await _safe_edit(callback.message, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))


@games_router.callback_query(F.data.startswith("match_answer:"))
async def callback_match_answer(callback: CallbackQuery):
    """Ответ в игре «Найди значение»."""
    parts = callback.data.split(":", 3)
    session_key = f"match:{callback.from_user.id}"
    rune_id = parts[2]
    chosen = parts[3]

    rune = get_rune_by_id(rune_id)
    is_correct = chosen == rune["meaning"] if rune else False

    feedback = "✅ Верно!" if is_correct else f"❌ *{rune['name'] if rune else '?'}* — _{rune['meaning'] if rune else '?'}_"

    await _safe_edit(
        callback.message,
        feedback,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Ещё", callback_data="game:match_meaning")],
            [InlineKeyboardButton(text="◀️ К играм", callback_data="menu:games")],
        ]),
    )
    await callback.answer()


async def _start_speed_quiz(callback: CallbackQuery):
    """Спринт по рунам — 10 вопросов."""
    session_key = f"speed:{callback.from_user.id}"
    runes = random.sample(list(get_all_runes()), min(10, len(get_all_runes())))

    questions = []
    for rune in runes:
        meanings = [rune["meaning"]]
        others = [r for r in get_all_runes() if r["id"] != rune["id"]]
        if len(others) >= 3:
            meanings.extend(random.choice(others)["meaning"] for _ in range(3))
            random.shuffle(meanings)
        questions.append({
            "rune": rune,
            "correct": rune["meaning"],
            "options": meanings,
        })

    _game_sessions[session_key] = {"questions": questions, "index": 0, "correct": 0}
    await _show_speed_question(callback.message, session_key)
    await callback.answer()


async def _show_speed_question(message, session_key):
    """Показать вопрос спринта."""
    session = _game_sessions.get(session_key)
    if not session:
        return

    idx = session["index"]
    questions = session["questions"]

    if idx >= len(questions):
        # Конец
        score = session["correct"]
        total = len(questions)
        del _game_sessions[session_key]
        await _safe_edit(
            message,
            f"⚡ *Спринт завершён!*\n\nРезультат: *{score}/{total}*\n"
            f"{'Отлично! 🏆' if score >= 8 else 'Неплохо! 📚'}",
            reply_markup=back_kb("menu:games"),
        )
        return

    q = questions[idx]
    text = f"⚡ *Спринт* ({idx + 1}/{len(questions)})\n\nЗначение руны *{q['rune']['name']}*?"

    buttons = []
    for opt in q["options"]:
        buttons.append([InlineKeyboardButton(
            text=opt,
            callback_data=f"speed_answer:{session_key}:{q['rune']['id']}:{opt}",
        )])
    await _safe_edit(message, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))


@games_router.callback_query(F.data.startswith("speed_answer:"))
async def callback_speed_answer(callback: CallbackQuery):
    """Ответ в спринте."""
    parts = callback.data.split(":", 3)
    session_key = f"speed:{callback.from_user.id}"
    rune_id = parts[2]
    chosen = parts[3]

    rune = get_rune_by_id(rune_id)
    is_correct = chosen == rune["meaning"] if rune else False

    session = _game_sessions.get(session_key)
    if session and is_correct:
        session["correct"] += 1
    if session:
        session["index"] += 1

    await _show_speed_question(callback.message, session_key)
    await callback.answer()


async def _start_ettir_master(callback: CallbackQuery):
    """Мастер эттиров — определи эттир руны."""
    runes = list(get_all_runes())
    rune = random.choice(runes)

    session_key = f"ettir:{callback.from_user.id}"
    _game_sessions[session_key] = {"rune_id": rune["id"]}

    text = (
        f"🏆 *Мастер эттиров*\n\n"
        f"К какому эттиру относится руна *{rune['name']}*?\n\n"
        f"Подсказка: {rune['meaning']}"
    )

    await _safe_edit(
        callback.message,
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔥 Первый (1-8)", callback_data=f"ettir_answer:{session_key}:{rune['id']}:first")],
            [InlineKeyboardButton(text="⚡ Второй (9-16)", callback_data=f"ettir_answer:{session_key}:{rune['id']}:second")],
            [InlineKeyboardButton(text="🌳 Третий (17-24)", callback_data=f"ettir_answer:{session_key}:{rune['id']}:third")],
        ]),
    )
    await callback.answer()


@games_router.callback_query(F.data.startswith("ettir_answer:"))
async def callback_ettir_answer(callback: CallbackQuery):
    """Ответ в мастере эттиров."""
    parts = callback.data.split(":")
    session_key = f"ettir:{callback.from_user.id}"
    rune_id = parts[2]
    chosen = parts[3]

    rune = get_rune_by_id(rune_id)
    is_correct = rune["category"] == chosen if rune else False
    category_name = {"first": "Первый", "second": "Второй", "third": "Третий"}
    correct_cat = category_name.get(rune["category"], "?") if rune else "?"

    feedback = (
        f"{'✅ Да!' if is_correct else '❌ Нет.'} "
        f"*{rune['name'] if rune else '?'}* — "
        f"*{correct_cat}* эттир (№{rune['number'] if rune else '?'})."
    )

    await _safe_edit(
        callback.message,
        feedback,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Ещё", callback_data="game:ettir_master")],
            [InlineKeyboardButton(text="◀️ К играм", callback_data="menu:games")],
        ]),
    )
    await callback.answer()
