import re

_MD_CHARS = r'_*[]()~`>#+-=|{}.!'

def sanitize_md(text: str) -> str:
    """Escape markdown special characters to prevent parse errors."""
    result = []
    for ch in text:
        if ch in _MD_CHARS:
            result.append("\\" + ch)
        else:
            result.append(ch)
    return "".join(result)
