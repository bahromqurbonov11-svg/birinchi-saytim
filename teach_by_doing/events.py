"""Sessiya papkasi va events.jsonl yozuvchisi."""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any


class Session:
    """Bitta yozib olish sessiyasi: sessions/<sana_vaqt>/"""

    def __init__(self, root: Path, name: str | None = None):
        name = name or datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.dir = Path(root) / name
        self.screens_dir = self.dir / "screens"
        self.audio_dir = self.dir / "audio"
        for d in (self.dir, self.screens_dir, self.audio_dir):
            d.mkdir(parents=True, exist_ok=True)
        self.events_path = self.dir / "events.jsonl"
        self.started = time.time()
        self._lock = threading.Lock()
        self._fh = self.events_path.open("a", encoding="utf-8")
        self._counters: dict[str, int] = {}

    def next_index(self, kind: str) -> int:
        with self._lock:
            self._counters[kind] = self._counters.get(kind, 0) + 1
            return self._counters[kind]

    def log(self, type_: str, **data: Any) -> dict:
        now = time.time()
        event = {
            "t": round(now - self.started, 3),
            "ts": datetime.fromtimestamp(now).isoformat(timespec="seconds"),
            "type": type_,
            **data,
        }
        line = json.dumps(event, ensure_ascii=False)
        with self._lock:
            if not self._fh.closed:
                self._fh.write(line + "\n")
                self._fh.flush()
        return event

    def close(self) -> None:
        with self._lock:
            if not self._fh.closed:
                self._fh.close()


def read_events(path: Path) -> list[dict]:
    events = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue  # buzilgan qatorni o'tkazib yuboramiz
    return events
