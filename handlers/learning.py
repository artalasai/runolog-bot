"""
Хендлер обучения: уроки, тесты, прогресс.
"""

import random
import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

from database import get_user, get_lesson_progress, save_lesson_progress
from knowledge.lessons import LESSONS, get_level_lessons, get_all_questions_for_level
from utils.keyboards import learning_menu_kb, lessons_list_kb, back_kb
from utils.md_sanitize import sanitize_md
from handlers.start import _safe_edit

logger = logging.getLogger(__name__)
learning_router = Router()

# Хранилище сессий тестов (in-memory)
_quiz_sessions: dict = {}


async def callback_learning_menu(event):
    """Показать меню обучения."""
    msg = event if not hasattr(event, "message") else event.message
    if hasattr(event, "answer"):
        await event.answer()

    text = (
        "📚 *Обучение рунам*\n\n"
        "5 уровней. Изучай руны последовательно.\n"
        "После каждого урока — тест для закрепления."
    )
    await _safe_edit(msg, text, reply_markup=learning_menu_kb())


@learning_router.callback_query(F.data.startswith("learning_level:"))
async def callback_learning_level(callback: CallbackQuery):
    """Показать уроки уровня."""
    level_id = int(callback.data.split(":")[1])
    user = await get_user(telegram_id=callback.from_user.id)

    lessons = get_level_lessons(level_id)

    # Получаем прогресс
    lesson_list_display = []
    for lesson in lessons:
        lid = next(k for k, v in LESSONS.items() if v == lesson)
        progress = await get_lesson_progress(user.id, lid)
        lesson_list_display.append({
            "lesson_id": lid,
            "order": lesson["order"],
            "title": lesson["title"],
            "completed": progress is not None and progress.completed,
        })

    await callback.answer()
    await _safe_edit(
        callback.message,
        f"📚 *Уровень {level_id}*\n\nВыбери урок:",
        reply_markup=lessons_list_kb(str(level_id), lesson_list_display),
    )


@learning_router.callback_query(F.data.startswith("lesson_view:"))
async def callback_lesson_view(callback: CallbackQuery):
    """Показать содержание урока."""
    lesson_id = callback.data.split(":", 1)[1]
    lesson = LESSONS.get(lesson_id)

    if not lesson:
        await callback.answer("Урок не найден")
        return

    user = await get_user(telegram_id=callback.from_user.id)
    progress = await get_lesson_progress(user.id, lesson_id)

    text = f"*{lesson['title']}*\n\n"
    text += lesson["content"]

    buttons = []
    if progress and progress.completed:
        buttons.append([InlineKeyboardButton(text="📝 Пройти тест снова", callback_data=f"lesson_test:{lesson_id}")])
        text += "\n\n✅ *Урок пройден!*"
    else:
        buttons.append([InlineKeyboardButton(text="📝 Пройти тест", callback_data=f"lesson_test:{lesson_id}")])

    buttons.append([InlineKeyboardButton(text="◀️ К урокам", callback_data=f"learning_level:{lesson['level']}")])

    await callback.answer()
    await _safe_edit(
        callback.message,
        sanitize_md(text),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )


# ========== ТЕСТЫ ==========

@learning_router.callback_query(F.data.startswith("lesson_test:"))
async def callback_lesson_test(callback: CallbackQuery):
    """Начать тест урока."""
    lesson_id = callback.data.split(":", 1)[1]
    lesson = LESSONS.get(lesson_id)

    if not lesson or not lesson.get("questions"):
        await callback.answer("Вопросов нет")
        return

    questions = lesson["questions"]
    session_key = f"{callback.from_user.id}:{lesson_id}"
    _quiz_sessions[session_key] = {"correct": 0, "total": len(questions)}

    await callback.answer()
    await _show_question(callback.message, session_key, 0, questions)


