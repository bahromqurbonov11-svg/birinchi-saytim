"""Buyruqlar qatori: `python -m teach_by_doing [record|report <papka>]`."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Config
from .report import write_report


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
    args = p.parse_args(argv)

    cfg = Config.load(args.config)
    if args.cmd == "report":
        print(write_report(args.session_dir))
        return 0
    return cmd_record(cfg)
