"""
Данные для игр и викторин по рунам.
"""

GAMES = {
    "guess_rune": {
        "key": "guess_rune",
        "name": "Угадай руну",
        "description": "Угадай руну по описанию и ключевым словам.",
        "is_premium": False,
    },
    "match_meaning": {
        "key": "match_meaning",
        "name": "Найди значение",
        "description": "Сопоставь руну с её значением. Тренируй память.",
        "is_premium": False,
    },
    "speed_quiz": {
        "key": "speed_quiz",
        "name": "Спринт по рунам",
        "description": "10 быстрых вопросов на время. Проверь свои знания!",
        "is_premium": True,
    },
    "ettir_master": {
        "key": "ettir_master",
        "name": "Мастер эттиров",
        "description": "Определи, к какому эттиру относится руна. Для продвинутых.",
        "is_premium": True,
    },
}


def get_level_details(level: str) -> dict:
    """Вернуть детали игры/уровня."""
    return GAMES.get(level)
