"""events.jsonl -> report.md (AI o'qib, o'rganishi uchun)."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from .events import read_events


def _fmt_t(t: float) -> str:
    t = int(t)
    return f"{t // 60:02d}:{t % 60:02d}"


FILE_ACTIONS = {
    "opened": "ochildi", "new": "yangi hujjat yaratildi", "closed": "yopildi",
    "saved": "saqlandi", "saved_as": "boshqa nom bilan saqlandi",
    "save": "saqlash (Ctrl+S)", "save_as": "boshqa nom bilan saqlash (Ctrl+Shift+S)",
    "open": "ochish oynasi (Ctrl+O)", "new_combo": "yangi (Ctrl+N)", "opened?": "ochilgan bo'lishi mumkin",
}
CONTEXT_LABELS = [
    ("selection", "Tanlangan"), ("style", "Uslub"), ("char_style", "Belgi uslubi"),
    ("object_style", "Obyekt uslubi"), ("font", "Shrift"), ("size", "O'lcham"), ("page", "Sahifa"),
    ("lines", "Chiziq"),
]


def _describe_context(changes: dict) -> str:
    parts = []
    for key, label in CONTEXT_LABELS:
        if key in changes:
            v = changes[key]
            if key == "size":
                v = f"{v:g} pt" if isinstance(v, (int, float)) else v
            parts.append(f"{label}: **{v}**")
    return " · ".join(parts)


ZOOM_RE = re.compile(r"\s*@\s*(\d+(?:[.,]\d+)?%)")
DOUBLE_CLICK_SECONDS = 0.6


def _own_click(e: dict) -> bool:
    """Eski sessiyalarda yozilib qolgan o'zimizning belgi/menyu bosishlari."""
    return e.get("type") == "click" and ((e.get("element") or {}).get("name") or "").startswith("teach-by-doing")


def _window_title(e: dict) -> str:
    title = e.get("window", "")
    if not title and (e.get("app") or "").lower() == "explorer.exe":
        return "(vazifalar paneli / ish stoli)"
    return title


def _fmt_dur(seconds) -> str:
    if seconds is None:
        return "?"
    s = int(round(float(seconds)))
    return f"{s // 60} daq {s % 60} s" if s >= 60 else f"{s} s"


def _problems(events: list[dict]) -> list[dict]:
    """problem_start/problem_end juftlari."""
    out, open_ = [], {}
    for e in events:
        if e.get("type") == "problem_start":
            open_[e.get("n")] = {"n": e.get("n"), "start": e, "end": None, "before": None, "after": None}
            out.append(open_[e.get("n")])
        elif e.get("type") == "problem_end" and e.get("n") in open_:
            open_.pop(e.get("n"))["end"] = e
        elif e.get("type") == "screenshot" and e.get("auto") and open_:
            cur = list(open_.values())[-1]
            cur["before" if e["auto"] == "problem_start" else "after"] = e.get("file")
    return out


# Shovqin: oynalar orasida yurish va Windowsning o'z elementlari — hisobotga foydasiz
NOISE_COMBOS = {"Alt+Tab", "Alt+Shift+Tab", "Win+Tab"}
NOISE_WINDOWS = {"Переключение задач", "Task Switching", "Task View", "Представление задач"}
NOISE_CLICKS = {"Шеврон уведомления", "Notification Chevron", "Показать скрытые значки", "Show Hidden Icons"}


def _noise(e: dict) -> bool:
    ty = e.get("type")
    if ty == "hotkey":
        return e.get("combo") in NOISE_COMBOS
    if ty == "window":
        return e.get("window") in NOISE_WINDOWS
    if ty == "click":
        return ((e.get("element") or {}).get("name") or "") in NOISE_CLICKS
    return False


