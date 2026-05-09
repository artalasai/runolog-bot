"""
Клавиатуры для Рунолога.
"""

from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
)


def main_menu_kb() -> ReplyKeyboardMarkup:
    """Главное меню (Reply)."""
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="ᚠ Руна дня")],
        [KeyboardButton(text="🔮 Расклады"), KeyboardButton(text="🎮 Игры")],
        [KeyboardButton(text="📚 Обучение"), KeyboardButton(text="📖 Словарь рун")],
        [KeyboardButton(text="🔍 Поиск руны"), KeyboardButton(text="📜 История")],
        [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="⭐ Премиум")],
        [KeyboardButton(text="👨‍🏫 Мастера")],
    ], resize_keyboard=True)


def main_menu_inline_kb() -> InlineKeyboardMarkup:
    """Главное меню (Inline)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="ᚠ Руна дня", callback_data="menu:daily")],
        [InlineKeyboardButton(text="🔮 Расклады", callback_data="menu:spreads"),
         InlineKeyboardButton(text="🎮 Игры", callback_data="menu:games")],
        [InlineKeyboardButton(text="📚 Обучение", callback_data="menu:learning"),
         InlineKeyboardButton(text="📖 Словарь рун", callback_data="glossary_menu")],
        [InlineKeyboardButton(text="🔍 Поиск руны", callback_data="menu:card_search"),
         InlineKeyboardButton(text="📜 История", callback_data="spread_history")],
        [InlineKeyboardButton(text="👤 Профиль", callback_data="menu:profile"),
         InlineKeyboardButton(text="⭐ Премиум", callback_data="menu:subscribe")],
        [InlineKeyboardButton(text="👨‍🏫 Консультации", callback_data="masters_menu")],
    ])


def back_kb(destination: str = "menu_main") -> InlineKeyboardMarkup:
    """Кнопка «Назад»."""
    text = "◀️ Главное меню" if destination == "menu_main" else "◀️ Назад"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text, callback_data=destination)],
    ])


# ========== РУНЫ ==========

def rune_categories_kb() -> InlineKeyboardMarkup:
    """Список категорий рун (эттиров)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔥 Первый эттир (1-8)", callback_data="rune_cat:first")],
        [InlineKeyboardButton(text="⚡ Второй эттир (9-16)", callback_data="rune_cat:second")],
        [InlineKeyboardButton(text="🌳 Третий эттир (17-24)", callback_data="rune_cat:third")],
        [InlineKeyboardButton(text="☯ Все руны", callback_data="rune_cat:all")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="menu_main")],
    ])


def rune_list_kb(category: str, runes: list) -> InlineKeyboardMarkup:
    """Список рун категории."""
    buttons = []
    for r in runes:
        rev = "🔄" if r.get("reversed") else ""
        buttons.append([
            InlineKeyboardButton(
                text=f"{r['name']} {rev}",
                callback_data=f"rune_view:{r['id']}",
            )
        ])
    # Разбиваем на ряды по 2
    rows = [buttons[i:i+2] for i in range(0, len(buttons), 2)]
    rows.append([InlineKeyboardButton(text="◀️ К категориям", callback_data="glossary_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def rune_detail_kb(rune_id: str) -> InlineKeyboardMarkup:
    """Кнопки для детального просмотра руны."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📖 Изучать", callback_data=f"rune_study:toggle:{rune_id}")],
        [InlineKeyboardButton(text="◀️ К списку", callback_data="rune_cat:all")],
    ])


# ========== РАСКЛАДЫ ==========

def spread_categories_kb() -> InlineKeyboardMarkup:
    """Категории раскладов."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🃏 1 руна (Совет, День)", callback_data="spread:one_rune")],
        [InlineKeyboardButton(text="🔱 3 руны (Прошлое-Настоящее-Будущее)", callback_data="spread:three_runes")],
        [InlineKeyboardButton(text="🌟 Крест рун (4 руны)", callback_data="spread:cross")],
        [InlineKeyboardButton(text="🌀 Путь Норн (7 рун) ⭐", callback_data="spread:norns_path")],
        [InlineKeyboardButton(text="🌳 Иггдрасиль (9 рун) ⭐", callback_data="spread:world_tree")],
        [InlineKeyboardButton(text="🔥 Норны (судьба) ⭐", callback_data="spread:norn")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="menu_main")],
    ])


def spread_result_kb(spread_id: str) -> InlineKeyboardMarkup:
    """Кнопки после расклада."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📤 Поделиться", callback_data=f"spread_share_menu:{spread_id}")],
        [InlineKeyboardButton(text="🔄 Новый расклад", callback_data="menu:spreads")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="menu_main")],
    ])


def spread_share_kb(spread_id: str) -> InlineKeyboardMarkup:
    """Меню поделиться раскладом."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Текстом", callback_data=f"spread_share:{spread_id}")],
        [InlineKeyboardButton(text="🖼 Для Stories", callback_data=f"spread_story:{spread_id}")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data=f"spread_back:{spread_id}")],
    ])


# ========== ОБУЧЕНИЕ ==========

def learning_menu_kb() -> InlineKeyboardMarkup:
    """Меню обучения."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📘 Уровень 1 — Основы", callback_data="learning_level:1")],
        [InlineKeyboardButton(text="📗 Уровень 2 — Эттиры", callback_data="learning_level:2")],
        [InlineKeyboardButton(text="📙 Уровень 3 — Толкование", callback_data="learning_level:3")],
        [InlineKeyboardButton(text="📕 Уровень 4 — Расклады", callback_data="learning_level:4")],
        [InlineKeyboardButton(text="📓 Уровень 5 — Мастерство", callback_data="learning_level:5")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="menu_main")],
    ])


def lessons_list_kb(level_id: str, lessons: list) -> InlineKeyboardMarkup:
    """Список уроков уровня."""
    buttons = []
    for lesson in lessons:
        status = "✅" if lesson.get("completed") else "📖"
        buttons.append([
            InlineKeyboardButton(
                text=f'{status} {lesson["order"]}. {lesson["title"]}',
                callback_data=f"lesson_view:{lesson.get('lesson_id', '')}",
            )
        ])
    buttons.append([InlineKeyboardButton(
        text="🧪 Тест уровня (30 вопросов)",
        callback_data=f"level_test:{level_id}",
    )])
    buttons.append([InlineKeyboardButton(
        text="🔬 Полный тест (все вопросы)",
        callback_data=f"level_full_test:{level_id}",
    )])
    buttons.append([InlineKeyboardButton(text="◀️ К уровням", callback_data="learning_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ========== ИГРЫ ==========

def games_menu_kb() -> InlineKeyboardMarkup:
    """Меню игр."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎯 Угадай руну", callback_data="game:guess_rune")],
        [InlineKeyboardButton(text="🧩 Найди значение", callback_data="game:match_meaning")],
        [InlineKeyboardButton(text="⚡ Спринт по рунам ⭐", callback_data="game:speed_quiz")],
        [InlineKeyboardButton(text="🏆 Мастер эттиров ⭐", callback_data="game:ettir_master")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="menu_main")],
    ])


# ========== ПРОФИЛЬ ==========

def profile_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Моя статистика", callback_data="profile:stats")],
        [InlineKeyboardButton(text="🃏 Выбор колоды", callback_data="profile:decks")],
        [InlineKeyboardButton(text="📋 Мои консультации", callback_data="my_consultations")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="menu_main")],
    ])
