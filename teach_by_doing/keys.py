"""Tugma nomlari, kombinatsiyalar va hotkey qatorlarini tahlil qilish (platformadan mustaqil)."""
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

# Windows RegisterHotKey modifikatorlari
MOD_FLAGS = {"Alt": 0x1, "Ctrl": 0x2, "Shift": 0x4, "Win": 0x8}
MOD_ALIASES = {"ctrl": "Ctrl", "control": "Ctrl", "alt": "Alt", "shift": "Shift",
               "win": "Win", "cmd": "Win", "super": "Win"}

# Maxsus tugmalar: nom -> virtual-key kodi
SPECIAL_VK = {
    "`": 0xC0, "grave": 0xC0, "backtick": 0xC0,
    "-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD, "\\": 0xDC, ";": 0xBA, "'": 0xDE,
    ",": 0xBC, ".": 0xBE, "/": 0xBF,
    "pause": 0x13, "scrolllock": 0x91, "insert": 0x2D, "home": 0x24, "end": 0x23,
    "pageup": 0x21, "pagedown": 0x22, "space": 0x20,
    "printscreen": 0x2C, "prtsc": 0x2C, "prtscr": 0x2C, "print": 0x2C,
}
VK_SNAPSHOT = 0x2C
# Bu tugmalar matn yozishda ishlatilmaydi — modifikatorsiz ham hotkey bo'la oladi
VK_BACKTICK = 0xC0
# Modifikatorsiz ruxsat: PrintScreen, Pause, ScrollLock, F13–F24 va ` (foydalanuvchi tanlovi:
# ` yolg'iz band bo'lsa, rus tartibida kichik "ё" yozilmaydi — README da ogohlantirilgan)
SOLO_OK = {VK_SNAPSHOT, 0x13, 0x91, VK_BACKTICK} | set(range(0x7C, 0x88))
VK_NAMES = {VK_SNAPSHOT: "PrintScreen", 0x91: "ScrollLock", 0x22: "PageDown", 0x21: "PageUp"}
for _n, _v in SPECIAL_VK.items():
    VK_NAMES.setdefault(_v, _n if len(_n) == 1 else _n.capitalize())


def split_specs(value: str) -> list[str]:
    """'printscreen, alt+`' -> ['printscreen', 'alt+`'] (bitta amalga bir nechta birikma)."""
    return [p.strip() for p in value.split(",") if p.strip()]


def vk_to_name(vk: int | None) -> str | None:
    if vk is None:
        return None
    if 65 <= vk <= 90 or 48 <= vk <= 57:
        return chr(vk)
    if 112 <= vk <= 135:
        return f"F{vk - 111}"
    return VK_NAMES.get(vk)


def combo_string(mods: set[str], key_name: str) -> str:
    ordered = [m for m in MOD_ORDER if m in mods]
    return "+".join(ordered + [key_name])


def parse_hotkey(spec: str) -> tuple[set[str], int]:
    """'alt+`' -> ({'Alt'}, 0xC0). Noto'g'ri bo'lsa ValueError."""
    parts = [p.strip().lower() for p in spec.replace(" ", "").split("+")]
    # "ctrl++" kabi holat uchun: bo'sh qism '+' tugmasini anglatmaydi — qo'llab-quvvatlanmaydi
    if not parts or any(p == "" for p in parts):
        raise ValueError(f"Noto'g'ri hotkey: {spec!r}")
    *mod_parts, key = parts
    mods: set[str] = set()
    for m in mod_parts:
        if m not in MOD_ALIASES:
            raise ValueError(f"Noma'lum modifikator {m!r} ({spec!r})")
        mods.add(MOD_ALIASES[m])
    if len(key) == 1 and key.isalnum():
        vk = ord(key.upper())
    elif key.startswith("f") and key[1:].isdigit() and 1 <= int(key[1:]) <= 24:
        vk = 0x6F + int(key[1:])
    elif key in SPECIAL_VK:
        vk = SPECIAL_VK[key]
    else:
        raise ValueError(f"Noma'lum tugma {key!r} ({spec!r})")
    if not mods and vk not in SOLO_OK:
        raise ValueError(f"Bu tugma modifikatorsiz bo'lmaydi (matn yozishga xalaqit qiladi): {spec!r}")
    return mods, vk


def hotkey_to_combo(spec: str) -> str:
    """'alt+`' -> 'Alt+`' (yozuvchidagi kombinatsiya nomi bilan bir xil format)."""
    mods, vk = parse_hotkey(spec)
    return combo_string(mods, vk_to_name(vk) or f"VK{vk:02X}")


def hotkey_label(spec: str) -> str:
    """Menyuda ko'rsatish uchun: 'printscreen, alt+`' -> 'PrintScreen / Alt+`'."""
    out = []
    for one in split_specs(spec):
        try:
            out.append(hotkey_to_combo(one))
        except ValueError:
            out.append(one)
    return " / ".join(out)


def hotkey_to_pynput(spec: str) -> str:
    """Windows bo'lmagan tizim uchun zaxira: 'alt+`' -> '<alt>+`'."""
    mods, vk = parse_hotkey(spec)
    names = {"Ctrl": "<ctrl>", "Alt": "<alt>", "Shift": "<shift>", "Win": "<cmd>"}
    key = vk_to_name(vk) or ""
    key = "<print_screen>" if vk == VK_SNAPSHOT else key.lower() if len(key) == 1 else f"<{key.lower()}>"
    return "+".join([names[m] for m in MOD_ORDER if m in mods] + [key])
