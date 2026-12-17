"""Asosiy yozib oluvchi: sichqoncha, klaviatura, aktiv oyna, hotkeylar."""
from __future__ import annotations

import re
import threading
import time

from . import winapi
from .capture import VoiceRecorder, take_screenshot
from .config import Config
from .events import Session
from .keys import FILE_COMBOS, MODIFIERS, combo_string, pynput_hotkey_to_combo, vk_to_name
from .privacy import should_record_text
from .textbuffer import TextBuffer

FILENAME_RE = re.compile(r"([\w\-. ()\[\]]+\.[A-Za-z0-9]{2,5})")


class Recorder:
    def __init__(self, cfg: Config, session: Session):
        self.cfg = cfg
        self.s = session
        self.paused = False
        self.stop_event = threading.Event()
        self._mods: set[str] = set()
        self._window: winapi.WindowInfo | None = None
        self.voice = VoiceRecorder(cfg.audio_samplerate, cfg.voice_max_seconds)
        self.voice.on_auto_stop = self._voice_done
        self.text = TextBuffer(self._emit_text, self._text_allowed, cfg.text_flush_seconds)
        hk = cfg.hotkeys
        self._own_combos = {pynput_hotkey_to_combo(x) for x in (hk.screenshot, hk.voice, hk.marker, hk.pause, hk.quit)}

    # ---------- yordamchilar ----------
    def _ctx(self) -> dict:
        w = self._window
        return {"app": w.process, "window": w.title} if w else {}

    def _emit_text(self, text: str, redacted: bool) -> None:
        if redacted:
            self.s.log("type", redacted=True, **self._ctx())
        else:
            self.s.log("type", text=text, **self._ctx())

    def _text_allowed(self) -> bool:
        return should_record_text(
            focused_is_password=winapi.focused_is_password(),
            window_title=self._window.title if self._window else None,
            sensitive_words=self.cfg.sensitive_title_words,
        )

    # ---------- oyna ----------
    def _poll_windows(self) -> None:
        while not self.stop_event.is_set():
            self.text.tick()
            if not self.paused:
                w = winapi.active_window()
                if w and (self._window is None or w.key() != self._window.key()):
                    self.text.flush("window")
                    prev = self._window
                    self._window = w
                    self.s.log("window", app=w.process, window=w.title)
                    # Bitta oyna ichida sarlavha o'zgarib, fayl nomi paydo bo'lsa — ehtimol fayl ochildi
                    if prev and prev.hwnd == w.hwnd:
                        m = FILENAME_RE.search(w.title)
                        if m and m.group(1) not in prev.title:
                            self.s.log("file", action="opened?", file=m.group(1).strip(), app=w.process)
            time.sleep(self.cfg.window_poll_seconds)

    # ---------- sichqoncha ----------
    def on_click(self, x, y, button, pressed):
        if not pressed or self.paused:
            return
        self.text.flush("click")
        el = winapi.element_at(int(x), int(y))
        data = {"x": int(x), "y": int(y), "button": getattr(button, "name", str(button))}
        if el:
            if el.pop("is_password", False):
                el["name"] = "[parol maydoni]"
            data["element"] = el
        self.s.log("click", **data, **self._ctx())

    # ---------- klaviatura ----------
    def on_press(self, key):
        name = getattr(key, "name", None)
        if name in MODIFIERS:
            self._mods.add(MODIFIERS[name])
            return
        if self.paused:
            return
        real_mods = self._mods - {"Shift"}
        if real_mods:
            key_name = vk_to_name(getattr(key, "vk", None)) or (name.capitalize() if name else None)
            if key_name is None:
                ch = getattr(key, "char", None)
                key_name = ch.upper() if ch and ch.isprintable() else "?"
            combo = combo_string(self._mods, key_name)
            if combo in self._own_combos:
                return
            self.text.flush("combo")
            self.s.log("hotkey", combo=combo, **self._ctx())
            if combo in FILE_COMBOS:
                self.s.log("file", action=FILE_COMBOS[combo], **self._ctx())
            return
        if name == "backspace":
            self.text.backspace()
        elif name in ("enter", "tab"):
            self.text.flush(name)
            self.s.log("key", key=name.capitalize(), **self._ctx())
        elif name == "space":
            self.text.add(" ")
        elif name is not None:
            # Esc, F-tugmalar, strelkalar va h.k.
            if name in ("esc", "delete") or name.startswith("f"):
                self.text.flush(name)
                self.s.log("key", key=name.capitalize(), **self._ctx())
        else:
            ch = getattr(key, "char", None)
            if ch and ch.isprintable():
                self.text.add(ch)

    def on_release(self, key):
        name = getattr(key, "name", None)
        if name in MODIFIERS:
            self._mods.discard(MODIFIERS[name])

    # ---------- hotkeylar ----------
    def screenshot(self):
        if self.paused:
            return
        n = self.s.next_index("screen")
        path = self.s.screens_dir / f"screen_{n:03d}.png"
        try:
            take_screenshot(path)
            self.s.log("screenshot", file=f"screens/{path.name}", **self._ctx())
            print(f"[+] Skrinshot: {path.name}")
        except Exception as e:  # noqa: BLE001
            self.s.log("error", where="screenshot", message=str(e))

    def toggle_voice(self):
        if self.voice.recording:
            res = self.voice.stop()
            if res:
                self._voice_done(*res)
            return
        if self.paused:
            return
        n = self.s.next_index("voice")
        path = self.s.audio_dir / f"voice_{n:03d}.wav"
        try:
            self.voice.start(path)
            self.s.log("voice_start", file=f"audio/{path.name}", **self._ctx())
            print("[*] Ovoz yozilmoqda... (to'xtatish: yana Ctrl+Alt+V)")
        except Exception as e:  # noqa: BLE001
            self.s.log("error", where="voice", message=str(e))

    def _voice_done(self, path, seconds):
        self.s.log("voice", file=f"audio/{path.name}", seconds=seconds)
        print(f"[+] Ovozli izoh saqlandi: {path.name} ({seconds} s)")

    def marker(self):
        if self.paused:
            return
        self.text.flush("marker")
        n = self.s.next_index("marker")
        self.s.log("marker", n=n, **self._ctx())
        print(f"[!] Muammo belgisi #{n}")

    def toggle_pause(self):
        self.text.flush("pause")
        self.paused = not self.paused
        self.s.log("pause" if self.paused else "resume")
        print("[||] Pauza" if self.paused else "[>] Davom etmoqda")

    def quit(self):
        self.stop_event.set()

    # ---------- ishga tushirish ----------
    def run(self) -> None:
        from pynput import keyboard, mouse

        hk = self.cfg.hotkeys
        hotkeys = keyboard.GlobalHotKeys({
            hk.screenshot: self.screenshot,
            hk.voice: self.toggle_voice,
            hk.marker: self.marker,
            hk.pause: self.toggle_pause,
            hk.quit: self.quit,
        })
        kl = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
        ml = mouse.Listener(on_click=self.on_click)
        poller = threading.Thread(target=self._poll_windows, daemon=True)

        self.s.log("session_start")
        for x in (hotkeys, kl, ml, poller):
            x.start()
        try:
            while not self.stop_event.wait(0.2):
                pass
        except KeyboardInterrupt:
            pass
        finally:
            for x in (hotkeys, kl, ml):
                x.stop()
            self.text.flush("quit")
            if self.voice.recording:
                res = self.voice.stop()
                if res:
                    self._voice_done(*res)
            self.s.log("session_end")
            self.s.close()

