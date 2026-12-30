"""Turns an ownership text into a chain of holders with places and dates.

It follows the usual museum style: a semicolon means the work passed straight to the next holder,
a full stop means that the link between two holders is not known.
"""
import re
from dataclasses import dataclass, field

YEAR = r"(?:1[0-9]|20)\d\d"
MONTHS = "Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sept?|Oct|Nov|Dec|January|February|March|April|August|September|October|November|December"
SHORT = {"mr", "mrs", "ms", "dr", "st", "rev", "col", "prof", "mme", "mlle", "bros", "no", "nos", "cat", "inv", "hon", "gen", "capt", "vs", "ill", "c", "ca", "d", "b", "messrs", "fig", "pl", "vol", "p", "pp", "acc",
         "jun", "jul", "sept", "sep", "cav", "comm", "baronne", "approx", "sgt", "lt", "maj", "ste", "mgr", "geb", "op", "ed", "nr", "wm", "chas", "geo", "jos", "thos", *(m.lower() for m in MONTHS.replace("?", "").split("|") if len(m) < 5)}
COMPANY = {"co", "ltd", "inc", "jr", "sr", "corp", "cie", "esq"}
STARTS = re.compile(r"(?:Sold|By|Given|Possibly|Probably|With|Purchased|Acquired|Private|Bequeathed|The|Consigned|Offered|His|Her|Transferred)\b")
DATE = re.compile(rf"""(?P<word>\b(?:probably\ |possibly\ )?(?:by\ at\ least|at\ least\ by|no\ later\ than|at\ least|by\ about|by|from|since|until|till|after|before|prior\ to|between|about|around|circa|c\.|ca\.|in|to|on|early|mid-?|late|the))?\s*
    (?:the\ )?(?:early\ |mid-?\s?|late\ )?(?:(?:\d{{1,2}}(?:st|nd|rd|th)?[\s,]+)?(?:{MONTHS})\b\.?\s*(?:\d{{1,2}}(?:st|nd|rd|th)?(?:\s?[-–‒]\s?(?:(?:{MONTHS})\.?\s)?\d{{1,2}})?)?,?\s+)?
    (?P<year>(?<![\d.])(?:1[4-9]|20)\d\d)(?P<tens>s)?(?:\s?[-–‒/]\s?(?P<end>(?:1[4-9]|20)\d\d|\d\d?)(?![\d.]))?(?!\d)""", re.X)
HOW = [("seized", r"confiscat|seized|looted|expropriat|spoliat"), ("returned", r"restitut|returned to|recovered by"), ("loan", r"(?:on|intermittently on|as a|long-term) loan|lent (?:to|by)|on deposit"),
       ("agent", r"^(?:possibly |probably )?(?:with|consigned|offered|placed with|stock)\b"), ("descent", r"by descent|inherit|thence by|by inheritance|to (?:his|her|their) (?:heirs?|estate|widow|son|daughter)"),
       ("bequest", r"bequeath|bequest"), ("gift", r"\bgiven\b|\bgift\b|donated|presented|promised|partial and"), ("exchange", r"exchang|\btraded\b"),
       ("sale", r"\bsold\b|purchas|bought|\bsale\b|acquired|price reimbursed"), ("transfer", r"transferred|accessioned|passed to|corporate merger|to the art institute")]
HOUSES = re.compile(r"Sotheby|Christie|Parke[- ]Bernet|Dorotheum|H[ôo]tel Drouot|Galerie Georges Petit|Lepke|Phillips|Bonhams|Swann|Kornfeld|Gutekunst|Karl & Faber|Boerner|Butterfield|American Art Association|Anderson Galleries|Puttick|Lempertz|Ketterer|Frederik Muller", re.I)
KIN = r"(?:grand|great-?|step|half-?)*-?(?:sons?|daughters?|brothers?|sisters?|wife|widow|widower|husband|nephews?|nieces?|mother|father|parents|children|heirs?|cousins?|family|estate|descendants?|child|sons and daughters)(?:-in-law)?"
LEAD = re.compile(rf"^(?:(?:his|her|their|the artist['’]s|the latter['’]s|its|the)\s+)?(?:{KIN})(?:\s+(?:and|or)\s+(?:his |her |their )?(?:{KIN}))?(?:,\s*|\s+(?:of\s+)?(?=[A-Z])|$)", re.I)


