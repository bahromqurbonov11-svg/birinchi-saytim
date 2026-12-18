"""Dastur holati: tayyor → yozilmoqda → tugadi (→ AI uchun ZIP). Oyna va belgi shu orqali ishlaydi."""
from __future__ import annotations

import threading
import traceback
from pathlib import Path
from typing import Callable

from .config import Config

IDLE, RECORDING, FINISHED = "idle", "recording", "finished"


class Controller:
    def __init__(self, cfg: Config, ui=None, recorder_factory: Callable | None = None):
        self.cfg = cfg
        self.ui = ui  # overlay.UiThread
        self.state = IDLE
        self.busy = False  # boshlanmoqda / hisobot yozilmoqda / ZIP yig'ilmoqda
        self.rec = None
        self.session = None
        self.last_dir: Path | None = None
        self.last_zip: Path | None = None
        self.last_problems: list[dict] = []  # tugagan sessiya reyestri
        self.notify: Callable[[str], None] = lambda msg: None
        self.on_quit: Callable[[], None] = lambda: None
        self._listeners: list[Callable[[], None]] = []
        self._lock = threading.Lock()
        self._factory = recorder_factory

    # ---------- kuzatuvchilar (oyna, belgi) ----------
    def subscribe(self, fn: Callable[[], None]) -> None:
        self._listeners.append(fn)

    def changed(self) -> None:
        for fn in list(self._listeners):
            try:
                fn()
            except Exception:  # noqa: BLE001
                pass

    def _set_busy(self, value: bool) -> None:
        self.busy = value
        self.changed()

    # ---------- amallar ----------
    def start(self) -> list:
        from .cli import _failed_text
        from .events import Session

        with self._lock:
            if self.state == RECORDING or self.busy:
                return []
            self._set_busy(True)
            try:
                session = Session(self.cfg.sessions_dir)
                if self._factory is not None:
                    rec = self._factory(self.cfg, session)
                else:
                    from .recorder import Recorder

                    rec = Recorder(self.cfg, session)
                rec.ui = self.ui
                rec.notify = lambda m: self.notify(m)
                rec.on_change = self.changed
                failed = rec.start()
                self.rec, self.session = rec, session
                self.state, self.last_zip = RECORDING, None
            finally:
                self._set_busy(False)
        if failed:
            self.notify(_failed_text(failed))
        return failed

    def finish(self) -> Path | None:
        from .cli import _finish

        with self._lock:
            if self.state != RECORDING or self.busy:
                return None
            self._set_busy(True)
            try:
                self.rec.stop()
                try:
                    _finish(self.cfg, self.session)
                except Exception:  # noqa: BLE001
                    (self.session.dir / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
                self.last_dir = self.session.dir
                self.last_problems = [dict(p) for p in getattr(self.rec, "problems", [])]
                self.rec = self.session = None
                self.state = FINISHED
            finally:
                self._set_busy(False)
        return self.last_dir

    def prepare_ai(self) -> Path | None:
        from .package import ai_dir, make_ai_package

        with self._lock:
            if self.state != FINISHED or self.last_dir is None or self.busy:
                return None
            self._set_busy(True)
            try:
                self.last_zip = make_ai_package(self.last_dir, ai_dir(self.cfg.sessions_dir))
            except Exception as e:  # noqa: BLE001
                (self.last_dir / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
                self.notify(f"ZIP yaratilmadi: {e}")
            finally:
                self._set_busy(False)
        return self.last_zip

    def open_result(self) -> None:
        from .package import reveal

        Path(self.cfg.sessions_dir).mkdir(parents=True, exist_ok=True)
        if self.last_zip is not None and Path(self.last_zip).exists():
            reveal(self.last_zip)  # papka ochiladi, ZIP belgilangan bo'ladi
        else:
            reveal(self.cfg.sessions_dir)

    def quit(self) -> None:
        """Chiqish: yozilayotgan bo'lsa — avval tugatib hisobot yoziladi."""
        if self.state == RECORDING:
            self.finish()
        self.on_quit()

    # ---------- yozish vaqtidagi amallar ----------
    def problem(self) -> None:
        if self.rec is not None:
            self.rec.marker()

    def screenshot(self, region: bool = True) -> None:
        if self.rec is not None:
            self.rec.screenshot(region=region)

    def toggle_pause(self) -> None:
        if self.rec is not None:
            self.rec.toggle_pause()

    # ---------- holat matnlari ----------
    def counts(self) -> dict:
        if self.session is None:
            return {}
        c = self.session._counters  # noqa: SLF001 - faqat o'qish
        return {"problems": c.get("problem", 0), "screens": c.get("screen", 0)}

    def problems(self) -> list[dict]:
        """Joriy (yoki oxirgi tugagan) sessiyadagi muammolar reyestri."""
        if self.rec is not None:
            return list(getattr(self.rec, "problems", []))
        return self.last_problems if self.state == FINISHED else []

    def elapsed(self) -> float:
        import time

        return time.time() - self.session.started if self.session is not None else 0.0
