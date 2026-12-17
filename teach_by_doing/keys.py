"""Tugma nomlari va kombinatsiyalar (pynput obyektlaridan mustaqil qism)."""
from __future__ import annotations

MODIFIERS = {
    "ctrl": "Ctrl", "ctrl_l": "Ctrl", "ctrl_r": "Ctrl",
    "alt": "Alt", "alt_l": "Alt", "alt_r": "Alt", "alt_gr": "AltGr",
    "shift": "Shift", "shift_l": "Shift", "shift_r": "Shift",
    "cmd": "Win", "cmd_l": "Win", "cmd_r": "Win",
}
MOD_ORDER = ["Ctrl", "Alt", "AltGr", "Shift", "Win"]

# Fayl bilan bog'liq kombinatsiyalar -> hodisa turi
FILE_COMBOS = {
    "Ctrl+S": "save",
    "Ctrl+Shift+S": "save_as",
    "Ctrl+O": "open",
    "Ctrl+N": "new",
}


def vk_to_name(vk: int | None) -> str | None:
    if vk is None:
        return None
    if 65 <= vk <= 90 or 48 <= vk <= 57:
        return chr(vk)
    if 112 <= vk <= 135:
        return f"F{vk - 111}"
    return None


def combo_string(mods: set[str], key_name: str) -> str:
    ordered = [m for m in MOD_ORDER if m in mods]
    return "+".join(ordered + [key_name])


def pynput_hotkey_to_combo(hk: str) -> str:
    """'<ctrl>+<alt>+s' -> 'Ctrl+Alt+S' (o'z hotkeylarimizni filtrlash uchun)."""
    mods, key = set(), ""
    for part in hk.split("+"):
        part = part.strip()
        if part.startswith("<") and part.endswith(">"):
            name = part[1:-1]
            if name in MODIFIERS:
                mods.add(MODIFIERS[name])
            else:
                key = name.capitalize()
        else:
            key = part.upper()
    return combo_string(mods, key)
