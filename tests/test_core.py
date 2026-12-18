import json
import types

from teach_by_doing.config import Config
from teach_by_doing.events import Session, read_events
from teach_by_doing.keys import combo_string, hotkey_to_combo, hotkey_to_pynput, parse_hotkey
from teach_by_doing.privacy import should_record_text
from teach_by_doing.recorder import Recorder
from teach_by_doing.report import build_report
from teach_by_doing.textbuffer import TextBuffer


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_textbuffer_batches_and_flushes_on_idle():
    out, clock = [], Clock()
    tb = TextBuffer(lambda t, r: out.append((t, r)), lambda: True, 2.0, clock)
    for ch in "salomm":
        tb.add(ch)
    tb.backspace()
    clock.t = 1.0
    tb.tick()
    assert out == []
    clock.t = 3.0
    tb.tick()
    assert out == [("salom", False)]


def test_textbuffer_password_never_stores_text():
    out = []
    tb = TextBuffer(lambda t, r: out.append((t, r)), lambda: False)
    for ch in "secret123":
        tb.add(ch)
    tb.flush()
    assert out == [("", True)]


def test_privacy_rules():
    w = ["password"]
    assert should_record_text(focused_is_password=False, window_title="Word", sensitive_words=w)
    assert not should_record_text(focused_is_password=True, window_title="Word", sensitive_words=w)
    assert not should_record_text(focused_is_password=None, window_title="Word", sensitive_words=w)
    assert not should_record_text(focused_is_password=False, window_title="Enter Password", sensitive_words=w)


