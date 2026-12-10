"""Chuẩn hoá & tách từ dùng chung (hỗ trợ tiếng Việt có/không dấu)."""
import re
import unicodedata


def fold(s: str) -> str:
    """Hạ chữ thường, bỏ dấu tiếng Việt (đ -> d)."""
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


_STOP = {fold(w) for w in (
    "và của là các có được cho với trong khi một những này đó để từ theo tại không như thì hay hoặc "
    "đã sẽ bị về cũng nào gì sao bao nhiêu thế nào bởi nên mà the a an of to in and or is are for on"
).split()}


def tokens(text: str, bigrams: bool = True) -> list[str]:
    words = [w for w in re.findall(r"\w+", fold(text)) if w not in _STOP]
    if bigrams:
        words = words + [f"{a}_{b}" for a, b in zip(words, words[1:])]
    return words
