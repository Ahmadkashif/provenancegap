"""Downloads the Art Institute of Chicago's public data dump and keeps the works that have an ownership text.

Run: python -I scripts/fetch_data.py   (126 MB, then about 2 minutes to read)
"""
import json
import tarfile
import urllib.request
from pathlib import Path

URL = "https://artic-api-data.s3.amazonaws.com/artic-api-data.tar.bz2"
KEEP = ("id", "title", "date_end", "date_display", "place_of_origin", "department_title", "artist_display", "provenance_text")


def main() -> None:
    folder = Path("data")
    folder.mkdir(exist_ok=True)
    archive = folder / "artic-api-data.tar.bz2"
    if not archive.exists():
        part = archive.with_suffix(".part")
        request = urllib.request.Request(URL, headers={"User-Agent": "public-data-fetch"})
        with urllib.request.urlopen(request, timeout=60) as reply, part.open("wb") as out:
            while block := reply.read(1 << 20):
                out.write(block)
        part.rename(archive)
    count = 0
    with tarfile.open(archive, "r|bz2") as dump, (folder / "provenance.jsonl").open("w") as out:
        for member in dump:  # read as a stream, nothing is unpacked to disk
            if member.isfile() and "/artworks/" in member.name and member.name.endswith(".json"):
                work = json.loads(dump.extractfile(member).read())
                if work.get("provenance_text"):
                    out.write(json.dumps({k: work.get(k) for k in KEEP}, ensure_ascii=False) + "\n")
                    count += 1
    print(count, "works with an ownership text")


if __name__ == "__main__":
    main()
