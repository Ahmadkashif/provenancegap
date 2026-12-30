"""Marks what a person should look at in a chain of holders. It never says that a work was stolen."""
import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from .chain import Holder, is_museum, read

WAR = range(1933, 1946)
NOW = 9999
CONTINENT = """Austria Belgium Bulgaria Croatia Czechoslovakia Czech Denmark Estonia Finland France Germany Greece Holland Hungary Italy Latvia Lithuania Luxembourg Monaco Netherlands Norway Poland Portugal
Romania Russia Serbia Slovakia Slovenia Spain Sweden Switzerland Ukraine Yugoslavia Liechtenstein Bavaria Prussia Belgique Deutschland
Paris Berlin Munich München Vienna Wien Amsterdam Rotterdam Hague Haarlem Utrecht Leiden Laren Brussels Antwerp Ghent Bruges Liège Cologne Köln Frankfurt Hamburg Dresden Leipzig Düsseldorf Stuttgart Hannover Hanover
Nuremberg Bremen Mannheim Freiburg Weimar Potsdam Augsburg Heidelberg Darmstadt Rome Florence Milan Venice Naples Turin Genoa Bologna Siena Verona Palermo Basel Zurich Zürich Geneva Bern Lucerne Lausanne Lugano Ascona
Madrid Barcelona Seville Lisbon Budapest Prague Warsaw Cracow Krakow Copenhagen Stockholm Oslo Helsinki Petersburg Moscow Athens Lyon Marseille Marseilles Nice Cannes Bordeaux Strasbourg Rouen Versailles Neuilly
Giverny Dijon Lille Toulouse Grenoble Avignon Bucharest Belgrade Sofia Riga Salzburg Innsbruck Graz""".split()
CONTINENT_RE = re.compile(r"\b(?:" + "|".join(CONTINENT) + r")\b")
ART_OF_THE_ANCIENT = 1000  # works finished before this year count as ancient
SEIZED = re.compile(r"confiscat|\bseized\b|\blooted\b|Einsatzstab|\bE\.?R\.?R\b|Goering|Göring|Central Collecting|restitut|forced sale", re.I)


@dataclass
class Flag:
    kind: str  # "war years", "after 1970", "name", "seizure"
    level: str  # "first" or "later"
    says: str
    years: list[int] = field(default_factory=list)


@dataclass
class Report:
    chain: list[Holder]
    known: list[tuple[int, int]]  # spans in which the holders are named and linked
    gap: list[int]
    flags: list[Flag]


def spans(chain: list[Holder], made: int | None = None) -> list[tuple[int, int]]:
    """Time that each unbroken run of holders covers, from its first dated fact to its last."""
    runs, now = [], []
    for k, h in enumerate(chain):
        if k and not h.direct:
            runs.append(now)
            now = []
        if h.how != "loan":
            for d in h.dates:
                # "by the 1930s" proves a holder only from the end of the decade
                now += [d.last if not now else d.first] if d.kind == "by" and d.first != d.last else [d.first, d.last]
            if h.dates and is_museum(h.name) and h.owner:
                now.append(NOW)  # the museum still has it
            follower = chain[k + 1] if k + 1 < len(chain) else None
            if h.died and follower and follower.direct and follower.how in ("descent", "bequest"):
                now.append(h.died)
            if made and k == 0 and re.search(r"\bartist\b|\bartist['’]s\b", h.name, re.I):
                now.append(made)
    runs.append(now)
    return [(min(r), max(r)) for r in runs if r]


def war_gap(known: list[tuple[int, int]]) -> list[int]:
    return [y for y in WAR if not any(a <= y <= b for a, b in known)]


def arrived(chain: list[Holder]) -> int | None:
    """Year that the museum got the work: the last date of the last museum entry."""
    years = [d.last for h in chain if is_museum(h.name) for d in h.dates]
    return max(years) if years else max((d.last for h in chain for d in h.dates), default=None)


def on_continent(chain: list[Holder]) -> bool:
    """Any holder who may have had the work by 1945 is placed in continental Europe."""
    return any(CONTINENT_RE.search(" ".join(h.places) + " " + h.text.split("[")[0]) for h in chain if not h.dates or min(d.first for d in h.dates) <= 1945)


def flatten(text: str) -> str:
    return " " + re.sub(r"[^a-z]+", " ", unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()) + " "


def load_names(path: Path) -> list[dict]:
    """The user's own list. No list comes with the tool."""
    try:
        listed = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as error:
        raise ValueError(f"{path} is not a JSON file: {error}") from None
    if not isinstance(listed, list):
        raise ValueError(f"{path} must hold a list of entries, each with name, note and link.")
    for k, entry in enumerate(listed, 1):
        if not isinstance(entry, dict) or not all(isinstance(entry.get(key), str) and entry[key].strip() for key in ("name", "note", "link")):
            raise ValueError(f"{path}, entry {k}: name, note and link are all needed.")
        if len(flatten(entry["name"]).split()) < 2:
            raise ValueError(f"{path}, entry {k}: give a full name in Latin letters. One word would match too many people.")
    return listed


def check(text: str, made: int | None = None, listed: list[dict] | None = None) -> Report:
    """`made` is the last year in which the work may have been made. Without it, the 1970 check is skipped. `listed` holds the user's own names, if any."""
    chain = read(text)
    known, got, flags = spans(chain, made), arrived(chain), []
    gap = war_gap(known)
    if (made is not None and made > 1945) or (got is not None and got < 1933):
        gap = []
    if gap:
        started = max(gap[0], made) if made and made in gap else gap[0]
        gap = [y for y in gap if y >= started]
        first = on_continent(chain)
        span = f"{gap[0]} to {gap[-1]}" if len(gap) > 1 else str(gap[0])
        flags.append(Flag("war years", "first" if first else "later", f"No dated holder for {span}." + (" An earlier holder is placed in continental Europe." if first else ""), gap))
    if made is not None and made <= ART_OF_THE_ANCIENT:
        since = min((a for a, _ in known), default=None)
        if since is None or since > 1970:
            flags.append(Flag("after 1970", "first", "Ancient work with " + (f"no dated fact before {since}." if since else "no dated fact at all.")))
    flat = flatten(text)
    for person in listed or []:
        if flatten(person["name"]) in flat:
            flags.append(Flag("name", "first", f"The name {person['name']} is on your list. It may be another person with the same name. Your note: {person['note']} ({person['link']})"))
    if SEIZED.search(text):
        flags.append(Flag("seizure", "first", "The text itself mentions a seizure or a return. Read how it ended."))
    return Report(chain, known, gap, flags)
