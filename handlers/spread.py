"""
Хендлеры раскладов на рунах.
"""

import json
import random
import logging
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.enums import ParseMode

from database import get_user, save_spread, get_spread_history, check_daily_spread_limit
from knowledge.runes import get_all_runes, get_rune_by_id
from knowledge.spreads import SPREADS, get_spread_by_key
from utils.keyboards import spread_categories_kb, spread_result_kb, back_kb
from utils.formatters import get_rune_image_path
from utils.md_sanitize import sanitize_md

logger = logging.getLogger(__name__)
spread_router = Router()


async def show_spreads_menu(event):
    """Показать меню раскладов."""
    msg = event if not hasattr(event, "message") else event.message
    if hasattr(event, "answer"):
        await event.answer()

    text = (
        "🔮 *Расклады на рунах*\n\n"
        "Выбери тип расклада:\n"
        "⭐ — премиум-расклады с глубоким разбором"
    )
    await handlers_start_safe_edit(msg, text, reply_markup=spread_categories_kb())


def handlers_start_safe_edit(msg, text, reply_markup=None):
    """Import-safe version."""
    from handlers.start import _safe_edit
    return _safe_edit(msg, text, reply_markup)


@spread_router.callback_query(F.data.startswith("spread:"))
async def callback_do_spread(callback: CallbackQuery):
    """Выполнить расклад."""
    spread_key = callback.data.split(":", 1)[1]
    spread = get_spread_by_key(spread_key)
    if not spread:
        await callback.answer("Расклад не найден")
        return

    user = await get_user(telegram_id=callback.from_user.id)

    # Проверка премиум
    if spread.get("is_premium") and user.subscription_status != "premium":
        await callback.answer("❌ Премиум-расклад. Оформи подписку: /subscribe", show_alert=True)
        return

    # Проверка лимита
    if not await check_daily_spread_limit(user.id):
        await callback.answer("❌ Лимит бесплатных раскладов на сегодня. Купи Премиум!", show_alert=True)
        return

    count = spread["card_count"]
    all_runes = list(get_all_runes())
    random.shuffle(all_runes)
    selected = all_runes[:count]

    results = []
    for i, rune in enumerate(selected):
        is_reversed = random.choice([True, False]) if rune.get("reversed") else False
        results.append({
            "rune_id": rune["id"],
            "position": spread["positions"][i],
            "is_reversed": is_reversed,
        })

    # Сохраняем
    record = await save_spread(
        user_id=user.id,
        spread_name=spread["name"],
        cards_json=json.dumps(results, ensure_ascii=False),
        question=None,
    )

    # Форматируем результат
    text = f"🔮 *{spread['name']}*\n\n"
    for r in results:
        rune = get_rune_by_id(r["rune_id"])
        if not rune:
            continue
        rev = "🔄 (перевёрнута)" if r["is_reversed"] else ""
        text += f"*{r['position']}:* {rune['name']} {rev}\n"
        if r["is_reversed"] and rune.get("reversed"):
            text += f"_{rune['reversed'][:200]}_\n\n"
        else:
            text += f"_{rune['interpretation'][:200]}_\n\n"

    msg = callback.message

    # Пробуем отправить с первой картинкой
    if results:
        first = results[0]
        rune = get_rune_by_id(first["rune_id"])
        if rune:
            img_path = get_rune_image_path(rune["id"])
            if img_path:
                try:
                    from aiogram.types import FSInputFile
                    await msg.answer_photo(
                        FSInputFile(img_path),
                        caption=sanitize_md(text),
                        reply_markup=spread_result_kb(str(record.id)),
                    )
                    await callback.answer()
                    return
                except Exception:
                    pass

    await handlers_start_safe_edit(
        msg,
        sanitize_md(text),
        reply_markup=spread_result_kb(str(record.id)),
    )
    await callback.answer()
