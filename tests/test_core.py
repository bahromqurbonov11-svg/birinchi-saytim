import json

from teach_by_doing.config import Config
from teach_by_doing.events import Session, read_events
from teach_by_doing.keys import combo_string, pynput_hotkey_to_combo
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


def test_hotkey_names():
    assert pynput_hotkey_to_combo("<ctrl>+<alt>+s") == "Ctrl+Alt+S"
    assert combo_string({"Shift", "Ctrl"}, "S") == "Ctrl+Shift+S"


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
    # o'z hotkeyimiz (Ctrl+Alt+M) yozilmasligi kerak
    r.on_press(K(name="alt_l"))
    r.on_press(K(char=None, vk=77))
    r.on_release(K(name="alt_l"))
    r.on_release(K(name="ctrl_l"))
    r.marker()
    s.close()

    ev = read_events(s.events_path)
    types = [e["type"] for e in ev]
    assert types == ["type", "key", "hotkey", "file", "marker"]
    assert ev[0]["text"] == "hi"
    assert ev[2]["combo"] == "Ctrl+S"
    assert ev[3]["action"] == "save"

    rep = build_report(s.dir)
    assert "`hi`" in rep and "MUAMMO BELGISI #1" in rep and "Ctrl+S" in rep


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
