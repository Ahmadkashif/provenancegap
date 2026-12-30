"""Measures the reader on hand labels, and the checks on real texts with planted problems."""
import json
import random
import re
from pathlib import Path

from .chain import MONTHS, YEAR, died_in
from .check import ART_OF_THE_ANCIENT, WAR, check


def simple_chain(text: str) -> list[tuple[str, int | None]]:
    """Baseline: cut at each semicolon and full stop, take the words up to the first comma and the last year."""
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)", "", text)
    out = []
    for piece in re.split(r";|\.\s+(?=[A-Z])", text):
        years = re.findall(rf"\b{YEAR}\b", piece)
        name = re.sub(r"^.*?\bto (?:the )?", "", piece.strip()).split(",")[0]
        if name:
            out.append((name, int(years[-1]) if years else None))
    return out


def simple_gap(text: str) -> bool:
    """Baseline: no year from 1933 to 1945 anywhere, and the last year is 1933 or later."""
    years = [int(y) for y in re.findall(rf"\b{YEAR}\b", re.sub(r"\[[^\]]*\]|\([^)]*\)", "", text))]
    return not any(y in WAR for y in years) and (not years or years[-1] >= 1933)


def simple_late(text: str) -> bool:
    """Baseline: no year before 1971 anywhere."""
    return not any(int(y) <= 1970 for y in re.findall(rf"\b{YEAR}\b", text))


def pair(found: list[tuple[str, int | None]], truth: list) -> tuple[int, int]:
    """Matches holders in order. Returns names matched, and names matched with the right year as well."""
    best = [[(0, 0)] * (len(truth) + 1) for _ in range(len(found) + 1)]
    for i, (name, year) in enumerate(found):
        for j, (key, when) in enumerate(truth):
            hit = key.lower() in name.lower()
            a, b = best[i][j]
            best[i + 1][j + 1] = max(best[i][j + 1], best[i + 1][j], (a + hit, b + (hit and year == when)))
    return best[-1][-1]


def score(hits: int, found: int, truth: int) -> dict:
    p, r = hits / max(found, 1), hits / max(truth, 1)
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(2 * p * r / max(p + r, 1e-9), 3)}


def rates(said: list[bool], truth: list[bool]) -> dict:
    both = sum(a and b for a, b in zip(said, truth))
    return {"flagged": sum(said), "true": sum(truth), "found": both, "false_alarms": sum(said) - both, "agree": sum(a == b for a, b in zip(said, truth)), "of": len(truth)}


def on_labels(labels: list[dict]) -> dict:
    ours, plain, n_ours, n_plain, truth = [0, 0], [0, 0], 0, 0, 0
    gap, simple, years, late, simple_l = [], [], 0, [], []
    for x in labels:
        report = check(x["text"], x["made"])
        chain = [(h.name, h.dates[0].first if h.dates else None) for h in report.chain]
        base = simple_chain(x["text"])
        for total, found in ((ours, chain), (plain, base)):
            a, b = pair(found, x["holders"])
            total[0] += a
            total[1] += b
        n_ours, n_plain, truth = n_ours + len(chain), n_plain + len(base), truth + len(x["holders"])
        gap.append(bool(report.gap))
        years += report.gap == x["gap"]
        simple.append(simple_gap(x["text"]))
        late.append(any(f.kind == "after 1970" for f in report.flags))
        simple_l.append(x["made"] <= ART_OF_THE_ANCIENT and simple_late(x["text"]))
    want, want_late = [bool(x["gap"]) for x in labels], [x["ancient_after_1970"] for x in labels]
    return {"texts": len(labels), "holders": truth,
            "names": {"provenancegap": score(ours[0], n_ours, truth), "simple split": score(plain[0], n_plain, truth)},
            "names_and_years": {"provenancegap": score(ours[1], n_ours, truth), "simple split": score(plain[1], n_plain, truth)},
            "war_gap": {"provenancegap": rates(gap, want), "year search": rates(simple, want), "same_years": years},
            "after_1970": {"provenancegap": rates(late, want_late), "year search": rates(simple_l, want_late)}}


