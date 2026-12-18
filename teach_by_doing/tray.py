"""Pastki paneldagi (soat yonidagi) belgi. Rangi holatni ko'rsatadi:
ko'k — tayyor (yozilmayapti), yashil — yozilmoqda, to'q sariq — muammo ochiq,
kulrang — pauza, qizil — ovoz yozilmoqda.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from .keys import hotkey_label

if TYPE_CHECKING:
    from .controller import Controller

COLORS = {
    "idle": (10, 132, 255),
    "recording": (52, 199, 89),
    "paused": (142, 142, 147),
    "voice": (255, 59, 48),
    "problem": (255, 149, 0),
}
TITLES = {
    "idle": "teach-by-doing — tayyor (yozilmayapti)",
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
    def __init__(self, ctl: "Controller", show_window=lambda: None):
        import pystray
        from pystray import Menu, MenuItem as Item

        self.ctl = ctl
        self.show_window = show_window
        hk = ctl.cfg.hotkeys

        def label(text, spec):
            return f"{text}    {hotkey_label(spec)}" if spec else text

        def recording(_=None):
            return ctl.rec is not None

        def bg(fn):
            import threading

            return lambda: threading.Thread(target=fn, daemon=True).start()

        menu = Menu(
            Item("Oynani ochish", lambda: self.show_window(), default=True),  # chap tugma bilan bosish
            Item(lambda _: TITLES[self.state()], None, enabled=False),
            Menu.SEPARATOR,
            Item("Boshlash", bg(ctl.start), visible=lambda _: not recording()),
            Item(lambda _: label("Muammo: hal bo'ldi" if ctl.rec and ctl.rec.problem else "Muammo: boshlash",
                                 hk.marker + (" ×2" if hk.marker and ctl.cfg.problem_double_press else "")),
                 bg(ctl.problem), visible=recording),
            Item(label("Skrinshot (hudud)", hk.screenshot), bg(lambda: ctl.screenshot(True)), visible=recording),
            Item("Pauza", bg(ctl.toggle_pause), checked=lambda _: bool(ctl.rec and ctl.rec.paused),
                 visible=recording),
            Item("Tugatish", bg(self._finish), visible=recording),
            Item("AI uchun tayyorlash", bg(self._prepare),
                 visible=lambda _: ctl.state == "finished"),
            Menu.SEPARATOR,
            Item("Chiqish", bg(ctl.quit)),
        )
        self.icon = pystray.Icon("teach-by-doing", make_icon("idle"), TITLES["idle"], menu)

    def _finish(self):
        self.ctl.finish()
        self.show_window()

    def _prepare(self):
        if self.ctl.prepare_ai():
            self.ctl.open_result()

    def state(self) -> str:
        r = self.ctl.rec
        if r is None:
            return "idle"
        if r.voice.recording:
            return "voice"
        if r.paused:
            return "paused"
        return "problem" if r.problem else "recording"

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

    def run(self, setup) -> None:
        """Bloklaydi; stop() chaqirilganda qaytadi."""
        def _setup(icon):
            icon.visible = True
            setup()

        self.icon.run(setup=_setup)

    def stop(self) -> None:
        self.icon.stop()
