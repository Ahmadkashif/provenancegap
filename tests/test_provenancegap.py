import json
import re
from pathlib import Path

import pytest

from provenancegap import cli
from provenancegap.chain import dates_in, died_in, pieces, read
from provenancegap.check import NOW, check, load_names
from provenancegap.study import on_labels, pair, simple_gap

ROOT = Path(__file__).resolve().parents[1]
MUSEUM = "given to the Art Institute of Chicago"


def kinds(text, made=1800):
    return {f.kind for f in check(text, made).flags}


# 1. The chain
def test_a_text_becomes_a_chain():
    chain = read(f"Anna Berg (1870–1950), Berlin, by 1912; sold to Paul Lind, Oslo, May 3, 1931. Carl Holm, Paris; by descent to his daughter, Eva Holm, Nice, 1960; {MUSEUM}, 1971.")
    assert [h.name for h in chain] == ["Anna Berg", "Paul Lind", "Carl Holm", "Eva Holm", "Art Institute of Chicago"]
    assert [h.direct for h in chain] == [False, True, False, True, True]
    assert [h.how for h in chain] == ["", "sale", "", "descent", "gift"]
    assert chain[0].places == ["Berlin"] and chain[0].dates[0].text == "by 1912" and chain[1].dates[0].first == 1931


def test_an_auction_names_the_buyer_not_the_house():
    h, = read("Sold, Sotheby’s, London, April 27, 1977, lot 1931, to Jane Roe, Leeds")
    assert (h.name, h.through, h.dates[0].first) == ("Jane Roe", "Sotheby’s", 1977)


def test_a_seller_in_the_same_sentence_is_a_holder_too():
    assert [h.name for h in read("Sold by Weber Gallery, Zurich, to the Art Institute, 1969")] == ["Weber Gallery", "Art Institute"]


def test_a_buyer_repeated_after_the_sale_is_one_holder():
    assert [h.name for h in read("Sold, Paris, 1880, lot 4, to Jan Smit; Jan Smit (died 1899), Leiden; " + MUSEUM)] == ["Jan Smit", "Art Institute of Chicago"]


@pytest.mark.parametrize("text,want", [("from 1892 to 1912", (1892, 1912)), ("1916–20", (1916, 1920)), ("1916/17", (1916, 1917)), ("the 1920s", (1920, 1929)), ("c. 1906", (1906, 1906)), ("by Dec. 6, 1945", (1945, 1945))])
def test_dates(text, want):
    d, = dates_in(text)
    assert (d.first, d.last) == want


# 2. Traps
def test_full_stops_in_names_do_not_split():
    assert len(pieces("Mrs. J. P. van der Berg, St. Louis; sold to M. Knoedler & Co., New York")) == 2


def test_notes_life_dates_and_lots_are_not_holdings():
    report = check(f"Max Lind (1935–1940) [see letter of 1938; and Smith 1941. Copy in file]; sold, lot 1937, 1950; {MUSEUM}, 1960.", 1800)
    assert report.known == [(1950, NOW)] and len(report.gap) == 13
    assert died_in("Max Lind (1861–1940)") == 1940


@pytest.mark.parametrize("text", ["", " ", ";;;...", "[only a note", "((((", "1938", "Unknown.", "–" * 500, "a; " * 2000])
def test_odd_texts_do_not_crash(text):
    check(text, None)


# 3. The war years
@pytest.mark.parametrize("text,made,gap", [
    (f"Anna Berg, Berlin, by 1931; {MUSEUM}, 1950.", 1800, []),
    (f"Anna Berg, Berlin, by 1931. Paul Lind, Oslo, by 1941; {MUSEUM}, 1950.", 1800, list(range(1933, 1941))),
    (f"Anna Berg, Berlin; {MUSEUM}, 1950.", 1800, list(range(1933, 1946))),
    (f"Anna Berg, Berlin; {MUSEUM}, 1932.", 1800, []),
    (f"Anna Berg, Berlin; {MUSEUM}, 1950.", 1946, []),
    (f"Anna Berg, Berlin; {MUSEUM}, 1950.", 1944, [1944, 1945]),
    (f"Anna Berg (died 1930), Berlin; by descent to her son; {MUSEUM}, 1950.", 1800, []),
    (f"Anna Berg, Berlin, by the late 1930s; {MUSEUM}, 1950.", 1800, list(range(1933, 1939))),
])
def test_war_gap(text, made, gap):
    assert check(text, made).gap == gap


def test_a_loan_does_not_prove_ownership():
    assert check(f"On loan to the Art Institute from 1930; {MUSEUM}, 1950.", 1800).gap


def test_continental_europe_comes_first():
    level = lambda place: check(f"Anna Berg, {place}; {MUSEUM}, 1950.", 1800).flags[0].level
    assert level("Vienna") == "first" and level("Boston") == "later"