def planted(rows: list[dict], count: int = 300, seed: int = 7) -> dict:
    """Edits one date in real texts, so the right answer is known without reading them."""
    rng, war, late = random.Random(seed), [], []
    seen = set()
    for r in rows:
        text, made = r["text"], r["made"]
        bare = re.sub(r"\[[^\]]*\]", "", text)
        if text in seen or made is None:
            continue
        seen.add(text)
        first, *rest = bare.split(";")
        dated = re.findall(rf"\bby (?:(?:{MONTHS})\.? )?(?:\d{{1,2}}, )?({YEAR})(?!s|\d|[-–])", first)
        plain = re.sub(r"\([^)]*\)", "", bare)
        others = [int(y) for y in re.findall(rf"\b{YEAR}\b", plain)]
        # Only chains that a reader can judge at once: one holder "by" a year first, every link a semicolon.
        if len(dated) != 1 or not rest or others.count(int(dated[0])) != 1 or re.search(r"\.\s+[A-Z][a-z]{3,}", re.sub(r"\b(?:Mrs?|Dr|St|Rev|Miss)\.", "", plain.split(";")[0])) \
                or re.search(r"\w{4,}\.\s+[A-Z]|\d\.\s+[A-Z]", plain) or "Art Institute" not in rest[-1]:
            continue
        start, later = int(dated[0]), [y for y in others if y != int(dated[0])]
        if not later or re.search(r"\b(?:lot|no\.|from|until|to at least)\b", plain):
            continue
        change = lambda year: re.sub(rf"\bby ((?:(?:{MONTHS})\.? )?(?:\d{{1,2}}, )?){start}", rf"by \g<1>{year}", text, count=1)
        died, new = died_in(first), min(1947, *later)
        if made < 1933 and start <= 1932 and new >= 1934 and not (died and died < new):
            war.append((text, made, change(new)))
        new = min(1990, *later)
        if made <= ART_OF_THE_ANCIENT and start <= 1970 and new >= 1971 and not (died and died < new):
            late.append((text, made, change(new)))
    war, late = (rng.sample(sorted(x), min(count, len(x))) for x in (war, late))

    def kinds(text, made):
        return {f.kind for f in check(text, made).flags}
    return {"war_gap": {"texts": len(war), "found": sum("war years" in kinds(t, m) for _, m, t in war), "false_alarms_before_edit": sum("war years" in kinds(o, m) for o, m, _ in war),
                        "year_search_found": sum(simple_gap(t) for *_, t in war), "year_search_false_alarms": sum(simple_gap(o) for o, *_ in war)},
            "after_1970": {"texts": len(late), "found": sum("after 1970" in kinds(t, m) for _, m, t in late), "false_alarms_before_edit": sum("after 1970" in kinds(o, m) for o, m, _ in late),
                          "year_search_found": sum(simple_late(t) for *_, t in late), "year_search_false_alarms": sum(simple_late(o) for o, *_ in late)}}


def whole_collection(rows: list[dict]) -> dict:
    count = {"works": len(rows), "texts": len({r["text"] for r in rows}), "war years": 0, "war years, look first": 0, "after 1970": 0, "seizure": 0, "any, look first": 0}
    for r in rows:
        flags = check(r["text"], r["made"]).flags
        for f in flags:
            count[f.kind] += 1
            count["war years, look first"] += f.kind == "war years" and f.level == "first"
        count["any, look first"] += any(f.level == "first" for f in flags)
    return count


def load(path: Path) -> list[dict]:
    with path.open() as f:
        return [{"id": r["id"], "title": r["title"], "made": r["date_end"], "text": r["provenance_text"]} for r in map(json.loads, f)]
