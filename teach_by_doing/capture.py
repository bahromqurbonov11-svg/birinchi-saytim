"""Skrinshot (mss) va ovozli izoh (sounddevice + soundfile)."""
from __future__ import annotations

import threading
import time
from pathlib import Path


def grab_screen():
    """Butun virtual ekranni (barcha monitorlar) olish. -> (PIL.Image, (chap, yuqori))"""
    import mss
    from PIL import Image

    with mss.mss() as sct:
        mon = sct.monitors[0]
        shot = sct.grab(mon)
        img = Image.frombytes("RGB", shot.size, shot.rgb)
    return img, (mon["left"], mon["top"])


def save_image(img, path: Path, box: tuple[int, int, int, int] | None = None) -> Path:
    (img.crop(box) if box else img).save(path, "PNG", optimize=True)
    return path


def take_screenshot(path: Path) -> Path:
    img, _ = grab_screen()
    return save_image(img, path)


def normalize_audio(path: Path, target_peak: float = 0.9, max_gain: float = 30.0) -> float:
    """Past ovozli yozuvni balandlatish (mikrofon sezgirligi past bo'lsa). -> qo'llangan kuchaytirish."""
    import numpy as np
    import soundfile as sf

    data, sr = sf.read(str(path), dtype="float32")
    if data.size == 0:
        return 1.0
    data = data - float(data.mean())  # doimiy siljishni olib tashlash
    peak = float(np.abs(data).max())
    if peak <= 1e-6:
        return 1.0
    gain = min(target_peak / peak, max_gain)
    if gain <= 1.05:
        return 1.0
    sf.write(str(path), np.clip(data * gain, -1.0, 1.0), sr)
    return round(gain, 1)


class VoiceRecorder:
    """Birinchi bosish — boshlash, ikkinchisi — to'xtatish."""

    def __init__(self, samplerate: int = 16000, max_seconds: int = 120):
        self.samplerate = samplerate
        self.max_seconds = max_seconds
        self._stream = None
        self._file = None
        self._path: Path | None = None
        self._started = 0.0
        self._lock = threading.Lock()
        self._timer: threading.Timer | None = None
        self.on_auto_stop = None  # callback(path, seconds)

    @property
    def recording(self) -> bool:
        return self._stream is not None

    def start(self, path: Path) -> None:
        import sounddevice as sd
        import soundfile as sf

        with self._lock:
            if self._stream is not None:
                return
            self._path = path
            self._file = sf.SoundFile(str(path), mode="w", samplerate=self.samplerate, channels=1)

            def cb(indata, frames, t, status):  # noqa: ARG001
                if self._file is not None:
                    self._file.write(indata.copy())

            self._stream = sd.InputStream(samplerate=self.samplerate, channels=1, callback=cb)
            self._stream.start()
            self._started = time.time()
            self._timer = threading.Timer(self.max_seconds, self._auto_stop)
            self._timer.daemon = True
            self._timer.start()

    def _auto_stop(self) -> None:
        result = self.stop()
        if result and self.on_auto_stop:
            self.on_auto_stop(*result)

    def stop(self) -> tuple[Path, float] | None:
        with self._lock:
            if self._stream is None:
                return None
            if self._timer:
                self._timer.cancel()
            self._stream.stop()
            self._stream.close()
            self._file.close()
            path, secs = self._path, round(time.time() - self._started, 1)
            self._stream = self._file = self._path = None
        try:
            normalize_audio(path)
        except Exception:  # noqa: BLE001 - asl yozuv saqlanib qoladi
            pass
        return path, secs
