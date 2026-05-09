"""
Хендлер руны дня.
"""

import random
import logging
from datetime import date

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.filters import Command

from database import get_user
from knowledge.runes import get_all_runes, get_rune_by_id, format_rune_detailed
from utils.formatters import get_rune_image_path
from utils.keyboards import back_kb
from utils.md_sanitize import sanitize_md
from handlers.start import _safe_edit

logger = logging.getLogger(__name__)
daily_router = Router()


async def callback_daily_menu(callback: CallbackQuery):
    """Показать руну дня."""
    await cmd_daily(callback)
    await callback.answer()


@daily_router.message(Command("daily"))
async def cmd_daily(event):
    """Руна дня — случайная руна с предсказанием."""
    runes = list(get_all_runes())
    rune = random.choice(runes)

    is_reversed = random.choice([True, False]) if rune.get("reversed") else False

    text = (
        f"ᚠ *Руна дня*\n\n"
        f"*{rune['name']}* {'🔄 (перевёрнута)' if is_reversed else ''}\n\n"
    )

    if is_reversed and rune.get("reversed"):
        text += f"*Значение:*\n{rune['reversed']}\n\n"
    else:
        text += f"*Значение:*\n{rune['interpretation']}\n\n"

    text += f"🔑 *Ключевые слова:* {', '.join(rune['keywords'])}\n"
    text += f"\n💡 *Совет дня:* {_get_daily_advice(rune, is_reversed)}"

    # Пробуем с картинкой
    img_path = get_rune_image_path(rune["id"])
    msg = event if not hasattr(event, "message") else event.message

    if img_path:
        try:
            await msg.answer_photo(
                FSInputFile(img_path),
                caption=sanitize_md(text),
                reply_markup=back_kb("menu_main"),
            )
            return
        except Exception:
            pass

    if hasattr(event, "message") and hasattr(event, "answer"):
        await event.answer()
    await msg.answer(sanitize_md(text), reply_markup=back_kb("menu_main"))


def _get_daily_advice(rune: dict, is_reversed: bool) -> str:
    """Совет дня на основе руны."""
    advice_map = {
        "fehu": "Цени то, что имеешь, и делись изобилием с другими.",
        "uruz": "Найди в себе силу действовать. Ты сильнее, чем думаешь.",
        "thurisaz": "Защити свои границы. Иногда нужно сказать «нет».",
        "ansuz": "Слушай мудрых. Ответ уже рядом.",
        "raidho": "Двигайся вперёд. Путь открыт.",
        "kenaz": "Зажги свой внутренний огонь. Творчество — твоя сила.",
        "gebo": "Будь открыт к дарам. Равновесие в отношениях — ключ.",
        "wunjo": "Найди радость в простых вещах. Счастье уже здесь.",
        "hagalaz": "Прими перемены. Разрушение — начало нового.",
        "naudhiz": "Терпение и выдержка. Нужда учит мудрости.",
        "isa": "Замри и подожди. Не время действовать — время наблюдать.",
        "jera": "Пожинай плоды. Всему своё время.",
        "eihwaz": "Будь стоек. Ты выдержишь это испытание.",
        "perthro": "Доверься судьбе. Не всё можно контролировать.",
        "algiz": "Ты под защитой высших сил. Доверяй интуиции.",
        "sowilo": "Время сиять! Ты — свет в этой ситуации.",
        "tiwaz": "Поступай по чести. Справедливость восторжествует.",
        "berkano": "Заботься о ростках нового. Семя уже проросло.",
        "ehwaz": "Найди союзника. Вместе вы сильнее.",
        "mannaz": "Познай себя. Ответы внутри.",
        "laguz": "Плыви по течению. Интуиция ведёт тебя.",
        "ingwaz": "Позволь созреть. Результат уже близок.",
        "dagaz": "Рассвет наступает. Грядёт прорыв!",
        "othala": "Вспомни свои корни. Предки дают тебе силу.",
    }

    advice = advice_map.get(rune["id"], "Прислушайся к себе сегодня.")

    if is_reversed:
        advice += " 🌫 Значение может быть ослаблено или заблокировано."

    return advice