# 4. Ancient works
@pytest.mark.parametrize("year,made,marked", [(1970, 200, False), (1971, 200, True), (1971, 1500, False)])
def test_after_1970(year, made, marked):
    assert ("after 1970" in kinds(f"Anna Berg, Basel; {MUSEUM}, {year}.", made)) is marked


# 5. The user's own names, all made up here
LIST = [{"name": "Tomasz Quillfeather", "note": "See file 12.", "link": "https://example.org/12"}]


@pytest.mark.parametrize("name,found", [("TOMASZ QUILLFEATHER", True), ("Tomasz  Quillfeather", True), ("Tom\u00e1sz Quillfeather", True), ("Quillfeather Gallery", False), ("Ida Quillfeather", False), ("Tomasz Quillfeathers", False)])
def test_names(name, found):
    flags = check(f"{name}, London, by 1920; {MUSEUM}, 1950.", 1800, LIST).flags
    hits = [f.says for f in flags if f.kind == "name"]
    assert bool(hits) is found
    assert not hits or ("See file 12." in hits[0] and "https://example.org/12" in hits[0] and "another person" in hits[0])


def test_no_names_are_marked_unless_the_user_gives_a_list(tmp_path, capsys):
    text = f"Tomasz Quillfeather, London, by 1920; {MUSEUM}, 1950."
    assert "name" not in kinds(text)
    assert not list((ROOT / "src").rglob("*.json"))
    (tmp_path / "n.json").write_text(json.dumps(LIST))
    assert cli.main(["read", text]) == 0 and "your list" not in capsys.readouterr().out
    assert cli.main(["read", text, "--names", str(tmp_path / "n.json")]) == 0 and "your list" in capsys.readouterr().out
    (tmp_path / "in.csv").write_text(f'id,made,text\n1,1800,"{text}"\n')
    assert cli.main(["list", str(tmp_path / "in.csv"), "--out", str(tmp_path / "o.csv"), "--names", str(tmp_path / "n.json")]) == 0
    assert "See file 12." in (tmp_path / "o.csv").read_text()


@pytest.mark.parametrize("bad", ["{", "{}", "[1]", '[{"name": "Tomasz Quillfeather"}]', '[{"name": "Quillfeather", "note": "x", "link": "y"}]', '[{"name": "\u674e", "note": "x", "link": "y"}]'])
def test_a_bad_names_file_is_refused(bad, tmp_path, capsys):
    (tmp_path / "n.json").write_text(bad)
    with pytest.raises(ValueError):
        load_names(tmp_path / "n.json")
    assert cli.main(["read", "Anna Berg", "--names", str(tmp_path / "n.json")]) == 2
    assert cli.main(["read", "Anna Berg", "--names", str(tmp_path / "none.json")]) == 2


# 6. Wording
def test_nothing_is_called_stolen(capsys, monkeypatch, tmp_path):
    says = " ".join(f.says for x in json.loads((ROOT / "study" / "labels.json").read_text()) for f in check(x["text"], x["made"]).flags)
    assert says and not re.search(r"stolen|looted|theft|illegal|suspicious", says, re.I)


# 7. Scores and demo
def test_scores_on_the_hand_labels_match_the_results_file():
    labels = json.loads((ROOT / "study" / "labels.json").read_text())
    assert on_labels(labels) == json.loads((ROOT / "study" / "results.json").read_text())["labels"]


def test_pairing_keeps_order_and_needs_the_year():
    assert pair([("Anna Berg", 1912), ("Paul Lind", None)], [["Berg", 1912], ["Lind", 1931]]) == (2, 1)
    assert pair([("Lind", 1), ("Berg", 2)], [["Berg", 2], ["Lind", 1]]) == (1, 1)
    assert simple_gap("Berg, 1920; museum, 1950") and not simple_gap("Berg, 1938; museum, 1950")


def test_demo_is_offline_and_self_contained(tmp_path, monkeypatch, capsys):
    for name in ("examples", "study"):
        (tmp_path / name).symlink_to(ROOT / name)
    monkeypatch.chdir(tmp_path)
    assert cli.main(["demo"]) == 0
    page = (tmp_path / "demo" / "index.html").read_text()
    assert "__DATA__" not in page and "<link" not in page and "src=" not in page


def test_list_puts_the_urgent_ones_first(tmp_path, capsys):
    (tmp_path / "in.csv").write_text(f'id,made,text\n1,1800,"Anna Berg, Boston; {MUSEUM}, 1950."\n2,1800,"Anna Berg, Vienna; {MUSEUM}, 1950."\n3,,\n')
    assert cli.main(["list", str(tmp_path / "in.csv"), "--out", str(tmp_path / "o.csv")]) == 0
    assert (tmp_path / "o.csv").read_text().splitlines()[1].startswith("2,first")
    (tmp_path / "bad.csv").write_text("a,b\n1,2\n")
    assert cli.main(["list", str(tmp_path / "bad.csv"), "--out", str(tmp_path / "x.csv")]) == 2
