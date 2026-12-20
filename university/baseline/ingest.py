"""Independently check a historical local capture. No network unless --download."""
import argparse
import tempfile
import urllib.request
from pathlib import Path

from . import parsers
from .replay import normalize, payload, read, write

CAPTURES = {
    "15/CS": "cornCS", "15/ECON": "cornECON", "15/MATH": "cornMATH", "15/BIOMG": "cornBIO",
    "39/CS": "uiucAll", "39/ECON": "uiucEcon", "39/MATH": "uiucMath", "39/MCB": "uiucBIO",
    "32/CSCI-UA": "nyCS", "41/MTH": "wfu"
}


def fetch(directory):
    from lxml import html
    for key, url in read("sources.json")["urls"].items():
        req = urllib.request.Request(url, headers={"User-Agent": "AcademicScheduleResearch/1.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            raw = r.read(14_000_001)
        if len(raw) > 14_000_000:
            raise ValueError("Input too large")
        if key.startswith("39/"):
            text = raw.decode("utf8")
        else:
            doc = html.fromstring(raw)
            for node in doc.xpath("//script|//style|//footer|//nav|//noscript|//header"):
                node.drop_tree()
            for node in doc.xpath("//tr|//li|//div|//h1|//h2|//h3|//h4|//p|//br"):
                node.tail = "\n" + (node.tail or "")
            for node in doc.xpath("//th|//td"):
                node.tail = " | " + (node.tail or "")
            text = "\n".join(" ".join(t.split()) for t in doc.text_content().splitlines() if t.strip())
        (directory / (CAPTURES[key]+".txt")).write_text(text, encoding="utf8")


def parse(directory):
    records = []
    for key, name in CAPTURES.items():
        if key.startswith(("15/", "39/")):
            fn = parsers.cornell if key.startswith("15/") else parsers.illinois
            records.extend(fn((directory / (name+".txt")).read_text("utf8"), read("sources.json")["urls"][key]))
    records.extend(parsers.nyu(directory))
    records.extend(parsers.wake(directory))
    return normalize(records)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download", action="store_true")
    mode.add_argument("--captures", type=Path)
    cli.add_argument("--out", type=Path, default=Path("output/review-new-meetings.json"))
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        if args.download:
            fetch(Path(folder))
        records = parse(args.captures or Path(folder))
    if records != payload()["detail"]:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        if args.out.exists():
            cli.error("Choose a fresh --out to preserve the prior comparison")
        write(args.out, records)
        cli.error("Source drift: review new records separately. Historical snapshot unchanged.")
    print(len(records), "meeting rows identical to archived normalized facts")
