"""6-bosqich: Word va InDesign bilan COM orqali ishlash.

Nima beradi:
- fayllar aniq: ochildi / yangi / saqlandi / boshqa nom bilan saqlandi / yopildi;
- har bosish yoki tugma birikmasidan keyin holat: uslub, shrift, o'lcham, sahifa, nima tanlangan.

MAXFIYLIK: hujjat ichidagi matn hech qachon o'qilmaydi — faqat nomlar va sozlamalar.

COM obyektlari faqat o'zlari yaratilgan oqimda ishlatiladi, shuning uchun hamma so'rovlar
bitta `AppMonitor` oqimida bajariladi; yozuvchi unga faqat "holatni tekshir" signalini yuboradi.
"""
from __future__ import annotations

import queue
import sys
import threading
import time
from typing import Any, Callable

MIXED_SIZE = 9999999  # Word: tanlovda har xil o'lcham bo'lsa


def _safe(fn: Callable[[], Any], default=None):
    try:
        v = fn()
    except Exception:  # noqa: BLE001 - COM har xil xato beradi
        return default
    return default if v in (None, "") else v


def _name(obj) -> str | None:
    """COM obyekt yoki satrdan nom: Style.NameLocal / .Name / o'zi."""
    if obj is None:
        return None
    if isinstance(obj, str):
        return obj or None
    for attr in ("NameLocal", "Name"):
        v = _safe(lambda a=attr: getattr(obj, a))
        if isinstance(v, str) and v:
            return v
    return None


def _items(coll) -> list:
    """COM kolleksiya (Count/Item, 1 dan) yoki tuple/list -> list."""
    if coll is None:
        return []
    if isinstance(coll, (list, tuple)):
        return list(coll)
    count = _safe(lambda: coll.Count, 0) or 0
    return [x for x in (_safe(lambda i=i: coll.Item(i)) for i in range(1, int(count) + 1)) if x is not None]


def _has_path(full: str) -> bool:
    return "\\" in full or "/" in full


def _short(full: str) -> str:
    return full.replace("/", "\\").rsplit("\\", 1)[-1]


# ---------------------------------------------------------------- adapterlar
class AppNotFound(RuntimeError):
    """Dasturga COM orqali ulanib bo'lmadi (band emas — umuman topilmadi)."""


class Adapter:
    name = ""
    processes: set[str] = set()
    progids: tuple[str, ...] = ()
    # Ishlab turgan nusxaga Dispatch orqali ulanish mumkinmi (ROT da ro'yxatdan o'tmaydigan dasturlar)
    allow_dispatch = False

    def __init__(self, get_app: Callable[[str], Any] | None = None,
                 dispatch: Callable[[str], Any] | None = None):
        self._get_app = get_app or _get_active_object
        if dispatch is None and get_app is None and self.allow_dispatch:
            dispatch = _dispatch
        self._dispatch = dispatch
        self._cached = None

    def app(self):
        if self._cached is not None:
            try:
                _ = self._cached.Name  # hali tirikmi?
                return self._cached
            except Exception:  # noqa: BLE001
                self._cached = None
        errors = []
        for pid in self.progids:
            try:
                return self._get_app(pid)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{pid}: {e}")
        if self._dispatch is not None:
            # Faqat dastur oldingi oynada (ya'ni ishlab turgan) bo'lganda chaqiriladi —
            # Dispatch shu nusxaga ulanadi, yangisini ochmaydi.
            for pid in self.progids:
                try:
                    self._cached = self._dispatch(pid)
                    return self._cached
                except Exception as e:  # noqa: BLE001
                    errors.append(f"Dispatch {pid}: {e}")
        raise AppNotFound(f"{self.name} topilmadi: " + "; ".join(errors)[:500])

    def documents(self) -> dict[str, dict]:
        """{to'liq_nom: {"name": qisqa, "saved": bool}}"""
        raise NotImplementedError

    def context(self) -> dict:
        raise NotImplementedError