@learning_router.callback_query(F.data.startswith("level_test:"))
async def callback_level_test(callback: CallbackQuery):
    """Начать тест уровня (30 случайных вопросов)."""
    level_id = callback.data.split(":")[1]
    all_qs = get_all_questions_for_level(int(level_id))
    if not all_qs:
        await callback.answer("Нет вопросов для этого уровня")
        return

    questions = random.sample(all_qs, min(30, len(all_qs)))
    session_key = f"lvl:{callback.from_user.id}:{level_id}"
    _quiz_sessions[session_key] = {"correct": 0, "total": len(questions), "questions": questions}

    await callback.answer()
    await _show_question(callback.message, session_key, 0, questions)


@learning_router.callback_query(F.data.startswith("level_full_test:"))
async def callback_level_full_test(callback: CallbackQuery):
    """Начать полный тест уровня (все вопросы)."""
    level_id = callback.data.split(":")[1]
    questions = get_all_questions_for_level(int(level_id))
    if not questions:
        await callback.answer("Нет вопросов для этого уровня")
        return

    session_key = f"full:{callback.from_user.id}:{level_id}"
    _quiz_sessions[session_key] = {"correct": 0, "total": len(questions), "questions": questions}

    await callback.answer()
    await _show_question(callback.message, session_key, 0, questions)


@learning_router.callback_query(F.data.startswith("test_answer:"))
async def callback_test_answer(callback: CallbackQuery):
    """Обработка ответа на вопрос теста."""
    parts = callback.data.split(":")
    session_key = parts[1]
    chosen = int(parts[2])
    q_index = int(parts[3])

    session = _quiz_sessions.get(session_key)
    if not session:
        await callback.answer("❌ Сессия теста истекла. Начни заново.")
        return

    # Определяем, какой список вопросов использовать
    if "questions" in session:
        questions = session["questions"]
    else:
        # Урок: ищем по session_key
        parts_key = session_key.split(":")
        if len(parts_key) == 2:
            lesson_key = parts_key[1]
            lesson = LESSONS.get(lesson_key)
            questions = lesson["questions"] if lesson else []
        else:
            await callback.answer("Ошибка формата сессии")
            return

    if q_index >= len(questions):
        await callback.answer("Ошибка индекса вопроса")
        return

    is_correct = int(questions[q_index]["correct"]) == chosen
    if is_correct:
        session["correct"] += 1

    # Показываем результат ответа
    correct_text = questions[q_index]["options"][questions[q_index]["correct"]]
    feedback = "✅ Верно!" if is_correct else f"❌ Неверно. Правильный ответ: *{correct_text}*"

    next_idx = q_index + 1
    if next_idx >= session["total"]:
        # Тест завершён
        score = session["correct"]
        total = session["total"]
        del _quiz_sessions[session_key]

        # Сохраняем прогресс (только для уроков)
        if "questions" not in session:
            parts_key = session_key.split(":")
            if len(parts_key) == 2:
                lesson_id = parts_key[1]
                user = await get_user(telegram_id=callback.from_user.id)
                await save_lesson_progress(user.id, lesson_id, completed=True, score=score)

        pct = int(score / total * 100)
        await _safe_edit(
            callback.message,
            f"{feedback}\n\n🎉 *Тест завершён!*\n\nРезультат: *{score} / {total}* ({pct}%)\n"
            f"{'👏 Отлично!' if pct >= 80 else '📖 Есть над чем поработать!'}",
            reply_markup=back_kb("learning_menu"),
        )
    else:
        # Следующий вопрос
        await _show_question(callback.message, session_key, next_idx, questions)

    await callback.answer()


async def _show_question(message, session_key, q_index, questions):
    """Показать вопрос теста."""
    q = questions[q_index]
    total = len(questions)
    text = f"*Вопрос {q_index + 1} / {total}*\n\n{q['question']}"

    buttons = []
    for i, opt in enumerate(q["options"]):
        buttons.append([
            InlineKeyboardButton(
                text=opt,
                callback_data=f"test_answer:{session_key}:{i}:{q_index}",
            )
        ])

    await _safe_edit(message, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