def test_hotkey_parsing():
    assert parse_hotkey("alt+`") == ({"Alt"}, 0xC0)
    assert parse_hotkey("Ctrl + Shift + F9") == ({"Ctrl", "Shift"}, 0x78)
    assert parse_hotkey("win+j") == ({"Win"}, ord("J"))
    assert hotkey_to_combo("ctrl+`") == "Ctrl+`"
    assert hotkey_to_pynput("win+`") == "<cmd>+`"
    assert combo_string({"Shift", "Ctrl"}, "S") == "Ctrl+Shift+S"
    assert parse_hotkey("printscreen") == (set(), 0x2C)
    assert parse_hotkey("PrtSc") == (set(), 0x2C)
    assert hotkey_to_combo("printscreen") == "PrintScreen"
    assert hotkey_to_pynput("printscreen") == "<print_screen>"
    assert parse_hotkey("`") == (set(), 0xC0)  # foydalanuvchi tanlovi: yolg'iz `
    for bad in ("a", "f5", "alt+", "hyper+x", "alt+nosuchkey"):
        try:
            parse_hotkey(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_default_hotkeys_are_rare_two_key_combos():
    from teach_by_doing.config import Hotkeys

    from teach_by_doing.keys import hotkey_label

    hk = Hotkeys()
    assert set(hk.bindings()) == {"screenshot", "voice", "marker"}
    specs = hk.specs()
    assert specs == [("screenshot", "ctrl+`"), ("voice", "alt+`"), ("marker", "`")]
    combos = [parse_hotkey(s) for _, s in specs]
    assert all(vk == 0xC0 for _, vk in combos)  # hammasi Esc ostidagi bitta tugmada
    assert all("Win" not in mods for mods, _ in combos)  # Win+` ni Windows band qilgan
    assert len({frozenset(m) for m, _ in combos}) == 3  # hammasi har xil
    assert hotkey_label(hk.screenshot) == "Ctrl+`" and hotkey_label(hk.marker) == "`"


class K:
    def __init__(self, name=None, char=None, vk=None):
        self.name, self.char, self.vk = name, char, vk


def test_recorder_keys_and_report(tmp_path, monkeypatch):
    monkeypatch.setattr("teach_by_doing.winapi.focused_is_password", lambda: False)
    s = Session(tmp_path, "s1")
    r = Recorder(Config(), s)
    for ch in "hi":
        r.on_press(K(char=ch))
    r.on_press(K(name="enter"))
    # Ctrl+S -> hotkey + file save
    r.on_press(K(name="ctrl_l"))
    r.on_press(K(char="\x13", vk=83))
    r.on_release(K(name="ctrl_l"))
    # o'z hotkeyimiz (Alt+`) yozilmasligi kerak
    r.on_press(K(name="alt_l"))
    r.on_press(K(char="`", vk=0xC0))
    r.on_release(K(name="alt_l"))
    # yolg'iz ` (muammo tugmasi) ham matnga tushmasligi kerak
    r.on_press(K(char="`", vk=0xC0))
    r.marker()
    assert r.problem is not None
    r.on_press(K(name="enter"))
    r.marker()
    assert r.problem is None
    r.marker()  # ikkinchi muammo ochiq qoladi -> stop() da yakunlanmagan
    r.stop()

    ev = read_events(s.events_path)
    types = [e["type"] for e in ev]
    assert types == ["type", "key", "hotkey", "file", "problem_start", "key", "problem_end",
                     "problem_start", "problem_end", "session_end"]
    assert ev[6]["n"] == 1 and "seconds" in ev[6]
    assert ev[8]["n"] == 2 and ev[8]["unfinished"] is True
    assert ev[0]["text"] == "hi"
    assert ev[2]["combo"] == "Ctrl+S"
    assert ev[3]["action"] == "save"

    rep = build_report(s.dir)
    assert "`hi`" in rep and "MUAMMO #1 BOSHLANDI" in rep and "MUAMMO #1 TUGADI" in rep
    assert "MUAMMO #2 YAKUNLANMADI" in rep and "→ yakunlanmadi" in rep and "Ctrl+S" in rep
    assert "🔸 Enter" in rep or "🔸" in rep.split("MUAMMO #1 BOSHLANDI")[1].split("MUAMMO #1 TUGADI")[0]


def test_report_redacted_and_transcript(tmp_path):
    s = Session(tmp_path, "s2")
    s.log("window", app="WINWORD.EXE", window="Doc1 - Word")
    s.log("type", redacted=True)
    s.log("voice", file="audio/voice_001.wav", seconds=3.2)
    s.close()
    (s.dir / "transcripts.json").write_text(json.dumps({"audio/voice_001.wav": "bu yerda shrift"}), encoding="utf-8")
    rep = build_report(s.dir)
    assert "matn saqlanmagan" in rep
    assert "bu yerda shrift" in rep
    assert "WINWORD.EXE" in rep


def test_transcribe_session_writes_json_and_skips_done(tmp_path):
    from teach_by_doing.transcribe import transcribe_session

    s = Session(tmp_path, "s3")
    for n in (1, 2):
        (s.audio_dir / f"voice_00{n}.wav").write_bytes(b"x")
    s.log("voice", file="audio/voice_001.wav", seconds=1.0)
    s.close()
    calls = []

    def fake(p):
        calls.append(p.name)
        return f"matn {p.stem}"

    res = transcribe_session(s.dir, fake, log=lambda m: None)
    assert res["audio/voice_002.wav"] == "matn voice_002"
    transcribe_session(s.dir, fake, log=lambda m: None)
    assert calls == ["voice_001.wav", "voice_002.wav"]  # ikkinchi marta qayta qilinmadi
    assert "matn voice_001" in build_report(s.dir)


def test_normalize_box():
    from teach_by_doing.overlay import normalize_box

    assert normalize_box(100, 80, 10, 20, 1920, 1080) == (10, 20, 100, 80)
    assert normalize_box(5, 5, 7, 8, 1920, 1080) is None  # shunchaki bosish
    assert normalize_box(-50, -50, 3000, 2000, 1920, 1080) == (0, 0, 1920, 1080)


def test_tray_icon_colors():
    from teach_by_doing.tray import COLORS, make_icon

    for state, color in COLORS.items():
        img = make_icon(state)
        assert img.size == (64, 64)
        assert img.getpixel((32, 32))[:3] == color


def test_region_screenshot_saved_and_cancel(tmp_path, monkeypatch):
    from PIL import Image

    img = Image.new("RGB", (200, 100), (10, 20, 30))
    monkeypatch.setattr("teach_by_doing.recorder.grab_screen", lambda: (img, (0, 0)))

    class FakeUi:
        def __init__(self):
            self.answers = [(10, 10, 60, 40), "cancel", None]

        def select_region(self, image, origin, on_done):
            on_done(self.answers.pop(0))

    s = Session(tmp_path, "s4")
    r = Recorder(Config(), s)
    r.ui = FakeUi()
    r.screenshot()          # hudud
    r.screenshot()          # bekor qilindi
    r.screenshot()          # bosish -> butun ekran
    r.ui = None
    r.screenshot(region=False)
    s.close()
    shots = [e for e in read_events(s.events_path) if e["type"] == "screenshot"]
    assert [e["file"] for e in shots] == ["screens/screen_001.png", "screens/screen_002.png", "screens/screen_003.png"]
    assert shots[0]["region"] == [10, 10, 60, 40]
    assert Image.open(s.screens_dir / "screen_001.png").size == (50, 30)
    assert Image.open(s.screens_dir / "screen_002.png").size == (200, 100)
    assert not r.selecting


def test_region_selector_failure_falls_back_to_full_screen(monkeypatch):
    import threading

    from teach_by_doing import overlay

    def boom(*a, **k):
        raise RuntimeError("no display")

    monkeypatch.setattr(overlay, "_RegionSelector", boom)
    ui = overlay.UiThread.__new__(overlay.UiThread)
    ui.call = lambda fn: fn()  # Tk oqimisiz
    got, done = [], threading.Event()
    ui.select_region(object(), (0, 0), lambda b: (got.append(b), done.set()))
    assert done.wait(2) and got == [None]


def test_config_paths_relative_to_app_dir(tmp_path, monkeypatch):
    import sys

    exe_dir = tmp_path / "teach-by-doing"
    exe_dir.mkdir()
    (exe_dir / "config.toml").write_text('sessions_dir = "yozuvlar"\n[hotkeys]\nvoice = "ctrl+shift+f9"\n', encoding="utf-8")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "teach-by-doing.exe"))
    monkeypatch.chdir(tmp_path)  # boshqa joydan ishga tushirilgandek
    cfg = Config.load()
    assert cfg.sessions_dir == exe_dir / "yozuvlar"
    assert cfg.hotkeys.voice == "ctrl+shift+f9"