class WordAdapter(Adapter):
    name = "Word"
    processes = {"winword.exe"}
    progids = ("Word.Application",)
    SEL_TYPES = {1: "kursor", 2: "matn", 3: "ustun", 4: "satr", 5: "jadval", 6: "jadval", 7: "rasm", 8: "shakl"}

    def documents(self) -> dict[str, dict]:
        app = self.app()
        out = {}
        for d in _items(app.Documents):
            full = _safe(lambda: d.FullName) or _safe(lambda: d.Name)
            if not full:
                continue
            out[full] = {"name": _short(full), "saved": bool(_safe(lambda: d.Saved, True))}
        return out

    def context(self) -> dict:
        app = self.app()
        sel = _safe(lambda: app.Selection)
        ctx: dict[str, Any] = {"doc": _safe(lambda: _short(app.ActiveDocument.FullName))}
        if sel is None:
            return {k: v for k, v in ctx.items() if v is not None}
        ctx["selection"] = self.SEL_TYPES.get(_safe(lambda: int(sel.Type)), None)
        ctx["style"] = _name(_safe(lambda: sel.Style))
        ctx["font"] = _safe(lambda: sel.Font.Name)
        size = _safe(lambda: float(sel.Font.Size))
        ctx["size"] = None if size is None or size >= MIXED_SIZE else round(size, 1)
        ctx["page"] = _safe(lambda: int(sel.Information(3)))  # wdActiveEndPageNumber
        return {k: v for k, v in ctx.items() if v is not None}


class InDesignAdapter(Adapter):
    name = "InDesign"
    processes = {"indesign.exe"}
    # InDesign "Running Object Table" da ko'pincha yo'q — shuning uchun Dispatch ham sinaladi
    progids = ("InDesign.Application", "InDesign.Application.2026", "InDesign.Application.2025",
               "InDesign.Application.2024")
    allow_dispatch = True

    def documents(self) -> dict[str, dict]:
        app = self.app()
        out = {}
        for d in _items(app.Documents):
            name = _safe(lambda: d.Name)
            full = _safe(lambda: d.FullName) or name  # saqlanmagan hujjatda FullName xato beradi
            if not full:
                continue
            out[str(full)] = {"name": _short(str(full)), "saved": not bool(_safe(lambda: d.Modified, False))}
        return out

    def context(self) -> dict:
        app = self.app()
        ctx: dict[str, Any] = {
            "doc": _safe(lambda: app.ActiveDocument.Name),
            "page": _safe(lambda: str(app.ActiveWindow.ActivePage.Name)),
        }
        items = _items(_safe(lambda: app.Selection))
        if not items:
            ctx["selection"] = "yo'q"
        else:
            first = items[0]
            para = _name(_safe(lambda: first.AppliedParagraphStyle))
            if para:
                ctx["selection"] = "matn"
                ctx["style"] = para
                char = _name(_safe(lambda: first.AppliedCharacterStyle))
                ctx["char_style"] = None if char in (None, "[None]") else char
                font = _name(_safe(lambda: first.AppliedFont))
                ctx["font"] = font.replace("\t", " ") if font else None
                size = _safe(lambda: float(first.PointSize))
                ctx["size"] = round(size, 1) if size is not None else None
                ctx["lines"] = self._lines(first)
            else:
                ctx["selection"] = "obyekt" if len(items) == 1 else f"{len(items)} ta obyekt"
                ctx["object_style"] = _name(_safe(lambda: first.AppliedObjectStyle))
        return {k: v for k, v in ctx.items() if v is not None}


    @staticmethod
    def _lines(text) -> str:
        """Abzas chiziqlari / hoshiyasi (Абзацные линии, обводка) — bor bo'lsa nomi."""
        parts = [label for attr, label in (("RuleAbove", "tepada chiziq"), ("RuleBelow", "pastda chiziq"),
                                           ("ParagraphBorderOn", "hoshiya"))
                 if _safe(lambda a=attr: bool(getattr(text, a)), False)]
        return ", ".join(parts) or "yo'q"


ADAPTERS = (WordAdapter, InDesignAdapter)


def _get_active_object(progid: str):  # pragma: no cover - faqat Windowsda
    import win32com.client

    return win32com.client.GetActiveObject(progid)


def _dispatch(progid: str):  # pragma: no cover - faqat Windowsda
    import win32com.client

    return win32com.client.Dispatch(progid)


