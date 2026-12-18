"""Sozlamalar: config.toml (ixtiyoriy) + standart qiymatlar."""
from __future__ import annotations

import sys
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path


def app_dir() -> Path:
    """Dastur papkasi: .exe bo'lsa — uning yonidagi papka, aks holda joriy papka.

    .exe ni yorliq yoki Start menyusidan ochganda joriy papka boshqa bo'lishi mumkin,
    shuning uchun config.toml va sessions/ doim .exe yonida qidiriladi.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd()


@dataclass
class Hotkeys:
    """Kamyob ikki tugmali birikmalar. Hammasi bitta tugmada: ` (Esc ostidagi, rus tartibida Ё).

    Windowsda RegisterHotKey orqali band qilinadi — boshqa dasturga yetib bormaydi.
    Bo'sh qator = o'chirilgan. Format: "alt+`", "ctrl+shift+f9", "ctrl+alt+`".
    Bitta amalga bir nechta birikma vergul bilan: "printscreen, alt+`".
    """
    screenshot: str = "ctrl+`"  # hudud tanlab skrinshot
    voice: str = ""             # ovozli izoh (hozircha o'chiq; yoqish: "alt+`")
    marker: str = "`"           # muammo: 2 marta bosish — boshladim, yana 2 marta — tugatdim
    # Bir marta bosilgan ` odatdagidek yoziladi (rus tartibida ё) — dastur uni qaytarib yuboradi.
    pause: str = ""             # standart: faqat paneldagi belgi menyusidan
    quit: str = ""              # standart: faqat paneldagi belgi menyusidan

    def bindings(self) -> dict[str, str]:
        """{amal: "birikma[, birikma]"} — faqat yoqilganlari."""
        return {k: v for k, v in vars(self).items() if v}

    def specs(self) -> list[tuple[str, str]]:
        """[(amal, bitta_birikma), ...] — vergul bilan ajratilganlar alohida."""
        from .keys import split_specs

        return [(name, one) for name, value in self.bindings().items() for one in split_specs(value)]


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
    # Muammo tugmasi faqat ikki marta tez bosilganda ishlaydi (bexosdan bosilishdan himoya)
    problem_double_press: bool = True
    double_press_seconds: float = 0.45
    # Muammo boshida va oxirida avtomatik butun ekran skrinshoti
    problem_screenshots: bool = True
    # Muammo boshlanganda/tugaganda qisqa bildirishnoma (soat yonida)
    problem_notifications: bool = True
    # Tahrirdan keyin (Delete, Enter, Ctrl+V/X/Z, sudrash) avtomatik qirqilgan surat
    edit_screenshots: bool = True
    edit_shot_delay: float = 1.0          # tahrirdan keyin shuncha soniya kutib (tahrirlar ketma-ket bo'lsa — oxirgisidan)
    edit_shot_min_interval: float = 3.0   # suratlar orasida kamida shuncha soniya
    edit_shot_width: int = 600            # bosilgan joy atrofidan qirqiladigan hudud (piksel)
    edit_shot_height: int = 400
    hotkeys: Hotkeys = field(default_factory=Hotkeys)

    @classmethod
    def load(cls, path: Path | None = None) -> "Config":
        base = app_dir()
        cfg = cls()
        cfg.sessions_dir = base / cfg.sessions_dir
        path = path or base / "config.toml"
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
                p = Path(value).expanduser()
                cfg.sessions_dir = p if p.is_absolute() else base / p
            elif key in names:
                setattr(cfg, key, value)
        return cfg
