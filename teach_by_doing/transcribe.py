"""5-bosqich: ovozli izohlarni oflayn matnga aylantirish (faster-whisper).

Ixtiyoriy: `pip install faster-whisper`. Model birinchi marta yuklab olinadi
(yoki config.toml da `whisper_model` ga lokal papka yo'lini bering). Audio hech qayerga yuborilmaydi.
Natija: sessiya papkasida transcripts.json  {"audio/voice_001.wav": "matn", ...}
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

Transcriber = Callable[[Path], str]


def whisper_transcriber(model_name: str = "base", language: str | None = None) -> Transcriber:
    from faster_whisper import WhisperModel

    model = WhisperModel(model_name, device="cpu", compute_type="int8")

    def run(path: Path) -> str:
        segments, _info = model.transcribe(str(path), language=language, vad_filter=True)
        return " ".join(s.text.strip() for s in segments).strip()

    return run


def transcribe_session(session_dir: Path, transcriber: Transcriber, log: Callable[[str], None] = print) -> dict[str, str]:
    session_dir = Path(session_dir)
    out_path = session_dir / "transcripts.json"
    result: dict[str, str] = {}
    if out_path.exists():
        try:
            result = json.loads(out_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            result = {}
    for wav in sorted((session_dir / "audio").glob("*.wav")):
        key = f"audio/{wav.name}"
        if key in result:
            continue  # allaqachon qilingan
        try:
            result[key] = transcriber(wav)
            log(f"[+] {key}: {result[key][:60]}")
        except Exception as e:  # noqa: BLE001
            log(f"[x] {key}: {e}")
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