@dataclass
class Date:
    kind: str  # "on", "by", "from", "until", "after", "about"
    first: int
    last: int

    @property
    def text(self) -> str:
        span = str(self.first) if self.first == self.last else f"{self.first} to {self.last}"
        return span if self.kind == "on" else f"{self.kind} {span}"


@dataclass
class Holder:
    name: str
    how: str = ""  # how the work came to this holder, "" when the text does not say
    direct: bool = False  # came straight from the holder before
    places: list[str] = field(default_factory=list)
    dates: list[Date] = field(default_factory=list)
    died: int | None = None
    unsure: bool = False
    through: str = ""  # auction house or agent
    text: str = ""
    note: str = ""

    @property
    def owner(self) -> bool:
        return self.how not in ("loan", "agent")


def pieces(text: str) -> list[tuple[str, str, bool]]:
    """Splits into (text, bracket notes, linked to the piece before)."""
    out, now, note, depth, square, linked = [], [], [], 0, 0, False
    text = re.sub(r"[\r\n]+", "  ", text)

    def close(next_linked):
        nonlocal now, note, linked
        body = re.sub(r"\s+([,.;])", r"\1", re.sub(r"\s+", " ", "".join(now))).strip(" ,.;")
        if body:
            out.append((body, " ".join("".join(note).split()), linked))
            linked = next_linked
        elif not next_linked:
            linked = False
        now, note = [], []
    for k, ch in enumerate(text):
        if ch == "[":
            square += 1
        elif ch == "]":
            square = max(0, square - 1)
            note.append(" ")
        elif square:
            note.append(ch)
        elif ch == "(":
            depth += 1
            now.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            now.append(ch)
        elif ch == ";" and not depth:
            close(True)
        elif ch == "." and not depth and ends_sentence(text, k):
            close(False)
        else:
            now.append(ch)
    close(False)
    return out


def ends_sentence(text: str, k: int) -> bool:
    after = re.sub(r"^\d?(?:\s*\[[^\]]*\])*", "", text[k + 1:k + 400])
    if not after.strip():
        return True
    if not after[0].isspace() or not re.match(r"[\s\"“‘']*(?:[A-ZÀ-Þ]|\d|de |van |von |by |sold )", after):
        return False
    before = re.search(r"([\w&'’-]+)$", text[:k])
    word = before[1].lower() if before else ""
    if word in SHORT or len(word) == 1 and word.isalpha():
        return False
    if word in COMPANY:
        return bool(STARTS.match(after.strip()))
    return True


def dates_in(text: str) -> list[Date]:
    text = re.sub(r"\b(?:lots?|nos?\.|number|p\.|£|\$|€)\s?\d[\d,.]*(?:\s?[-–]\s?\d+)?", lambda m: "#" * len(m[0]), text)
    out = []
    for m in DATE.finditer(text):
        first, word = int(m["year"]), (m["word"] or "").lower()
        word = re.sub(r"^(?:probably|possibly) ", "", word)
        last = first + 9 if m["tens"] else first
        if m["end"]:
            last = int(m["end"]) if len(m["end"]) == 4 else int(str(first)[:-len(m["end"])] + m["end"])
            last = max(first, last)
        if word in ("to", "and") and out and re.search(r"\b(?:from|between)\b", text[:m.start()]):
            out[-1] = Date("from", out[-1].first, last)
            continue
        kind = {"from": "from", "since": "from", "until": "until", "till": "until", "after": "after", "about": "about", "around": "about", "circa": "about", "c.": "about", "ca.": "about", "prior to": "by", "before": "by", "no later than": "by"}.get(word, "by" if "by" in word or word == "at least" else "on")
        if out and out[-1].kind in ("from", "on") and re.search(r"\b(?:to|until|through|and)\s*$", text[:m.start("year")]) and re.search(rf"{YEAR}\)?,?\s+(?:to|until|through|and)\s*(?:(?:{MONTHS})\.?\s*(?:\d+,?\s*)?)?$", text[:m.start("year")]):
            out[-1] = Date("from", out[-1].first, last)
            continue
        out.append(Date(kind, first, last))
    return out


def died_in(text: str) -> int | None:
    m = re.search(rf"\((?:[^()]*?;\s*)?(?:c\. ?)?(?:{YEAR}|\?)\s?[-–‒]\s?(?:c\. ?|after )?({YEAR})\b", text) or re.search(rf"\([^()]*\b(?:died|d\.)\s(?:c\. ?|in )?({YEAR})", text)
    return int(m[1]) if m else None


