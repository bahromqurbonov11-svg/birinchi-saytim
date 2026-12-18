"""Dasturning asosiy oynasi: Boshlash → (yig'iladi) → Tugatish → AI uchun tayyorlash → Papkani ochish.

Tk talabi bo'yicha hamma narsa UiThread oqimida ishlaydi; uzoq amallar alohida oqimda.
"""
from __future__ import annotations

import threading

from .controller import IDLE, RECORDING, Controller
from .keys import hotkey_label

BG = "#1c1c1e"
FG = "#f2f2f7"
MUTED = "#8e8e93"
GREEN = "#34c759"
ORANGE = "#ff9500"
BLUE = "#0a84ff"
BTN = "#2c2c2e"
TITLE = "teach-by-doing"


def _fmt(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600:d}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60:02d}:{s % 60:02d}"


def hint_text(ctl: Controller) -> str:
    hk = ctl.cfg.hotkeys
    lines = []
    if hk.marker:
        times = "2 marta" if ctl.cfg.problem_double_press else "1 marta"
        lines.append(f"{hotkey_label(hk.marker)}  ({times})  —  muammo: boshlash / tugatish, avto-skrinshot")
    if hk.screenshot:
        lines.append(f"{hotkey_label(hk.screenshot)}  —  qo'shimcha skrinshot (hududni belgilang)")
    return "\n".join(lines)


REGISTRY_LIMIT = 10  # oynada ko'pi bilan shuncha muammo; eskilari bitta "+N ✓" ga yig'iladi
REGISTRY_COLS = 5


def registry_view(problems: list[dict], now: float, limit: int = REGISTRY_LIMIT) -> tuple[int, list[tuple[str, str]]]:
    """Muammolar reyestri: (yashirilgan tugaganlar soni, [(matn, holat)]).

    holat: "done" — tugagan ✓, "open" — jarayonda ⏳ (o'tgan vaqt bilan), "unfinished" — yakunlanmagan.
    Ochiq muammo doim ko'rinadi; ko'p bo'lsa eng eskilari yashiriladi — oyna to'lib ketmaydi.
    """
    items = []
    for p in problems:
        if p.get("end") is None:
            items.append((f"#{p['n']} ⏳ {_fmt(now - p['start'])}", "open"))
        elif p.get("unfinished"):
            items.append((f"#{p['n']} ✕", "unfinished"))
        else:
            items.append((f"#{p['n']} ✓", "done"))
    hidden = max(0, len(items) - limit)
    if hidden:
        hidden += 1  # "+N" belgisi uchun joy
        items = items[hidden:]
    return hidden, items


