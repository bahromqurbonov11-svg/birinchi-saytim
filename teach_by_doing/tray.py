"""Pastki paneldagi (soat yonidagi) belgi. Rangi holatni ko'rsatadi:
yashil — yozilmoqda, kulrang — pauza, qizil — ovoz yozilmoqda.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from .keys import hotkey_label

if TYPE_CHECKING:
    from .recorder import Recorder

COLORS = {
    "recording": (52, 199, 89),
    "paused": (142, 142, 147),
    "voice": (255, 59, 48),
    "problem": (255, 149, 0),
}
TITLES = {
    "recording": "teach-by-doing — yozilmoqda",
    "paused": "teach-by-doing — pauza",
    "voice": "teach-by-doing — ovoz yozilmoqda",
    "problem": "teach-by-doing — muammo ustida ishlanmoqda",
}


def make_icon(state: str, size: int = 64):
    """Qorong'i doira ichida rangli nuqta."""
    from PIL import Image, ImageDraw

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, size - 2, size - 2), fill=(30, 30, 32, 255))
    pad = size // 4
    d.ellipse((pad, pad, size - pad, size - pad), fill=COLORS.get(state, COLORS["recording"]) + (255,))
    return img


class Tray:
    def __init__(self, recorder: "Recorder"):
        import pystray
        from pystray import Menu, MenuItem as Item

        self.r = recorder
        hk = recorder.cfg.hotkeys

        def label(text, spec):
            return f"{text}    {hotkey_label(spec)}" if spec else text

        menu = Menu(
            Item(lambda _: TITLES[self.state()], None, enabled=False),
            Menu.SEPARATOR,
            Item(label("Skrinshot (hudud)", hk.screenshot), lambda: self.r.screenshot(region=True)),
            Item("Skrinshot (butun ekran)", lambda: self.r.screenshot(region=False)),
            Item(lambda _: label("Ovozni to'xtatish" if self.r.voice.recording else "Ovozli izoh", hk.voice),
                 lambda: self.r.toggle_voice()),
            Item(lambda _: label("Muammo: tugatdim" if self.r.problem else "Muammo: boshladim", hk.marker),
                 lambda: self.r.marker()),
            Menu.SEPARATOR,
            Item("Pauza", lambda: self.r.toggle_pause(), checked=lambda _: self.r.paused),
            Item("Sessiya papkasini ochish", lambda: self._open_folder()),
            Menu.SEPARATOR,
            Item("Tugatish va hisobot", lambda: self.r.quit()),
        )
        self.icon = pystray.Icon("teach-by-doing", make_icon("recording"), TITLES["recording"], menu)

    def state(self) -> str:
        if self.r.voice.recording:
            return "voice"
        if self.r.paused:
            return "paused"
        return "problem" if self.r.problem else "recording"

    def refresh(self) -> None:
        st = self.state()
        self.icon.icon = make_icon(st)
        self.icon.title = TITLES[st]
        try:
            self.icon.update_menu()
        except Exception:  # noqa: BLE001
            pass

    def notify(self, message: str) -> None:
        try:
            self.icon.notify(message, "teach-by-doing")
        except Exception:  # noqa: BLE001
            pass

    def _open_folder(self) -> None:
        import os
        import subprocess
        import sys

        path = str(self.r.s.dir.resolve())
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606
        else:
            subprocess.Popen(["xdg-open", path])  # noqa: S603,S607

    def run(self, setup) -> None:
        """Bloklaydi; menyudan "Tugatish" bosilganda yoki stop() chaqirilganda qaytadi."""
        def _setup(icon):
            icon.visible = True
            setup()

        self.icon.run(setup=_setup)

    def stop(self) -> None:
        self.icon.stop()
