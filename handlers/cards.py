"""
Хендлеры для словаря рун, поиска, изучения.
"""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.filters import Command

from database import get_user
from knowledge.runes import get_all_runes, get_rune_by_id, get_categories, format_rune_detailed, get_runes_by_category
from knowledge import ALL_RUNES
from utils.formatters import get_rune_image_path
from utils.keyboards import (
    rune_categories_kb, rune_list_kb, rune_detail_kb, back_kb,
)
from handlers.start import _safe_edit

logger = logging.getLogger(__name__)
cards_router = Router()


@cards_router.callback_query(F.data == "glossary_menu")
async def cmd_glossary(event):
    """Словарь рун — показать категории."""
    msg = event if not hasattr(event, "message") else event.message
    text = "ᚠ *Словарь рун*\n\nВыбери категорию:"
    if hasattr(event, "answer"):
        await event.answer()
    await _safe_edit(msg, text, reply_markup=rune_categories_kb())


@cards_router.callback_query(F.data.startswith("rune_cat:"))
async def callback_rune_category(callback: CallbackQuery):
    """Показать список рун категории."""
    cat = callback.data.split(":", 1)[1]
    await callback.answer()

    runes = get_all_runes() if cat == "all" else get_runes_by_category(cat)

    # Отображаем номер в названии
    display_runes = []
    for r in runes:
        numbered_name = f"{r['number']}. {r['name']}"
        display_runes.append({**r, "name": numbered_name})

    text = f"ᚠ *Руны{' категории' if cat != 'all' else ''}* ({len(runes)}):"
    await _safe_edit(callback.message, text, reply_markup=rune_list_kb(cat, display_runes))


@cards_router.callback_query(F.data.startswith("rune_view:"))
async def callback_rune_view(callback: CallbackQuery):
    """Показать детальную информацию о руне."""
    rune_id = callback.data.split(":", 1)[1]
    rune = get_rune_by_id(rune_id)

    if not rune:
        await callback.answer("Руна не найдена")
        return

    text = format_rune_detailed(rune)

    # Отправляем фото, если есть
    img_path = get_rune_image_path(rune_id)
    if img_path:
        try:
            await callback.message.answer_photo(
                FSInputFile(img_path),
                caption=text,
                reply_markup=rune_detail_kb(rune_id),
            )
            await callback.answer()
            return
        except Exception:
            logger.warning(f"Failed to send rune photo: {img_path}")

    await _safe_edit(
        callback.message,
        text,
        reply_markup=rune_detail_kb(rune_id),
    )
    await callback.answer()


@cards_router.message(Command("rune"))
async def cmd_search_rune(message: Message):
    """Поиск руны по названию."""
    query = message.text.replace("/rune", "", 1).replace("/rune", "", 1).strip().lower()
    if not query:
        await message.answer(
            "🔍 *Поиск руны*\n\nНапиши: `/rune феху` или просто название руны в чат.",
            reply_markup=back_kb(),
        )
        return

    # Ищем по всем полям
    for rune in get_all_runes():
        if (query in rune["id"] or query in rune["name_ru"].lower()
                or query in rune["name"].lower() or query in rune["letter"].lower()):
            text = format_rune_detailed(rune)
            img_path = get_rune_image_path(rune["id"])
            if img_path:
                try:
                    await message.answer_photo(FSInputFile(img_path), caption=text)
                    return
                except Exception:
                    pass
            await message.answer(text)
            return

    await message.answer(f"❌ Руна «{query}» не найдена. Попробуй другое название.")


@cards_router.message(F.text.len() <= 30)
async def text_search_rune(message: Message):
    """Поиск руны по тексту в чате."""
    text = message.text.strip().lower()
    # Игнорируем команды и кнопки меню
    if text.startswith("/") or text in ["◀️ главное меню"]:
        return

    for rune in get_all_rune_by_name(text):
        text_out = format_rune_detailed(rune)
        img_path = get_rune_image_path(rune["id"])
        if img_path:
            try:
                await message.answer_photo(FSInputFile(img_path), caption=text_out)
                return
            except Exception:
                pass
        await message.answer(text_out)
        return


def get_all_rune_by_name(query: str) -> list:
    """Поиск руны по части имени."""
    results = []
    for rune in get_all_runes():
        if (query in rune["id"] or query in rune["name_ru"].lower()
                or query in rune["name"].lower() or query == rune["letter"].lower()):
            results.append(rune)
    return results


@cards_router.callback_query(F.data.startswith("rune_study:toggle:"))
async def callback_rune_study_toggle(callback: CallbackQuery):
    """Отметить руну как изученную."""
    rune_id = callback.data.split(":", 2)[2]
    user = await get_user(telegram_id=callback.from_user.id)

    from database import toggle_studied_card
    studied = await toggle_studied_card(user.id, rune_id)

    status = "✅ *Руна отмечена как изученная*" if studied else "📖 *Руна убрана из изученных*"
    await callback.answer(status.split("*")[1] if "*" in status else status)

    # Обновляем отображение
    rune = get_rune_by_id(rune_id)
    if rune:
        text = format_rune_detailed(rune)
        text += f"\n\n{status}"
        await _safe_edit(
            callback.message,
            text,
            reply_markup=rune_detail_kb(rune_id),
        )
    await callback.answer()


@cards_router.callback_query(F.data == "menu:card_search")
async def show_search_menu(callback: CallbackQuery):
    """Меню поиска."""
    await callback.answer()
    await _safe_edit(
        callback.message,
        "🔍 *Поиск руны*\n\nПросто напиши название руны в чат.\n\nНапример: *феху*, *ansuz*, *F*, *ᚨ*",
        reply_markup=back_kb("menu_main"),
    )