class MainWindow:
    def __init__(self, root, ctl: Controller, ui=None):
        import tkinter as tk

        self.tk = tk
        self.ctl, self.ui = ctl, ui
        self.top = tk.Toplevel(root)
        self.top.title(TITLE)
        self.top.configure(bg=BG, padx=22, pady=18)
        self.top.resizable(False, False)
        self.top.protocol("WM_DELETE_WINDOW", self._close)
        try:
            from PIL import ImageTk

            from .tray import make_icon

            self._icon = ImageTk.PhotoImage(make_icon("recording", 32))
            self.top.iconphoto(False, self._icon)
        except Exception:  # noqa: BLE001
            pass

        font = "Segoe UI"
        self.status = tk.Label(self.top, bg=BG, fg=FG, font=(font, 16, "bold"), anchor="w")
        self.status.pack(fill="x")
        self.sub = tk.Label(self.top, bg=BG, fg=MUTED, font=(font, 10), anchor="w", justify="left", wraplength=380)
        self.sub.pack(fill="x", pady=(4, 10))
        self.reg = tk.Frame(self.top, bg=BG)  # muammolar reyestri
        self.reg.pack(fill="x", pady=(0, 10))
        self.btns = tk.Frame(self.top, bg=BG)
        self.btns.pack(fill="x")
        self.result = tk.Label(self.top, bg=BG, fg=GREEN, font=(font, 10), anchor="w", justify="left",
                               wraplength=380)
        self.result.pack(fill="x", pady=(10, 0))
        tk.Frame(self.top, bg=BTN, height=1).pack(fill="x", pady=(14, 8))
        self.hint = tk.Label(self.top, bg=BG, fg=MUTED, font=(font, 9), anchor="w", justify="left",
                             text=hint_text(ctl))
        self.hint.pack(fill="x")
        self._shown_state = None
        self.refresh()
        self._tick()
        self.show()

    # ---------- yordamchilar ----------
    def _button(self, text, cmd, color=BTN, fg=FG, enabled=True):
        b = self.tk.Button(self.btns, text=text, command=cmd, bg=color, fg=fg, activebackground=color,
                           activeforeground=fg, relief="flat", bd=0, font=("Segoe UI", 11, "bold"),
                           padx=14, pady=8, cursor="hand2", state="normal" if enabled else "disabled")
        b.pack(fill="x", pady=3)
        return b

    def _bg(self, fn, after=None):
        """Uzoq amalni oqimda bajarish; tugagach (ixtiyoriy) Tk oqimida after()."""
        def run():
            try:
                fn()
            finally:
                if after is not None and self.ui is not None:
                    self.ui.call(after)
        threading.Thread(target=run, daemon=True).start()

    def _hidden_then(self, fn):
        """Oynani yig'ib, so'ng amal (skrinshotga oynamiz tushmasin)."""
        self.minimize()
        self.top.after(450, lambda: self._bg(fn))

    # ---------- holat ----------
    def refresh(self):
        ctl = self.ctl
        st = ctl.state
        for w in self.btns.winfo_children():
            w.destroy()
        busy = ctl.busy
        if st == IDLE:
            self.status.configure(text="Tayyor", fg=FG)
            self.sub.configure(text="«Boshlash» ni bosing — oyna yig'iladi va ishingiz yozib olinadi. "
                                    "Muammoga duch kelsangiz — ` ni 2 marta bosing.")
            self._button("▶  Boshlash", self._start, BLUE, enabled=not busy)
            self.result.configure(text="")
        elif st == RECORDING:
            self._update_recording_text()
            problem = ctl.rec is not None and ctl.rec.problem is not None
            self._button("✔  Muammo hal bo'ldi" if problem else "⚠  Muammo: boshlash",
                         lambda: self._hidden_then(ctl.problem), ORANGE if problem else BTN, enabled=not busy)
            paused = ctl.rec is not None and ctl.rec.paused
            self._button("▶  Davom ettirish" if paused else "⏸  Pauza", lambda: self._bg(ctl.toggle_pause),
                         enabled=not busy)
            self._button("■  Tugatish", self._finish, "#ff3b30", enabled=not busy)
            self.result.configure(text="")
        else:  # FINISHED
            name = ctl.last_dir.name if ctl.last_dir else ""
            self.status.configure(text="✓  Sessiya tugadi", fg=GREEN)
            self.sub.configure(text=f"{name}\nEndi «AI uchun tayyorlash» ni bosing — bitta ZIP fayl yaratiladi.")
            self._button("🤖  AI uchun tayyorlash", lambda: self._bg(ctl.prepare_ai), BLUE, enabled=not busy)
            if ctl.last_zip is not None:
                self._button("📂  Papkani ochish", lambda: self._bg(ctl.open_result), GREEN, fg=BG)
                self.result.configure(
                    text=f"Tayyor: {ctl.last_zip.name}\nPapkadagi ZIP faylni nusxalab, AI suhbatiga joylang.")
            else:
                self.result.configure(text="")
            self._button("▶  Yangi sessiya", self._start, enabled=not busy)
        if busy:
            self.sub.configure(text="Biroz kuting…")
        self._draw_registry()
        self._shown_state = st

    def _draw_registry(self):
        import time

        tk = self.tk
        for w in self.reg.winfo_children():
            w.destroy()
        if self.ctl.state == IDLE:
            return
        problems = self.ctl.problems()
        if not problems:
            if self.ctl.state == RECORDING:
                tk.Label(self.reg, text="Muammolar: hali yo'q  ( `  ` — boshlash )", bg=BG, fg=MUTED,
                         font=("Segoe UI", 9), anchor="w").grid(row=0, column=0, columnspan=REGISTRY_COLS, sticky="w")
            return
        hidden, items = registry_view(problems, time.time())
        cells = ([(f"+{hidden} ✓", "done")] if hidden else []) + items
        colors = {"done": (GREEN, BG), "open": (ORANGE, BG), "unfinished": (BTN, MUTED)}
        tk.Label(self.reg, text="Muammolar:", bg=BG, fg=MUTED, font=("Segoe UI", 9), anchor="w").grid(
            row=0, column=0, columnspan=REGISTRY_COLS, sticky="w", pady=(0, 3))
        for i, (text, kind) in enumerate(cells):
            bg, fg = colors[kind]
            tk.Label(self.reg, text=text, bg=bg, fg=fg, font=("Segoe UI", 10, "bold"), padx=7, pady=2).grid(
                row=1 + i // REGISTRY_COLS, column=i % REGISTRY_COLS, padx=(0, 5), pady=2, sticky="w")

    def _update_recording_text(self):
        ctl = self.ctl
        rec = ctl.rec
        if rec is not None and rec.paused:
            self.status.configure(text=f"⏸  Pauza  {_fmt(ctl.elapsed())}", fg=MUTED)
        elif rec is not None and rec.problem is not None:
            self.status.configure(text=f"●  Muammo #{rec.problem[0]} jarayonda", fg=ORANGE)
        else:
            self.status.configure(text=f"●  Yozilmoqda  {_fmt(ctl.elapsed())}", fg=GREEN)
        c = ctl.counts()
        self.sub.configure(text=f"Sessiya: {_fmt(ctl.elapsed())}   ·   Skrinshotlar: {c.get('screens', 0)}\n"
                                "Oynani yopsangiz ham yozish davom etadi.")

    def _tick(self):
        if self.ctl.state == RECORDING and not self.ctl.busy:
            self._update_recording_text()
            if self.ctl.rec is not None and self.ctl.rec.problem is not None:
                self._draw_registry()  # ochiq muammo vaqti yangilanib tursin
        self.top.after(1000, self._tick)

    # ---------- tugmalar ----------
    def _start(self):
        self._bg(self.ctl.start, after=self.minimize)

    def _finish(self):
        self._bg(self.ctl.finish, after=self.show)

    def show(self):
        self.top.deiconify()
        self.top.lift()
        self.top.attributes("-topmost", True)
        self.top.after(300, lambda: self.top.attributes("-topmost", False))
        try:
            self.top.focus_force()
        except Exception:  # noqa: BLE001
            pass

    def minimize(self):
        self.top.iconify()

    def _close(self):
        if self.ctl.state == RECORDING:
            self.minimize()  # yozish to'xtamaydi
        else:
            self._bg(self.ctl.quit)