def _describe(e: dict) -> str | None:
    ty = e.get("type")
    if ty == "window":
        return None  # sarlavha sifatida chiqariladi
    if ty == "click":
        el = e.get("element") or {}
        what = el.get("name") or "(nomsiz)"
        ctl = el.get("control", "")
        btn = "" if e.get("button") == "left" else f" [{e.get('button')}]"
        return f"Bosildi{btn}: **{what}** {('(' + ctl + ')') if ctl else ''}".rstrip()
    if ty == "type":
        if e.get("redacted"):
            return "Yozildi: `[maxfiy maydon — matn saqlanmagan]`"
        return f"Yozildi: `{e.get('text', '')}`"
    if ty == "hotkey":
        return f"Tugmalar: `{e.get('combo')}`"
    if ty == "key":
        return f"Tugma: `{e.get('key')}`"
    if ty == "file":
        f = f" `{e['file']}`" if e.get("file") else ""
        action = e.get("action", "")
        if action == "new" and e.get("source") != "com":
            action = "new_combo"
        extra = f" (avvalgi nomi `{e['from']}`)" if e.get("from") else ""
        return f"📄 Fayl{f}: {FILE_ACTIONS.get(action, action)}{extra}"
    if ty == "documents":
        return f"📂 {e.get('app')} da ochiq hujjatlar: " + ", ".join(f"`{x}`" for x in e.get("files", []))
    if ty == "context":
        text = _describe_context(e.get("changes") or {})
        return f"🎨 {text}" if text else None
    if ty == "screenshot" and e.get("auto"):
        when = "muammo boshida — OLDIN" if e["auto"] == "problem_start" else "muammo oxirida — KEYIN"
        return f"📷 Avto-skrinshot ({when}):\n\n   ![{e['file']}]({e['file']})"
    if ty == "screenshot":
        return f"📷 Skrinshot:\n\n   ![{e['file']}]({e['file']})"
    if ty == "voice_start":
        return f"🎙 Ovozli izoh boshlandi → {e.get('file', '')} (quyidagi harakatlar shu izoh bilan tushuntirilgan)"
    if ty == "voice":
        text = e.get("transcript")
        line = f"🎙 Ovozli izoh ({e.get('seconds', '?')} s): [{e['file']}]({e['file']})"
        if text:
            line += f"\n\n   > {text}"
        return line
    if ty == "marker":  # eski format (v0.7 gacha)
        return f"⚠️ **MUAMMO BELGISI #{e.get('n')}** — foydalanuvchi bu yerda qiynaldi"
    if ty == "problem_start":
        return (f"⚠️ **MUAMMO #{e.get('n')} BOSHLANDI** — foydalanuvchi qiynalyapti; "
                f"🔸 belgili qatorlar — uning yechim izlashi")
    if ty == "problem_end":
        if e.get("unfinished"):
            return f"⛔ **MUAMMO #{e.get('n')} YAKUNLANMADI** (sessiya tugadi, {_fmt_dur(e.get('seconds'))})"
        return f"✅ **MUAMMO #{e.get('n')} TUGADI** — {_fmt_dur(e.get('seconds'))} ketdi"
    if ty == "pause":
        return "⏸ Pauza (bu oraliq yozilmagan)"
    if ty == "resume":
        return "▶ Davom etdi"
    if ty == "error":
        return f"(xato: {e.get('where')}: {e.get('message')})"
    return None