# ---------------------------------------------------------------- farqlar (toza funksiya)
def diff_documents(prev: dict[str, dict], cur: dict[str, dict]) -> list[dict]:
    """Ikki holat orasidagi fayl hodisalari."""
    events = []
    removed = [k for k in prev if k not in cur]
    added = [k for k in cur if k not in prev]
    # Bitta yo'qolib, bitta saqlangan paydo bo'lsa — "boshqa nom bilan saqlash"
    if len(removed) == 1 and len(added) == 1 and cur[added[0]]["saved"] and _has_path(added[0]):
        events.append({"action": "saved_as", "file": cur[added[0]]["name"], "from": prev[removed[0]]["name"]})
        removed, added = [], []
    for k in added:
        events.append({"action": "opened" if _has_path(k) else "new", "file": cur[k]["name"]})
    for k in removed:
        events.append({"action": "closed", "file": prev[k]["name"]})
    for k in cur:
        if k in prev and not prev[k]["saved"] and cur[k]["saved"]:
            events.append({"action": "saved", "file": cur[k]["name"]})
    return events


def diff_context(prev: dict, cur: dict) -> dict:
    """Faqat o'zgargan maydonlar ("doc" dan tashqari)."""
    return {k: v for k, v in cur.items() if k != "doc" and prev.get(k) != v}


# ---------------------------------------------------------------- kuzatuvchi
class AppMonitor:
    def __init__(self, log: Callable[..., Any], foreground: Callable[[], str | None],
                 paused: Callable[[], bool] = lambda: False,
                 adapters: list[Adapter] | None = None, poll_seconds: float = 2.0, settle_seconds: float = 0.35):
        self.log = log
        self.foreground = foreground
        self.paused = paused
        self.adapters = adapters if adapters is not None else [cls() for cls in ADAPTERS]
        self.by_process = {p: a for a in self.adapters for p in a.processes}
        self.poll_seconds = poll_seconds
        self.settle_seconds = settle_seconds
        self._docs: dict[str, dict] = {}
        self._ctx: dict[str, dict] = {}
        self._q: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._reported: set[str] = set()  # ulanish xatosi bir marta yoziladi

    def handles(self, process: str | None) -> bool:
        return bool(process) and process.lower() in self.by_process

    def request(self) -> None:
        """Bosish/birikmadan keyin chaqiriladi: holat biroz kutib tekshiriladi."""
        self._q.put(1)

    # --- bir qadam (testlar shu orqali, oqimsiz) ---
    def step(self, requested: bool) -> None:
        if self.paused():
            return
        proc = (self.foreground() or "").lower()
        ad = self.by_process.get(proc)
        if ad is None:
            return
        self._check_docs(ad)
        if requested:
            self._check_context(ad)

    def _check_docs(self, ad: Adapter) -> None:
        try:
            docs = ad.documents()
        except AppNotFound as e:
            if ad.name not in self._reported:  # keyingi safar tahlil qilish uchun
                self._reported.add(ad.name)
                self.log("error", where=f"{ad.name} COM", message=str(e))
            return
        except Exception:  # noqa: BLE001 - dastur band (dialog ochiq)
            return
        prev = self._docs.get(ad.name)
        self._docs[ad.name] = docs
        if prev is None:
            if docs:
                self.log("documents", app=ad.name, files=sorted(d["name"] for d in docs.values()))
            return
        for ev in diff_documents(prev, docs):
            self.log("file", app=ad.name, source="com", **ev)

    def _check_context(self, ad: Adapter) -> None:
        try:
            ctx = ad.context()
        except Exception:  # noqa: BLE001
            return
        prev = self._ctx.get(ad.name, {})
        changes = diff_context(prev, ctx) if prev.get("doc") == ctx.get("doc") else {
            k: v for k, v in ctx.items() if k != "doc"}
        self._ctx[ad.name] = ctx
        if changes:
            self.log("context", app=ad.name, doc=ctx.get("doc"), changes=changes)

    # --- oqim ---
    def _run(self) -> None:  # pragma: no cover - Windows COM oqimi
        com = None
        if sys.platform == "win32":
            try:
                import pythoncom

                pythoncom.CoInitialize()
                com = pythoncom
            except Exception:  # noqa: BLE001
                return  # pywin32 yo'q — integratsiyasiz ishlaymiz
        try:
            while not self._stop.is_set():
                try:
                    self._q.get(timeout=self.poll_seconds)
                    requested = True
                except queue.Empty:
                    requested = False
                if self._stop.is_set():
                    break
                if requested:
                    time.sleep(self.settle_seconds)  # dastur o'zini yangilab olsin
                    while not self._q.empty():
                        self._q.get_nowait()
                try:
                    self.step(requested)
                except Exception:  # noqa: BLE001
                    pass
        finally:
            if com is not None:
                com.CoUninitialize()

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._q.put(0)
