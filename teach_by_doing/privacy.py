"""Maxfiylik qoidalari. Asosiy qoida: parol maydoniga yozilgan matn HECH QACHON saqlanmaydi."""
from __future__ import annotations


def title_is_sensitive(title: str | None, words: list[str]) -> bool:
    if not title:
        return False
    low = title.lower()
    return any(w.lower() in low for w in words)


def should_record_text(*, focused_is_password: bool | None, window_title: str | None, sensitive_words: list[str]) -> bool:
    """Matn yozib olinsinmi?

    focused_is_password=None — aniqlab bo'lmadi (masalan UIA ishlamadi).
    Shubha bo'lsa ham yozmaymiz emas: faqat aniq parol maydoni yoki xavfli sarlavha bloklanadi,
    lekin UIA umuman ishlamasa xavfsizlik uchun matn yozilmaydi.
    """
    if focused_is_password is None:
        return False
    if focused_is_password:
        return False
    return not title_is_sensitive(window_title, sensitive_words)