def _load_transcripts(session_dir: Path) -> dict[str, str]:
    p = session_dir / "transcripts.json"
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def build_report(session_dir: Path) -> str:
    session_dir = Path(session_dir)
    events = read_events(session_dir / "events.jsonl")
    transcripts = _load_transcripts(session_dir)
    for e in events:
        if e.get("type") == "voice" and e.get("file") in transcripts:
            e["transcript"] = transcripts[e["file"]]

    duration = events[-1]["t"] if events else 0
    counts = Counter(e["type"] for e in events)
    apps = Counter(e.get("app") for e in events if e.get("type") == "window" and e.get("app"))
    start = events[0]["ts"] if events else "?"

    out: list[str] = []
    out.append(f"# Ish sessiyasi hisoboti — {session_dir.name}\n")
    out.append("> **AI uchun ko'rsatma:** Bu — foydalanuvchining kompyuterdagi haqiqiy ish jarayoni yozuvi. "
               "Uning qanday ishlashini, qaysi dasturlar va tugmalardan foydalanishini o'rganing. "
               "⚠️ … ✅ oralig'i (🔸 qatorlar) — foydalanuvchi qiynalgan muammo va uni qanday yechgani. "
               "Har bir muammo uchun OLDIN va KEYIN skrinshotlarini solishtiring (nima o'zgardi), "
               "oradagi harakatlardan esa qanday qilinganini tushuning. So'ng: 1) muammoning sababini, "
               "2) tezroq qo'lda bajarish yo'lini, 3) iloji bo'lsa avtomatlashtirishni (skript, makros, "
               "uslub/shablon sozlamasi) — aynan o'sha dastur uchun — taklif qiling. "
               "Takrorlanayotgan ishlarga alohida e'tibor bering. "
               "🎙 izohlar (bo'lsa) — foydalanuvchining o'z tushuntirishi.\n")
    out.append("## Umumiy ma'lumot\n")
    out.append(f"- Boshlangan: {start}")
    out.append(f"- Davomiyligi: {_fmt_t(duration)}")
    out.append(f"- Bosishlar: {counts['click']}, matn bloklari: {counts['type']}, "
               f"tugma kombinatsiyalari: {counts['hotkey']}")
    out.append(f"- Skrinshotlar: {counts['screenshot']}, ovozli izohlar: {counts['voice']}, "
               f"muammolar: {counts['problem_start'] + counts['marker']}")
    if apps:
        out.append("- Dasturlar: " + ", ".join(f"{a} ({n})" for a, n in apps.most_common()))
    out.append("")

    docs: list[str] = []
    for e in events:
        ty = e.get("type")
        if ty == "file" and e.get("source") == "com":
            names = [e.get("file")]
        elif ty == "documents":
            names = e.get("files", [])
        elif ty == "context":
            names = [e.get("doc")]
        else:
            names = []
        for n in names:
            if n and n not in docs:
                docs.append(n)
    styles = Counter(
        f"{e.get('app')}: {e['changes']['style']}" for e in events
        if e.get("type") == "context" and "style" in (e.get("changes") or {})
    )
    if docs or styles:
        out.append("## Hujjatlar va uslublar\n")
        if docs:
            out.append("- Hujjatlar: " + ", ".join(f"`{d}`" for d in docs))
        if styles:
            out.append("- Ko'p ishlatilgan uslublar: " + ", ".join(f"{k} ({n})" for k, n in styles.most_common(10)))
        out.append("")

    problems = _problems(events)
    markers = [e for e in events if e.get("type") == "marker"]
    if problems or markers:
        out.append("## ⚠️ Muammolar (qisqacha)\n")
        for p in problems:
            st, en = p["start"], p["end"]
            where = f"{st.get('app', '?')}: {st.get('window', '')}"
            if en is None or en.get("unfinished"):
                span = f"{_fmt_t(st['t'])} → yakunlanmadi"
            else:
                span = f"{_fmt_t(st['t'])} → {_fmt_t(en['t'])} ({_fmt_dur(en.get('seconds'))})"
            shots = " · ".join(f"{label}: [{f}]({f})" for label, f in (("oldin", p["before"]), ("keyin", p["after"])) if f)
            out.append(f"- #{p['n']} — {span}, {where}" + (f" · {shots}" if shots else ""))
        for m in markers:
            out.append(f"- #{m.get('n')} — {_fmt_t(m['t'])}, {m.get('app', '?')}: {m.get('window', '')}")
        out.append("")

    out.append("## Xronologiya\n")
    in_problem = False
    last_win: tuple | None = None  # (app, sarlavha masshtabsiz)
    last_click: dict | None = None
    last_title = None
    for e in events:
        ty = e.get("type")
        prefix = "🔸 " if in_problem else ""
        if ty == "window" and _noise(e):
            continue
        if ty == "window":
            title = _window_title(e)
            if title and e.get("app") == (last_win or (None,))[0]:
                prev_title, last_title = last_title, title
            else:
                prev_title = last_title
                if title:
                    last_title = title
            key = (e.get("app"), ZOOM_RE.sub("", title))
            zoom = ZOOM_RE.search(title)
            if not title and last_win and e.get("app") == last_win[0]:
                continue  # shu dasturning nomsiz qalqib chiquvchi oynasi (ro'yxat, dialog)
            if key == last_win and title == prev_title:
                continue  # o'sha oynaga qaytdi (qalqib chiquvchi oynadan keyin)
            if key == last_win and zoom:
                # faqat masshtab o'zgardi — yangi bo'lim emas, bitta qator
                line = f"- `{_fmt_t(e['t'])}` {prefix}🔍 Masshtab: {zoom.group(1)}"
                if out and "🔍 Masshtab:" in out[-1]:
                    out[-1] = line  # ketma-ket o'zgarishlardan faqat oxirgisi
                else:
                    out.append(line)
                continue
            last_win, last_click = key, None
            mark = " 🔸" if in_problem else ""
            out.append(f"\n### [{_fmt_t(e['t'])}]{mark} {e.get('app', '?')} — {title}\n")
            continue
        if _own_click(e) or _noise(e):
            continue
        if ty == "problem_end":
            in_problem = False
        if ty == "click":
            prev = last_click
            last_click = e
            if (prev is not None and e["t"] - prev["t"] <= DOUBLE_CLICK_SECONDS
                    and prev.get("element") == e.get("element") and prev.get("button") == e.get("button")
                    and out and out[-1].startswith(f"- `{_fmt_t(prev['t'])}`") and "Bosildi" in out[-1]):
                out[-1] = out[-1].replace("Bosildi", "2× bosildi", 1)
                last_click = None
                continue
        else:
            last_click = None
        d = _describe(e)
        if d:
            out.append(f"- `{_fmt_t(e['t'])}` {prefix}{d}")
        if ty == "problem_start":
            in_problem = True
    out.append("")
    return "\n".join(out)


def write_report(session_dir: Path) -> Path:
    path = Path(session_dir) / "report.md"
    path.write_text(build_report(session_dir), encoding="utf-8")
    return path
