"""
Мастера-рунологи для консультаций.
"""

MASTERS = [
    # Список будет пополняться
]


def get_all_masters():
    return [m for m in MASTERS if m.get("is_active", True)]


def get_master_by_id(master_id: str):
    for m in MASTERS:
        if m["id"] == master_id and m.get("is_active", True):
            return m
    return None
