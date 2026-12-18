"""CI: selftest.json ni o'qib, GitHub izohlari (annotations) va xulosa jadvalini chiqaradi."""
import json
import os
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
rows = ["| | Tekshiruv | Natija |", "|---|---|---|"]
for name, r in data["checks"].items():
    detail = str(r.get("detail", "")).replace("\n", " ").replace("|", "/")[:300]
    if r["ok"]:
        print(f"::notice title=OK {name}::{detail}")
        mark = "✅"
    else:
        level = "error" if r["critical"] else "warning"
        print(f"::{level} title={name}::{detail}")
        mark = "❌" if r["critical"] else "⚠️"
        if r.get("trace"):
            print(r["trace"])
    rows.append(f"| {mark} | {name} | {detail} |")
summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a", encoding="utf-8") as f:
        f.write(f"## O'zini tekshirish (v{data['version']}, frozen={data['frozen']})\n\n" + "\n".join(rows) + "\n")
print("UMUMIY:", "OK" if data["ok"] else "XATO")
sys.exit(0 if data["ok"] else 1)
