"""Asosiy yozib oluvchi: sichqoncha, klaviatura, aktiv oyna, hotkeylar.

UI (paneldagi belgi, hudud tanlash) bu yerda emas: `notify` va `on_change` orqali ulanadi."""
from __future__ import annotations

import os
import re
import threading
import time

from . import winapi
from .capture import VoiceRecorder, grab_screen, save_image
from .config import Config
from .events import Session
from .keys import FILE_COMBOS, MODIFIERS, combo_string, hotkey_to_combo, vk_to_name
from .privacy import should_record_text
from .report import EDIT_COMBOS
from .textbuffer import TextBuffer

FILENAME_RE = re.compile(r"([\w\-. ()\[\]]+\.[A-Za-z0-9]{2,5})")

DRAG_MIN_PX = 8


def crop_box(points, size: tuple[int, int], screen: tuple[int, int], origin=(0, 0)) -> tuple[int, int, int, int]:
    """Nuqtalarni (ekran koordinatasi) o'z ichiga oluvchi, kamida `size` o'lchamli, ekrandan chiqmaydigan hudud."""
    sw, sh = screen
    xs = [p[0] - origin[0] for p in points]
    ys = [p[1] - origin[1] for p in points]
    w = min(sw, max(size[0], max(xs) - min(xs) + 80))
    h = min(sh, max(size[1], max(ys) - min(ys) + 80))
    cx, cy = (min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2
    left = min(max(0, cx - w // 2), sw - w)
    top = min(max(0, cy - h // 2), sh - h)
    return int(left), int(top), int(left + w), int(top + h)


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
        self._own_combos = set()
        for _name, spec in cfg.hotkeys.specs():
            try:
                self._own_combos.add(hotkey_to_combo(spec))
            except ValueError:
                pass
        self.selecting = False  # hudud tanlash oynasi ochiq — bosishlar yozilmaydi
        self.ui = None  # overlay.UiThread (hudud tanlash uchun); None bo'lsa — butun ekran
        self.notify = print  # muhim xabarlar (tray rejimida — bildirishnoma)
        self.on_change = lambda: None  # holat o'zgardi (belgi rangini yangilash)
        self._listeners: list = []
        self._hotkeys = None
        self._pid = os.getpid()
        self.apps = None  # apps.AppMonitor (Word/InDesign); start() da yaratiladi
        self.problem: tuple[int, float] | None = None  # ochiq muammo: (raqam, boshlangan vaqt)
        # Muammolar reyestri (oyna uchun): [{"n", "start", "end", "unfinished"}]
        self.problems: list[dict] = []
        # Tahrirdan keyingi avto-surat
        self._last_point: tuple[int, int] | None = None  # oxirgi bosilgan joy
        self._press: tuple[int, int, float] | None = None  # sudrash boshlanishi
        self._edit_timer: threading.Timer | None = None
        self._edit_points: list[tuple[int, int]] = []
        self._last_edit_shot = 0.0
        self._last_edit_hash: str | None = None
        self._edit_lock = threading.Lock()
        self.diag = {"mouse_presses": 0, "clicks_logged": 0, "skipped_paused": 0, "skipped_own": 0}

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
                if w and w.pid == self._pid:
                    w = None  # o'zimizning oynalar (hudud tanlash) yozilmaydi
                if w and (self._window is None or w.key() != self._window.key()):
                    self.text.flush("window")
                    prev = self._window
                    self._window = w
                    self.s.log("window", app=w.process, window=w.title)
                    # Bitta oyna ichida sarlavha o'zgarib, fayl nomi paydo bo'lsa — ehtimol fayl ochildi
                    if prev and prev.hwnd == w.hwnd and not self._com_app(w.process):
                        m = FILENAME_RE.search(w.title)
                        if m and m.group(1) not in prev.title:
                            self.s.log("file", action="opened?", file=m.group(1).strip(), app=w.process)
            time.sleep(self.cfg.window_poll_seconds)

    def _com_app(self, process: str | None) -> bool:
        """Bu dastur COM orqali aniq kuzatiladimi (Word/InDesign)?"""
        return self.apps is not None and self.apps.handles(process)

    def _ask_context(self) -> None:
        if self.apps is not None:
            self.apps.request()

    # ---------- sichqoncha ----------
    def on_click(self, x, y, button, pressed):
        if pressed:
            self.diag["mouse_presses"] += 1
        if self.paused or self.selecting:
            if pressed:
                self.diag["skipped_paused"] += 1
            self._press = None
            return
        if not pressed:
            self._on_release(int(x), int(y), button)
            return
        self._press = (int(x), int(y), time.time()) if getattr(button, "name", "") == "left" else None
        self._last_point = (int(x), int(y))
        self.text.flush("click")
        el = winapi.element_at(int(x), int(y))
        data = {"x": int(x), "y": int(y), "button": getattr(button, "name", str(button))}
        if el:
            if el.pop("pid", 0) == self._pid or (el.get("name") or "").startswith("teach-by-doing"):
                self.diag["skipped_own"] += 1
                return  # o'zimizning belgi va menyu
            if el.pop("is_password", False):
                el["name"] = "[parol maydoni]"
            data["element"] = el
        self.s.log("click", **data, **self._ctx())
        self.diag["clicks_logged"] += 1
        self._ask_context()

    def _on_release(self, x: int, y: int, button) -> None:
        press, self._press = self._press, None
        if press is None or getattr(button, "name", "") != "left":
            return
        x0, y0, t0 = press
        if abs(x - x0) < DRAG_MIN_PX and abs(y - y0) < DRAG_MIN_PX:
            return  # oddiy bosish
        self.s.log("drag", **{"from": [x0, y0], "to": [x, y]}, seconds=round(time.time() - t0, 2),
                   distance=int(((x - x0) ** 2 + (y - y0) ** 2) ** 0.5), **self._ctx())
        self._last_point = (x, y)
        self._ask_context()
        self._edit_happened([(x0, y0), (x, y)])

    # ---------- tahrirdan keyingi avto-surat ----------
    def _edit_happened(self, points=None) -> None:
        if not self.cfg.edit_screenshots or self.paused:
            return
        pts = points or ([self._last_point] if self._last_point else [])
        with self._edit_lock:
            self._edit_points.extend(pts)
            if self._edit_timer is not None:
                self._edit_timer.cancel()  # ketma-ket tahrirlar — oxirgisidan keyin bitta surat
            wait = max(self.cfg.edit_shot_delay,
                       self._last_edit_shot + self.cfg.edit_shot_min_interval - time.time())
            self._edit_timer = threading.Timer(wait, self._edit_shot)
            self._edit_timer.daemon = True
            self._edit_timer.start()

    def _edit_shot(self) -> None:
        import hashlib

        with self._edit_lock:
            points, self._edit_points = self._edit_points[-20:], []
            self._edit_timer = None
        if self.stop_event.is_set() or self.paused or self.selecting or self._window is None:
            return
        if any(w.lower() in (self._window.title or "").lower() for w in self.cfg.sensitive_title_words):
            return  # parol oynalari va h.k.
        try:
            img, origin = grab_screen()
        except Exception as e:  # noqa: BLE001
            self.s.log("error", where="screenshot", message=str(e))
            return
        box = None
        if points:
            box = crop_box(points, (self.cfg.edit_shot_width, self.cfg.edit_shot_height), img.size, origin)
        part = img.crop(box) if box else img
        digest = hashlib.md5(part.tobytes()).hexdigest()  # noqa: S324 - faqat takrorni aniqlash
        if digest == self._last_edit_hash:
            return  # hech narsa o'zgarmagan
        self._last_edit_hash = digest
        self._last_edit_shot = time.time()
        self._save_shot(img, box, self._ctx(), auto="edit")

    # ---------- klaviatura ----------
    def on_press(self, key):
        name = getattr(key, "name", None)
        if name in MODIFIERS:
            self._mods.add(MODIFIERS[name])
            return
        if self.paused or self.selecting:
            return
        real_mods = self._mods - {"Shift"}
        if not self._mods:
            # Yolg'iz hotkey (masalan `) — RegisterHotKey uni dasturga yubormaydi, matnga ham qo'shmaymiz
            solo = vk_to_name(getattr(key, "vk", None)) or getattr(key, "char", None)
            if solo and solo in self._own_combos:
                return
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
            if combo in EDIT_COMBOS:
                self._edit_happened()
            if combo in FILE_COMBOS and not self._com_app(self._window.process if self._window else None):
                self.s.log("file", action=FILE_COMBOS[combo], **self._ctx())
            self._ask_context()
            return
        if name == "backspace":
            self.text.backspace()
            self._edit_happened()
        elif name in ("enter", "tab"):
            self.text.flush(name)
            self.s.log("key", key=name.capitalize(), **self._ctx())
            self._ask_context()
            if name == "enter":
                self._edit_happened()
        elif name == "space":
            self.text.add(" ")
        elif name is not None:
            # Esc, F-tugmalar, strelkalar va h.k.
            if name in ("esc", "delete") or name.startswith("f"):
                self.text.flush(name)
                self.s.log("key", key=name.capitalize(), **self._ctx())
                if name == "delete":
                    self._ask_context()
                    self._edit_happened()
        else:
            ch = getattr(key, "char", None)
            if ch and ch.isprintable():
                self.text.add(ch)

    def on_release(self, key):
        name = getattr(key, "name", None)
        if name in MODIFIERS:
            self._mods.discard(MODIFIERS[name])

    # ---------- amallar (hotkey va menyudan) ----------
    def screenshot(self, region: bool = True):
        if self.paused or self.selecting:
            return
        self.text.flush("screenshot")
        try:
            img, origin = grab_screen()
        except Exception as e:  # noqa: BLE001
            self.s.log("error", where="screenshot", message=str(e))
            self.notify(f"Skrinshot olinmadi: {e}")
            return
        ctx = self._ctx()  # tanlash oynasi ochilishidan oldingi oyna
        if region and self.ui is not None:
            self.selecting = True
            self.ui.select_region(img, origin, lambda box: self._save_shot(img, box, ctx))
        else:
            self._save_shot(img, None, ctx)

    def _save_shot(self, img, box, ctx, auto: str | None = None):
        self.selecting = False
        if box == "cancel":
            return
        n = self.s.next_index("screen")
        path = self.s.screens_dir / f"screen_{n:03d}.png"
        try:
            save_image(img, path, box)
            extra = {"region": list(box)} if box else {}
            if auto:
                extra["auto"] = auto
            self.s.log("screenshot", file=f"screens/{path.name}", **extra, **ctx)
        except Exception as e:  # noqa: BLE001
            self.s.log("error", where="screenshot", message=str(e))
            self.notify(f"Skrinshot saqlanmadi: {e}")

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
        except Exception as e:  # noqa: BLE001
            self.s.log("error", where="voice", message=str(e))
            self.notify(f"Mikrofon ishlamadi: {e}")
        self.on_change()

    def _voice_done(self, path, seconds):
        self.s.log("voice", file=f"audio/{path.name}", seconds=seconds)
        self.on_change()

    def marker(self):
        """Muammo: 1-chaqiruv — boshlandi, 2-chaqiruv — tugadi (oradagi harakatlar = yechim jarayoni)."""
        if self.paused:
            return
        self.text.flush("problem")
        if self.problem is None:
            n = self.s.next_index("problem")
            self.problem = (n, time.time())
            self.problems.append({"n": n, "start": self.problem[1], "end": None})
            self.s.log("problem_start", n=n, **self._ctx())
            if self.cfg.problem_notifications:
                self.notify(f"⚠ Muammo #{n} boshlandi — tugatish: ` ni yana 2 marta bosing")
            self.on_change()
            self._auto_shot("problem_start")  # "oldin" holati
        else:
            self._auto_shot("problem_end")  # "keyin" holati
            self._end_problem()
            self.on_change()

    def _auto_shot(self, kind: str) -> None:
        if not self.cfg.problem_screenshots or self.selecting:
            return
        try:
            img, _origin = grab_screen()
        except Exception as e:  # noqa: BLE001
            self.s.log("error", where="screenshot", message=str(e))
            return
        self._save_shot(img, None, self._ctx(), auto=kind)

    def _end_problem(self, unfinished: bool = False) -> None:
        if self.problem is None:
            return
        n, started = self.problem
        self.problem = None
        now = time.time()
        for p in self.problems:
            if p["n"] == n:
                p["end"], p["unfinished"] = now, unfinished
        extra = {"unfinished": True} if unfinished else {}
        self.s.log("problem_end", n=n, seconds=round(now - started, 1), **extra, **self._ctx())
        if self.cfg.problem_notifications and not unfinished:
            from .report import _fmt_dur

            self.notify(f"✔ Muammo #{n} tugadi ({_fmt_dur(now - started)})")

    def toggle_pause(self):
        self.text.flush("pause")
        if self.voice.recording and not self.paused:
            res = self.voice.stop()
            if res:
                self._voice_done(*res)
        self.paused = not self.paused
        self.s.log("pause" if self.paused else "resume")
        self.on_change()

    def quit(self):
        self.stop_event.set()

    # ---------- ishga tushirish / to'xtatish ----------
    def start(self) -> list[tuple[str, str]]:
        """Tinglovchilarni ishga tushiradi. Band qilinmagan hotkeylar ro'yxatini qaytaradi."""
        from pynput import keyboard, mouse

        from .hotkeys import HotkeyManager

        actions = {
            "screenshot": lambda: self.screenshot(region=True),
            "voice": self.toggle_voice,
            "marker": self.marker,
            "pause": self.toggle_pause,
            "quit": self.quit,
        }
        bindings = {spec: actions[name] for name, spec in self.cfg.hotkeys.specs() if name in actions}
        double = {spec for name, spec in self.cfg.hotkeys.specs()
                  if name == "marker" and self.cfg.problem_double_press}
        self._hotkeys = HotkeyManager(bindings, double=double, double_seconds=self.cfg.double_press_seconds)
        failed = self._hotkeys.start()
        for spec, why in failed:
            self.s.log("error", where="hotkey", hotkey=spec, message=why)

        if self.cfg.app_integration:
            from .apps import AppMonitor

            self.apps = AppMonitor(
                self.s.log,
                foreground=lambda: self._window.process if self._window else None,
                paused=lambda: self.paused,
            )
            self.apps.start()

        self._listeners = [
            keyboard.Listener(on_press=self.on_press, on_release=self.on_release),
            mouse.Listener(on_click=self.on_click),
        ]
        self.s.log("session_start")
        for x in self._listeners:
            x.start()
        threading.Thread(target=self._poll_windows, daemon=True).start()
        return failed

    def stop(self) -> None:
        self.stop_event.set()
        with self._edit_lock:
            if self._edit_timer is not None:
                self._edit_timer.cancel()
        if self._hotkeys:
            self._hotkeys.stop()
        for x in self._listeners:
            x.stop()
        if self.apps is not None:
            self.apps.stop()
        self.text.flush("quit")
        if self.voice.recording:
            res = self.voice.stop()
            if res:
                self._voice_done(*res)
        self._end_problem(unfinished=True)
        self.s.log("session_end", diag=self.diag)  # tekshirish uchun: bosishlar yo'qolmadimi
        self.s.close()

    def run(self) -> None:
        """Konsol rejimi (belgisiz): Ctrl+C yoki quit() gacha bloklaydi."""
        self.start()
        try:
            while not self.stop_event.wait(0.2):
                pass
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()