def test_failed_printscreen_hint():
    from teach_by_doing.cli import _failed_text

    t = _failed_text([("printscreen", "band")])
    assert "Print Screen" in t and "Ctrl+`" in t
    assert "ctrl+alt+`" in _failed_text([("`", "band")])
    assert "Print Screen" not in _failed_text([("ctrl+`", "band")])


def test_printscreen_not_logged_as_text(tmp_path, monkeypatch):
    monkeypatch.setattr("teach_by_doing.winapi.focused_is_password", lambda: False)
    s = Session(tmp_path, "ps")
    r = Recorder(Config(), s)
    r.on_press(K(name="print_screen", vk=0x2C))
    s.close()
    assert read_events(s.events_path) == []


def test_report_collapses_zoom_double_clicks_and_own_clicks(tmp_path):
    s = Session(tmp_path, "z")
    s.log("window", app="InDesign.exe", window="kitob.indd @ 75% [Просмотр наложения]")
    s.log("window", app="InDesign.exe", window="kitob.indd @ 200% [Просмотр наложения]")
    s.log("window", app="InDesign.exe", window="kitob.indd @ 125% [Просмотр наложения]")
    el = {"name": "Pdflar", "control": "ListItemControl"}
    s.log("click", button="left", element=el)
    s.log("click", button="left", element=el)
    s.log("click", button="right", element={"name": "teach-by-doing — yozilmoqda", "control": "ButtonControl"})
    s.log("window", app="explorer.exe", window="")
    s.close()
    rep = build_report(s.dir)
    assert rep.count("### [") == 2  # masshtab yangi bo'lim ochmaydi
    assert "🔍 Masshtab: 125%" in rep and "200%" not in rep
    assert "2× bosildi: **Pdflar**" in rep and rep.count("Pdflar") == 1
    assert "teach-by-doing — yozilmoqda" not in rep
    assert "(vazifalar paneli / ish stoli)" in rep


def test_own_tray_clicks_not_logged(tmp_path, monkeypatch):
    import os

    s = Session(tmp_path, "own")
    r = Recorder(Config(), s)
    monkeypatch.setattr("teach_by_doing.winapi.element_at",
                        lambda x, y: {"name": "Tugatish va hisobot", "control": "MenuItemControl", "pid": os.getpid()})
    r.on_click(1, 1, types.SimpleNamespace(name="left"), True)
    monkeypatch.setattr("teach_by_doing.winapi.element_at",
                        lambda x, y: {"name": "OK", "control": "ButtonControl", "pid": 1})
    r.on_click(1, 1, types.SimpleNamespace(name="left"), True)
    s.close()
    ev = read_events(s.events_path)
    assert len(ev) == 1 and ev[0]["element"] == {"name": "OK", "control": "ButtonControl"}


def test_quiet_voice_is_normalized(tmp_path):
    import numpy as np
    import pytest

    sf = pytest.importorskip("soundfile")
    from teach_by_doing.capture import normalize_audio

    p = tmp_path / "v.wav"
    t = np.linspace(0, 1, 16000, dtype="float32")
    sf.write(str(p), 0.03 * np.sin(2 * np.pi * 220 * t) + 0.01, 16000)
    gain = normalize_audio(p)
    data, _ = sf.read(str(p), dtype="float32")
    assert gain > 20 and 0.85 < np.abs(data).max() <= 0.91 and abs(data.mean()) < 0.01
    assert normalize_audio(p) == 1.0  # baland yozuvga tegilmaydi


def test_report_skips_untitled_popup_of_same_app(tmp_path):
    s = Session(tmp_path, "pop")
    s.log("window", app="InDesign.exe", window="kitob.indd @ 125%")
    s.log("window", app="InDesign.exe", window="")
    s.log("window", app="InDesign.exe", window="kitob.indd @ 125%")
    s.close()
    rep = build_report(s.dir)
    assert rep.count("### [") == 1 and "Masshtab" not in rep