def holder(text: str, note: str, direct: bool) -> Holder:
    died = died_in(text)
    plain = re.sub(r"\s+", " ", re.sub(r"\([^()]*(?:\([^()]*\)[^()]*)*\)", "", text)).replace(" ,", ",").strip(" ,")
    unsure = bool(re.match(r"(?:possibly|probably|likely|perhaps|presumably|said to)\b", plain, re.I) or re.search(r"\b(?:possibly|probably) (?:to|by|sold|from)\b", plain))
    body = re.sub(r"^(?:possibly|probably|likely|perhaps|presumably)\s+", "", plain, flags=re.I)
    how = next((h for h, p in HOW if re.search(p, body, re.I)), "")
    dates, through = dates_in(plain), ""
    house = HOUSES.search(body)
    if how == "sale" and house:
        through = re.split(r",", body[house.start():])[0].strip()
    m = re.search(r"\b(?:through|via)\s+(.+?)(?=,? to |,|$)", body)
    if m and not re.match(r"(?:the )?(?:\w+ )?(?:funds|gift|prior|bequest)|(?:his|her|their|\d)", m[1]):
        through = m[1]
    who = recipient(body, how)
    if not who and how:
        who = "unnamed buyer" if how == "sale" else ""
    parts = [p.strip() for p in split_commas(who)]
    name = parts[0] if parts else ""
    rest = parts[1:]
    while rest and re.fullmatch(r"(?:Jr|Sr|Inc|Ltd|Co|Esq|I{1,3}|IV|M\.?D|Ph\.?D|LLC|\d(?:st|nd|rd|th) .*|(?:Baron|Earl|Duke|Count|Lord|Marquis|Marquess|Viscount|Prince)\b.*)\.?", rest[0]):
        name += ", " + rest.pop(0)
    places = []
    for p in rest:
        p = re.sub(rf"\s*\b(?:(?:probably |possibly )?(?:by|from|in|until|since|after|before|about|c\.|to|early|late|at least)\s)+.*\d{{2,4}}.*$|\s+(?:{MONTHS})\b.*$|\s+{YEAR}.*$", "", p).strip()
        p = re.sub(r"\s+(?:by|from|in|until|and|on)$", "", p)
        p = re.sub(r"^(?:then|and then|later|then in|near)\s+", "", p)
        for q in re.split(r"\s+(?:and|then|or)\s+", p):
            if re.match(r"[A-ZÀ-Þ]", q) and not re.search(rf"\d|\b(?:{MONTHS})\b|^(?:lot|no|ill|as|for|with|inv|Collection)\b|Galler|Antique|Auction|Arts|Museum|Company|Inc|Ltd|Sons|[Ss]ale|&", q) and len(q.split()) <= 5:
                places.append(q.strip(" ."))
    return Holder(name=tidy(name), how=how, direct=direct, places=places, dates=dates, died=died, unsure=unsure, through=through, text=text, note=note)


def split_commas(text: str) -> list[str]:
    return re.split(r",\s*(?![^()]*\))", text) if text else []


