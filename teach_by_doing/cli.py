"""Buyruqlar qatori.

    pythonw -m teach_by_doing              # oyna + belgi (standart)
    python  -m teach_by_doing --console    # konsolda, belgisiz (sozlash uchun)
    python  -m teach_by_doing report <papka>
    python  -m teach_by_doing transcribe <papka>
"""
from __future__ import annotations

import argparse
import sys
import traceback
from pathlib import Path

from .config import Config
from .keys import hotkey_label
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


def _finish(cfg: Config, session) -> Path:
    if cfg.transcribe and any(session.audio_dir.glob("*.wav")):
        try:
            cmd_transcribe(cfg, session.dir)
        except Exception:  # noqa: BLE001
            (session.dir / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
    return write_report(session.dir)


def _failed_text(failed) -> str:
    names = ", ".join(hotkey_label(spec) for spec, _ in failed)
    text = f"Bu tugmalar band: {names}. Menyudan ishlatish mumkin; config.toml da boshqasini tanlang."
    if any(hotkey_label(spec) == "`" for spec, _ in failed):
        text += " ` ni boshqa dastur (masalan Punto Switcher) egallagan bo'lishi mumkin — config.toml da marker = \"ctrl+alt+`\" qiling."
    if any(hotkey_label(spec) == "PrintScreen" for spec, _ in failed):
        text += (" PrintScreen uchun: Sozlamalar → Maxsus imkoniyatlar → Klaviatura → "
                 "\"Ekran tasvirini ochish uchun Print Screen tugmasidan foydalaning\" ni o'chiring"
                 " (yoki Lightshot/Greenshot kabi dasturni yoping). Hozircha Ctrl+` ishlaydi.")
    return text


def cmd_record_tray(cfg: Config) -> int:
    """Oynali rejim: oyna (Boshlash/Tugatish/AI uchun) + soat yonidagi belgi."""
    from . import winapi
    from .controller import Controller
    from .overlay import UiThread
    from .tray import Tray
    from .window import TITLE, MainWindow

    if not winapi.single_instance():
        winapi.activate_window(TITLE)  # allaqachon ishlayapti — o'sha oynani ko'rsatamiz
        return 0
    winapi.set_dpi_aware()
    try:
        ui = UiThread()
        ctl = Controller(cfg, ui)
        holder: dict = {}

        def show_window():
            win = holder.get("win")
            if win is not None:
                ui.call(win.show)

        tray = Tray(ctl, show_window=show_window)
        ctl.notify = tray.notify
        ctl.on_quit = tray.stop
        ctl.subscribe(tray.refresh)

        def make_window():
            win = MainWindow(ui.root, ctl, ui)
            holder["win"] = win
            ctl.subscribe(lambda: ui.call(win.refresh))

        tray.run(lambda: ui.call(make_window))
        if ctl.state == "recording":  # masalan, Windows o'chayotganda
            ctl.finish()
        ui.stop()
    except Exception:  # noqa: BLE001
        # pythonw da konsol yo'q — xatoni faylga yozamiz
        cfg.sessions_dir.mkdir(parents=True, exist_ok=True)
        (cfg.sessions_dir / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
        return 1
    return 0


def cmd_record_console(cfg: Config) -> int:
    from . import winapi
    from .events import Session
    from .recorder import Recorder

    winapi.set_dpi_aware()
    session = Session(cfg.sessions_dir)
    rec = Recorder(cfg, session)
    try:
        from .overlay import UiThread

        rec.ui = UiThread()
    except Exception as e:  # noqa: BLE001
        print(f"Hudud tanlash ishlamaydi ({e}) — butun ekran olinadi.")
    hk = cfg.hotkeys
    print(f"teach-by-doing: yozib olinmoqda -> {session.dir}")
    for name, spec in hk.bindings().items():
        print(f"  {hotkey_label(spec):10} {name}")
    print("  Ctrl+C    tugatish")
    orig_start = rec.start

    def start_and_report():
        failed = orig_start()
        if failed:
            print(_failed_text(failed))
        return failed

    rec.start = start_and_report
    rec.run()
    print(f"Tayyor. Hisobot: {_finish(cfg, session)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="teach-by-doing")
    p.add_argument("--config", type=Path, default=None, help="config.toml yo'li")
    p.add_argument("--console", action="store_true", help="belgisiz, konsolda ishlash")
    p.add_argument("--selftest", type=Path, metavar="JSON", help="o'zini tekshirish, natijani faylga yozish")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("record", help="yozib olishni boshlash (standart)")
    r = sub.add_parser("report", help="mavjud sessiya uchun report.md ni qayta yaratish")
    r.add_argument("session_dir", type=Path)
    t = sub.add_parser("transcribe", help="ovozli izohlarni matnga aylantirish va hisobotni yangilash")
    t.add_argument("session_dir", type=Path)
    args = p.parse_args(argv)

    if args.selftest:
        from .selftest import run

        return run(args.selftest)
    cfg = Config.load(args.config)
    if args.cmd == "report":
        print(write_report(args.session_dir))
        return 0
    if args.cmd == "transcribe":
        code = cmd_transcribe(cfg, args.session_dir)
        if code == 0:
            print(write_report(args.session_dir))
        return code
    return cmd_record_console(cfg) if args.console else cmd_record_tray(cfg)
