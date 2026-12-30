"""Offline demo: eight works from the Art Institute of Chicago."""
import json
import sys
from importlib.resources import files
from pathlib import Path

from .check import check
from .cli import NOTE, show


def run_demo(folder: Path) -> int:
    try:
        works = json.loads((folder / "examples" / "works.json").read_text())
        study = json.loads((folder / "study" / "results.json").read_text())
    except FileNotFoundError as error:
        print(f"Run the demo from the project folder. Missing: {error.filename}", file=sys.stderr)
        return 2
    cards = []
    for w in works:
        report = check(w["text"], w["made"])
        print(f"\n{w['title']} ({w['date']})")
        show(report)
        cards.append(w | {"known": report.known, "gap": report.gap, "flags": [{"level": f.level, "says": f.says} for f in report.flags],
                          "chain": [{"name": h.name or "Not named", "places": h.places, "dates": [d.text for d in h.dates], "direct": h.direct, "unsure": h.unsure, "how": h.how} for h in report.chain]})
    ours, plain = study["labels"]["war_gap"]["provenancegap"], study["labels"]["war_gap"]["year search"]
    print(f"\nOn {ours['of']} labelled texts, right about missing war years on {ours['agree']}. A plain search for years: {plain['agree']}.\n{NOTE}")
    data = json.dumps({"works": cards, "study": study}, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    out = folder / "demo" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(files("provenancegap").joinpath("page.html").read_text().replace("__DATA__", data))
    print("Wrote demo/index.html")
    return 0