def recipient(body: str, how: str) -> str:
    """The words that name the new holder and what follows them."""
    if not how:
        return re.sub(r"^(?:the )?(?:private )?collection of (?=[A-Z])|^(?:Estate|estate) of (?=[A-Z])", "", body)
    if how == "agent":
        return re.sub(r"^(?:with|consigned (?:by .+? )?to|consigned (?:at|through)|offered (?:for sale )?(?:at|by|to|through)|placed with|stock of)\s+", "", body, flags=re.I)
    if how == "seized":
        m = re.search(r"\bby\s+(.+)", body)
        return re.split(r"\s+(?:from|where|and recovered)\s", m[1])[0] if m else ""
    m = re.search(r"\b(?:in|within|through) the (.+? family)\b", body) if how == "descent" else None
    if m:
        return m[1]
    # "sold by A to B", "sold, Sotheby's, London, 1911, lot 4, to B": the last "to" that starts a name
    hits = [m for m in re.finditer(r"(?<!\d )\bto\s+(?=(?:the |a |an |his |her |their |its |unnamed |unknown |private |de |von |van )|[A-ZÀ-Þ\"“])", body)
            if not re.search(rf"(?:{YEAR}|from [A-Z]\w+)\s*$", body[:m.start()]) or re.search(r"lot|no\.", body[:m.start()]) or how != "loan"]
    hits = [m for m in hits if not re.match(rf"to\s+(?:the )?(?:{MONTHS}|present)\b", body[m.start():])]
    if hits:
        return unkin(body[hits[-1].end() if not re.search(r"\bto\b", body[:hits[0].start()]) and len(hits) > 1 and how == "sale" else hits[0].end():])
    m = re.search(r"\b(?:purchased|bought|acquired|accessioned|inherited|commissioned)\b[^,]*?\bby\s+(.+)", body)
    if m:
        return unkin(m[1])
    m = re.match(r"(.+?),?\s+(?:purchased|bought|acquired)\b(.*)", body)
    if m and re.match(r"[A-ZÀ-Þ]", body):
        return m[1] + "," + m[2]
    m = re.match(r"([A-ZÀ-Þ].+?),?\s+(?:sold|his sale|her sale|sale)\b", body)
    if m and not HOUSES.match(body):  # "Edward Speelman, Ltd., sold ..." still names a holder
        return m[1]
    m = re.search(r"\bthence by descent|by descent$", body, re.I)
    return "family" if m else ""


def unkin(text: str) -> str:
    text = re.sub(r"^(?:an? )(?=(?:unnamed|unknown|private))", "", text.strip())
    short = LEAD.sub("", text, count=1)
    return short if short and re.match(r"[A-ZÀ-Þ]", short) and not re.match(rf"(?:{MONTHS})\b", short) else text


def tidy(name: str) -> str:
    name = re.sub(rf"\s*\b(?:(?:probably |possibly )?(?:by|from|in|until|since|after|before|about|c\.|at least)\s)+(?:(?:{MONTHS})\.?\s*(?:\d+,?\s*)?)?{YEAR}.*$|\s+{YEAR}\b.*$|\s+(?:with (?:the )?(?:funds|assistance)|through (?:the )?(?:prior|\w+ )?(?:gift|bequest|funds)|for £?\$?\d|as (?:a )?(?:gift|bequest|part)|in (?:honor|memory)).*$", "", name)
    return re.sub(r"^(?:the|The) (?=Art Institute|artist)", "", name).strip(" ,.;")


SELLER = re.compile(r"^(?:possibly |probably )?(?:(?:sold|given|consigned|purchased|bequeathed|donated) (?:by|from)|purchased .{0,40}?from|estate sale of|sale of)\s+(?!him\b|her\b|them\b|descent|the artist\b|his\b|the above)(.+?),?\s+(?:to|by)\s+(?:the )?(?=[A-ZÀ-Þa]).*$", re.I)


def same(a: str, b: str) -> bool:
    """Loose test that two spellings name one holder: they share their last long word."""
    x, y = ([w for w in re.findall(r"[^\W\d_]{3,}", re.sub(r"\b(?:and|the|Gallery|Company|Estate|Collection|family)\b", "", n)) ] for n in (a, b))
    return bool(x and y) and (x[-1].lower() == y[-1].lower() or set(map(str.lower, x)) <= set(map(str.lower, y)))


def read(text: str) -> list[Holder]:
    chain: list[Holder] = []
    for body, note, direct in pieces(text):
        h = holder(body, note, direct)
        if not (h.name or h.dates or h.how):
            continue
        seller = SELLER.match(re.sub(r"\([^()]*\)", "", body))
        if seller and not (chain and same(chain[-1].name, seller[1].split(",")[0])):
            giver = holder(seller[1], "", direct)
            if giver.name and re.match(r"[A-ZÀ-Þ]", giver.name) and not HOUSES.match(giver.name):
                chain.append(giver)
                h.direct = True
        last = chain[-1] if chain else None
        if last and h.direct and not h.how and h.name and (last.name == "unnamed buyer" and not last.died or same(last.name, h.name)):
            # "sold, Paris, 1880, lot 4; Name, London" and "to Name; Name, London" speak of one holder
            last.name, last.text = h.name, f"{last.text}; {h.text}"
            last.places, last.dates, last.died = last.places + h.places, last.dates + h.dates, h.died or last.died
            continue
        chain.append(h)
    return chain


def is_museum(name: str) -> bool:
    return bool(re.search(r"\bArt Institute\b", name))
