"""
Форматтеры для рун: текстовое отображение, пути к изображениям.
"""

import os
import logging
from knowledge.runes import get_rune_by_id

logger = logging.getLogger(__name__)

ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

# Маппинг рун → имена файлов (если есть изображения)
_RUNE_IMAGE_MAP = {
    "fehu": "fehu.png", "uruz": "uruz.png", "thurisaz": "thurisaz.png",
    "ansuz": "ansuz.png", "raidho": "raidho.png", "kenaz": "kenaz.png",
    "gebo": "gebo.png", "wunjo": "wunjo.png", "hagalaz": "hagalaz.png",
    "naudhiz": "naudhiz.png", "isa": "isa.png", "jera": "jera.png",
    "eihwaz": "eihwaz.png", "perthro": "perthro.png", "algiz": "algiz.png",
    "sowilo": "sowilo.png", "tiwaz": "tiwaz.png", "berkano": "berkano.png",
    "ehwaz": "ehwaz.png", "mannaz": "mannaz.png", "laguz": "laguz.png",
    "ingwaz": "ingwaz.png", "dagaz": "dagaz.png", "othala": "othala.png",
    "wyrd": "wyrd.png",
}


def format_rune_short(rune: dict) -> str:
    """Краткое описание руны для списков."""
    rev = " 🔄" if rune.get("reversed") else ""
    return f"{rune['name']} — {rune['meaning']}{rev}"


def format_rune_detailed(rune: dict) -> str:
    """Полное описание руны."""
    text = f"*{rune['name']}* — {rune['meaning']}\n\n"
    text += f"🔤 Транслитерация: *{rune['letter']}*\n"
    aett_num = (rune['number'] - 1) // 8 + 1 if rune['number'] else 0
    text += f"🏷 Категория: *Эттир {aett_num}*\n"
    text += f"🌿 Стихия: *{rune['element']}*\n"
    text += f"🎨 Цвет: *{rune['color']}*\n"
    text += f"💎 Камень: *{rune['stone']}*\n\n"
    text += f"📖 *Значение:*\n{rune['interpretation']}\n\n"
    text += f"🔑 *Ключевые слова:* {', '.join(rune['keywords'])}\n"
    if rune.get("reversed"):
        text += f"\n🔄 *В перевёрнутом виде:*\n{rune['reversed']}"
    return text


def get_rune_image_path(rune_id: str) -> str:
    """Получить путь к изображению руны (если есть)."""
    filename = _RUNE_IMAGE_MAP.get(rune_id)
    if not filename:
        return None
    path = os.path.join(ASSETS_DIR, "runes", filename)
    if os.path.exists(path):
        return path
    return None
