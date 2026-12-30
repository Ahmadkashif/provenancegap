# provenancegap

Museums must know who held a work between 1933 and 1945, and whether an ancient object was documented before 1970, but the answer sits in thousands of free-text ownership notes. provenancegap reads each note into a dated chain of holders and marks what a person should look up first.

It never says that a work was stolen. A missing year is a question, not a finding.

![The demo page](demo/screenshot.png)

## Quick start

```sh
uv run provenancegap demo      # offline, under a second, writes demo/index.html
uv run provenancegap read "Anna Berg, Vienna, by 1931. Paul Lind, Oslo, by 1941; sold to the museum, 1950" --made 1890
uv run provenancegap list my-works.csv --out to-check.csv      # columns: id, made, text
uv run provenancegap read "..." --names my-names.json          # optional, also works with list
```

## How it works

1. **Split.** In the usual museum style, a semicolon means that the work passed straight to the next holder, and a full stop means that the link is not known. Full stops in names, titles and bracket notes are skipped.
2. **Read.** Each piece gives a holder, places, dates and how the work came to them. "By 1931", "from 1920 to 1938" and "1916/17" are read as what they prove. Life dates and lot numbers are not taken for ownership dates.
3. **Check.** Three things are marked:
   - A year from 1933 to 1945 that no linked, dated run of holders covers. It comes first in the list if an earlier holder is placed in continental Europe.
   - A work made before the year 1000 with no dated fact before 1971.
   - A text that itself mentions a seizure or a return.

You can also pass your own list of names to look for. This is off by default, and no list comes with the tool. The file is JSON, and every entry needs a full name, a note and a link:

```json
[{"name": "Tomasz Quillfeather", "note": "See file 12.", "link": "https://example.org/12"}]
```

The war-years check follows the American Alliance of Museums' guidelines, which ask museums to identify works "created before 1946 and acquired by the museum after 1932, that underwent a change of ownership between 1932 and 1946, and that were or might reasonably be thought to have been in continental Europe between those dates". The 1970 check follows the date used in the Association of Art Museum Directors' guidelines, after the 1970 UNESCO Convention.

The tool is rules only. There is no language model and no API key.

## Measured results

**Labelled texts.** 50 texts from the Art Institute of Chicago, with 192 holders, were kept apart while the rules were written. They were labelled before the first run on them.

| | provenancegap | Simple method |
|---|---|---|
| Holders with the right name and year, F1 | **0.93** | 0.76 (split at each stop and semicolon) |
| Right about missing war years | **49 of 50** | 38 of 50 (search for a year from 1933 to 1945) |
| Right about ancient works after 1970 | **50 of 50** (6 cases) | 47 of 50 |

**Planted problems.** One date in a real text is moved, so the right answer is known.

| | provenancegap | Search for years |
|---|---|---|
| War-year gaps found | 21 of 22 | 15 of 22 |
| False alarms on the same texts before the change | 1 | 15 |
| Ancient works moved past 1970, found | 6 of 6 | 2 of 6 |

**Whole collection.** Of 36,185 works with an ownership text, 15,741 have no dated holder for some of 1933 to 1945. That is far too many to be a warning. 2,010 of them also place an earlier holder in continental Europe, which gives a researcher a place to start.

To repeat the study: `python -I scripts/fetch_data.py` (126 MB), then `uv run provenancegap study` (about 15 seconds).

## Limits

- **The labels have one reader.** The AI coding assistant that wrote the rules also labelled the 50 texts. No provenance researcher has checked them.
- The numbers of planted cases are small, because few texts are simple enough to edit safely.
- Everything was built and tested on one museum's texts. Other museums use other styles, and some use a full stop between all holders.
- Known reading errors: "his son, Geoffrey Hardy" is read as "his son", some initials such as "Ch." split a name, and a sale by a named seller can hide the seller.
- The place check is a list of countries and cities, so a small town alone is missed.
- A match with your own list of names may be a different person with the same name. The option was tested only with made-up names, so there is no accuracy figure for it. It misses other spellings and initials.
- "Ancient" means made before the year 1000. Later archaeological works are not checked against 1970.
- This is not legal advice.

## Data sources

Ownership texts from the Art Institute of Chicago's public data, CC0. Details and the official pages behind the checks are in [DATA_LICENSES.md](DATA_LICENSES.md).
