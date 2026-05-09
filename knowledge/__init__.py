"""
Экспорт данных для Рунолога.
"""

from knowledge.runes import (
    get_all_runes, get_rune_by_id, get_runes_by_category,
    get_categories, format_rune_short, format_rune_detailed, RUNES,
)

# Futhark
ALL_RUNES = RUNES

# Расклады
from knowledge.spreads import SPREADS, get_spread_by_key, get_spread_keys

# Уроки
from knowledge.lessons import LESSONS, get_level_lessons, get_all_questions_for_level

# Игры
from knowledge.games import GAMES, get_level_details

# Мастера
from knowledge.masters import get_all_masters, get_master_by_id

# Конфигурация
BOT_NAME = "Рунолог"
BOT_DESCRIPTION = "Бот по рунам: значения, расклады, обучение"
BOT_VERSION = "1.0.0"
