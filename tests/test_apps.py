import types
"""6-bosqich: Word/InDesign adapterlari soxta COM obyektlar bilan."""
from teach_by_doing.apps import AppMonitor, InDesignAdapter, WordAdapter, diff_context, diff_documents
from teach_by_doing.config import Config
from teach_by_doing.events import Session, read_events
from teach_by_doing.recorder import Recorder
from teach_by_doing.report import build_report


class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Coll:
    """COM kolleksiya: Count + Item(1..n)."""

    def __init__(self, items):
        self.items = list(items)

    @property
    def Count(self):
        return len(self.items)

    def Item(self, i):
        return self.items[i - 1]


class Boom:
    def __getattr__(self, name):
        raise RuntimeError("COM error")


# ---------------- Word ----------------
def make_word(docs, style="Heading 1", font="Arial", size=14.0, page=3, sel_type=2):
    sel = Obj(Type=sel_type, Style=Obj(NameLocal=style), Font=Obj(Name=font, Size=size),
              Information=lambda what: page if what == 3 else 0)
    return Obj(Documents=Coll(docs), ActiveDocument=docs[0] if docs else None, Selection=sel)


def word_doc(full, saved=True):
    return Obj(FullName=full, Name=full.rsplit("\\", 1)[-1], Saved=saved)


def test_word_adapter_documents_and_context():
    app = make_word([word_doc(r"C:\Ish\Hisobot.docx", saved=False), word_doc("Document2")])
    ad = WordAdapter(get_app=lambda progid: app)
    assert ad.documents() == {
        r"C:\Ish\Hisobot.docx": {"name": "Hisobot.docx", "saved": False},
        "Document2": {"name": "Document2", "saved": True},
    }
    assert ad.context() == {"doc": "Hisobot.docx", "selection": "matn", "style": "Heading 1",
                            "font": "Arial", "size": 14.0, "page": 3}


def test_word_mixed_size_and_broken_selection():
    app = make_word([word_doc(r"C:\a.docx")], size=9999999.0, font="")
    ctx = WordAdapter(get_app=lambda p: app).context()
    assert "size" not in ctx and "font" not in ctx
    app.Selection = Boom()
    ctx = WordAdapter(get_app=lambda p: app).context()
    assert ctx == {"doc": "a.docx"}  # xato bo'lsa ham yiqilmaydi


def test_word_not_running():
    def missing(progid):
        raise OSError("Operation unavailable")

    try:
        WordAdapter(get_app=missing).documents()
    except RuntimeError as e:
        assert "Word" in str(e)
    else:
        raise AssertionError


# ---------------- InDesign ----------------
def test_indesign_text_and_frame_selection():
    text = Obj(AppliedParagraphStyle=Obj(Name="Sarlavha"), AppliedCharacterStyle=Obj(Name="[None]"),
               AppliedFont=Obj(Name="Minion Pro\tRegular"), PointSize=12.0,
               RuleAbove=False, RuleBelow=True, ParagraphBorderOn=False)
    doc = Obj(Name="Jurnal.indd", FullName=r"D:\Maket\Jurnal.indd", Modified=True)
    app = Obj(Documents=Coll([doc]), ActiveDocument=doc,
              ActiveWindow=Obj(ActivePage=Obj(Name="5")), Selection=(text,))
    ad = InDesignAdapter(get_app=lambda p: app)
    assert ad.documents() == {r"D:\Maket\Jurnal.indd": {"name": "Jurnal.indd", "saved": False}}
    assert ad.context() == {"doc": "Jurnal.indd", "page": "5", "selection": "matn", "style": "Sarlavha",
                            "font": "Minion Pro Regular", "size": 12.0, "lines": "pastda chiziq"}

    frame = Obj(AppliedObjectStyle=Obj(Name="Rasm ramkasi"))
    app.Selection = (frame, frame)
    assert ad.context()["selection"] == "2 ta obyekt"
    app.Selection = ()
    assert ad.context()["selection"] == "yo'q"


def test_indesign_unsaved_document_has_no_fullname():
    class Untitled:
        Name = "Untitled-1"
        Modified = True

        @property
        def FullName(self):
            raise RuntimeError("document has not been saved")

    app = Obj(Documents=Coll([Untitled()]))
    assert InDesignAdapter(get_app=lambda p: app).documents() == {"Untitled-1": {"name": "Untitled-1", "saved": False}}


# ---------------- farqlar ----------------
def test_diff_documents_all_cases():
    a = {r"C:\x.docx": {"name": "x.docx", "saved": False}, "Document1": {"name": "Document1", "saved": True}}
    b = {r"C:\x.docx": {"name": "x.docx", "saved": True}, r"C:\y.docx": {"name": "y.docx", "saved": True},
         "Document3": {"name": "Document3", "saved": True}}
    evs = diff_documents(a, b)
    assert {"action": "saved", "file": "x.docx"} in evs
    assert {"action": "opened", "file": "y.docx"} in evs
    assert {"action": "new", "file": "Document3"} in evs
    assert {"action": "closed", "file": "Document1"} in evs
    # Document1 -> C:\Hisobot.docx : boshqa nom bilan saqlash
    evs = diff_documents({"Document1": {"name": "Document1", "saved": False}},
                         {r"C:\Hisobot.docx": {"name": "Hisobot.docx", "saved": True}})
    assert evs == [{"action": "saved_as", "file": "Hisobot.docx", "from": "Document1"}]


