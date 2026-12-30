"""Command line: read, list, study, demo."""
import argparse
import csv
import json
import sys
from pathlib import Path

from .check import NOW, Report, check, load_names

NOTE = "These are things to look up, not findings. A missing year does not mean that a work was stolen."

NAMES_HELP = "your own JSON list of names to mark, each entry with name, note and link (off by default)"


def show(report: Report) -> None:
    for k, h in enumerate(report.chain):
        link = "  " if not k else "->" if h.direct else ".."
        dates, places = ", ".join(d.text for d in h.dates), ", ".join(h.places)
        print(f"  {link} {h.name or 'not named'}{' (unsure)' if h.unsure else ''}  {places}  [{dates or 'no date'}]{'  ' + h.how if h.how else ''}")
    print("  known: " + (", ".join(f"{a} to {'today' if b == NOW else b}" for a, b in report.known) or "no dated fact"))
    for f in report.flags:
        print(f"  {'LOOK FIRST' if f.level == 'first' else 'look later'}: {f.says}")
    if not report.flags:
        print("  nothing marked")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="provenancegap", description="Reads an ownership text and marks what a person should check.")
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("read", help="read one ownership text")
    p.add_argument("text")
    p.add_argument("--made", type=int, help="last year in which the work may have been made, negative for BCE")
    p.add_argument("--names", type=Path, help=NAMES_HELP)
    p = commands.add_parser("list", help="check a CSV with the columns id, made, text")
    p.add_argument("file", type=Path)
    p.add_argument("--out", type=Path, default=Path("to-check.csv"))
    p.add_argument("--names", type=Path, help=NAMES_HELP)
    p = commands.add_parser("study", help="measure on hand labels, planted problems and the whole collection")
    p.add_argument("--data", type=Path, default=Path("data/provenance.jsonl"))
    p.add_argument("--save", action="store_true")
    commands.add_parser("demo", help="offline demo on eight works")
    args = parser.parse_args(argv)
    listed = None
    if getattr(args, "names", None):
        try:
            listed = load_names(args.names)
        except (OSError, ValueError) as error:
            print(error, file=sys.stderr)
            return 2
    if args.command == "read":
        show(check(args.text, args.made, listed))
        print(NOTE)
        return 0
    if args.command == "list":
        return do_list(args, listed)
    if args.command == "demo":
        from .demo import run_demo
        return run_demo(Path.cwd())
    from .study import load, on_labels, planted, whole_collection
    if not args.data.exists():
        print(f"{args.data} is missing. Run: python -I scripts/fetch_data.py", file=sys.stderr)
        return 2
    rows = load(args.data)
    result = {"labels": on_labels(json.loads(Path("study/labels.json").read_text())), "planted": planted(rows), "collection": whole_collection(rows)}
    print(json.dumps(result, indent=1))
    if args.save:
        Path("study/results.json").write_text(json.dumps(result, indent=1) + "\n")
    return 0


def do_list(args, listed: list[dict] | None = None) -> int:
    try:
        with args.file.open(newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except OSError as error:
        print(error, file=sys.stderr)
        return 2
    if not rows or not {"id", "text"} <= set(rows[0]):
        print("The CSV needs the columns id and text, and made if known.", file=sys.stderr)
        return 2
    out = []
    for r in rows:
        made = (r.get("made") or "").strip()
        report = check(r["text"] or "", int(made) if made.lstrip("-").isdigit() else None, listed)
        out += [(f.level != "first", -len(f.years), r["id"], f.level, f.kind, f.says) for f in report.flags]
    out.sort()
    with args.out.open("w", newline="") as f:
        csv.writer(f).writerows([["id", "look", "kind", "why"], *(o[2:] for o in out)])
    print(f"{len(rows)} works, {len({o[2] for o in out})} with something to look up. Wrote {args.out}. {NOTE}")
    return 0
