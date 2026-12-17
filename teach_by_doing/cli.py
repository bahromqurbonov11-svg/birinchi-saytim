"""Buyruqlar qatori: `python -m teach_by_doing [record|report <papka>|transcribe <papka>]`."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Config
from .report import write_report


def cmd_transcribe(cfg: Config, session_dir: Path) -> int:
    from .transcribe import transcribe_session, whisper_transcriber

    try:
        tr = whisper_transcriber(cfg.whisper_model, cfg.whisper_language or None)
    except ImportError:
        print("faster-whisper o'rnatilmagan: pip install faster-whisper", file=sys.stderr)
        return 1
    print(f"Matnga aylantirilmoqda (model: {cfg.whisper_model})...")
    transcribe_session(session_dir, tr)
    return 0


def cmd_record(cfg: Config) -> int:
    if sys.platform != "win32":
        print("Diqqat: yozib olish faqat Windowsda to'liq ishlaydi.", file=sys.stderr)
    from .events import Session
    from .recorder import Recorder

    session = Session(cfg.sessions_dir)
    hk = cfg.hotkeys
    print(f"teach-by-doing: yozib olinmoqda -> {session.dir}")
    print(f"  Skrinshot {hk.screenshot} | Ovoz {hk.voice} | Muammo {hk.marker} | "
          f"Pauza {hk.pause} | Chiqish {hk.quit}")
    Recorder(cfg, session).run()
    if cfg.transcribe and any(session.audio_dir.glob("*.wav")):
        cmd_transcribe(cfg, session.dir)
    report = write_report(session.dir)
    print(f"Tayyor. Hisobot: {report}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="teach-by-doing")
    p.add_argument("--config", type=Path, default=None, help="config.toml yo'li")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("record", help="yozib olishni boshlash (standart)")
    r = sub.add_parser("report", help="mavjud sessiya uchun report.md ni qayta yaratish")
    r.add_argument("session_dir", type=Path)
    t = sub.add_parser("transcribe", help="ovozli izohlarni matnga aylantirish va hisobotni yangilash")
    t.add_argument("session_dir", type=Path)
    args = p.parse_args(argv)

    cfg = Config.load(args.config)
    if args.cmd == "report":
        print(write_report(args.session_dir))
        return 0
    if args.cmd == "transcribe":
        code = cmd_transcribe(cfg, args.session_dir)
        if code == 0:
            print(write_report(args.session_dir))
        return code
    return cmd_record(cfg)
