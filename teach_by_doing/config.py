"""Sozlamalar: config.toml (ixtiyoriy) + standart qiymatlar."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path


@dataclass
class Hotkeys:
    """Kamyob ikki tugmali birikmalar. Hammasi bitta tugmada: ` (Esc ostidagi, rus tartibida Ё).

    Windowsda RegisterHotKey orqali band qilinadi — boshqa dasturga yetib bormaydi.
    Bo'sh qator = o'chirilgan. Format: "alt+`", "ctrl+shift+f9", "win+`".
    """
    screenshot: str = "alt+`"   # hudud tanlab skrinshot
    voice: str = "ctrl+`"       # ovozli izoh: boshlash / to'xtatish
    marker: str = "win+`"       # "shu yerda qiynaldim" belgisi
    pause: str = ""             # standart: faqat paneldagi belgi menyusidan
    quit: str = ""              # standart: faqat paneldagi belgi menyusidan

    def bindings(self) -> dict[str, str]:
        return {k: v for k, v in vars(self).items() if v}


@dataclass
class Config:
    sessions_dir: Path = Path("sessions")
    # Matnni bitta "type" hodisasiga yig'ish uchun pauza (soniya)
    text_flush_seconds: float = 2.0
    # Aktiv oynani tekshirish oralig'i (soniya)
    window_poll_seconds: float = 0.5
    # Ovozli izoh: maksimal davomiylik (soniya) va chastota
    voice_max_seconds: int = 120
    audio_samplerate: int = 16000
    # Word/InDesign bilan COM orqali ishlash (6-bosqich)
    app_integration: bool = True
    # Whisper (5-bosqich) — standart o'chiq
    transcribe: bool = False
    whisper_model: str = "base"  # yoki lokal papka yo'li
    whisper_language: str = ""  # "" = avtomatik aniqlash; masalan "uz", "ru", "en"
    # Bu so'zlar oyna sarlavhasida bo'lsa, matn yozilmaydi (parol menejerlari va h.k.)
    sensitive_title_words: list[str] = field(
        default_factory=lambda: ["password", "parol", "пароль", "keepass", "1password", "bitwarden", "login", "sign in"]
    )
    hotkeys: Hotkeys = field(default_factory=Hotkeys)

    @classmethod
    def load(cls, path: Path | None = None) -> "Config":
        cfg = cls()
        path = path or Path("config.toml")
        if not path.exists():
            return cfg
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        names = {f.name for f in fields(cls)}
        for key, value in data.items():
            if key == "hotkeys" and isinstance(value, dict):
                for hk, hv in value.items():
                    if hasattr(cfg.hotkeys, hk):
                        setattr(cfg.hotkeys, hk, str(hv))
            elif key == "sessions_dir":
                cfg.sessions_dir = Path(value)
            elif key in names:
                setattr(cfg, key, value)
        return cfg