def test_diff_context_only_changes():
    assert diff_context({"doc": "a", "style": "H1", "size": 12}, {"doc": "a", "style": "H2", "size": 12}) == {"style": "H2"}


# ---------------- kuzatuvchi + hisobot ----------------
def test_monitor_logs_files_and_context_into_report(tmp_path):
    s = Session(tmp_path, "w")
    docs = [word_doc(r"C:\Ish\Hisobot.docx", saved=True)]
    app = make_word(docs)
    fg = {"proc": "WINWORD.EXE"}
    mon = AppMonitor(s.log, foreground=lambda: fg["proc"], adapters=[WordAdapter(get_app=lambda p: app)])

    mon.step(requested=True)            # boshlang'ich holat
    docs[0].Saved = False
    app.Selection.Style = Obj(NameLocal="Heading 2")
    mon.step(requested=True)            # uslub o'zgardi
    docs[0].Saved = True
    mon.step(requested=False)           # saqlandi
    fg["proc"] = "chrome.exe"
    app.Selection.Style = Obj(NameLocal="Normal")
    mon.step(requested=True)            # boshqa dastur — hech narsa
    s.close()

    ev = read_events(s.events_path)
    assert [e["type"] for e in ev] == ["documents", "context", "context", "file"]
    assert ev[1]["changes"]["style"] == "Heading 1" and ev[2]["changes"] == {"style": "Heading 2"}
    assert ev[3]["action"] == "saved" and ev[3]["source"] == "com"

    rep = build_report(s.dir)
    assert "Uslub: **Heading 2**" in rep
    assert "`Hisobot.docx`: saqlandi" in rep
    assert "Ko'p ishlatilgan uslublar" in rep and "Word: Heading 2" in rep
    assert "- Hujjatlar: `Hisobot.docx`" in rep


def test_monitor_paused_and_com_busy(tmp_path):
    s = Session(tmp_path, "p")
    paused = {"v": True}

    class Busy(WordAdapter):
        def documents(self):
            raise RuntimeError("Call was rejected by callee")

        def context(self):
            raise RuntimeError("Call was rejected by callee")

    mon = AppMonitor(s.log, foreground=lambda: "winword.exe", paused=lambda: paused["v"], adapters=[Busy()])
    mon.step(True)
    paused["v"] = False
    mon.step(True)  # dastur band — jim o'tadi
    s.close()
    assert read_events(s.events_path) == []


def test_recorder_skips_guess_when_com_handles_app(tmp_path, monkeypatch):
    monkeypatch.setattr("teach_by_doing.winapi.focused_is_password", lambda: False)
    from teach_by_doing.winapi import WindowInfo

    s = Session(tmp_path, "r")
    r = Recorder(Config(), s)
    r.apps = AppMonitor(s.log, foreground=lambda: None, adapters=[WordAdapter(get_app=lambda p: None)])
    r._window = WindowInfo(1, "Hisobot.docx - Word", "WINWORD.EXE")

    class K:
        def __init__(self, name=None, char=None, vk=None):
            self.name, self.char, self.vk = name, char, vk

    r.on_press(K(name="ctrl_l"))
    r.on_press(K(char="\x13", vk=83))  # Ctrl+S
    r.on_release(K(name="ctrl_l"))
    s.close()
    types = [e["type"] for e in read_events(s.events_path)]
    assert types == ["hotkey"]  # taxminiy "file" yo'q — COM aniq aytadi
    assert not r.apps._q.empty()  # holat so'raldi


def test_indesign_dispatch_fallback_and_error_logged_once(tmp_path):
    from teach_by_doing.apps import AppNotFound, InDesignAdapter

    def no_rot(progid):
        raise OSError("Operation unavailable")

    app = types.SimpleNamespace(Name="Adobe InDesign", Documents=[])
    ad = InDesignAdapter(get_app=no_rot, dispatch=lambda p: app)
    assert ad.app() is app  # ROT da yo'q, lekin Dispatch ulandi

    s = Session(tmp_path, "e")
    dead = InDesignAdapter(get_app=no_rot)  # testda dispatch yo'q
    mon = AppMonitor(s.log, foreground=lambda: "InDesign.exe", adapters=[dead])
    mon.step(True)
    mon.step(True)
    s.close()
    ev = read_events(s.events_path)
    assert [e["type"] for e in ev] == ["error"]
    assert "InDesign" in ev[0]["where"] and "Operation unavailable" in ev[0]["message"]
    try:
        dead.app()
    except AppNotFound:
        pass
    else:
        raise AssertionError
