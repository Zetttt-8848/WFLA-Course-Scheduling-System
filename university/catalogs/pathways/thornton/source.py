"""Collect the last available curriculum column under each public undergraduate music table."""
from __future__ import annotations

import argparse
import re
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen

from ...model import digest
from ...verify import require

INDEX = "https://music.usc.edu/students/requirement-lists-courses-plans/"
ROOT = "https://music.usc.edu/wp-content/uploads/"
WIND = ("Performance (Flute), (Oboe), (Clarinet), (Bassoon), (Saxophone), (French Horn), (Trumpet), "
        "(Trombone), (Tuba) or (Percussion) (BM)")
STRINGS = "Performance (Violin), (Viola), (Violoncello), (Double Bass) or (Harp) (BM)"
SECTION_IDS = {
    "Choral & Sacred Music": "Choral Music (BM)",
    "Classical Guitar": "Performance (Classical Guitar) (BM)",
    "Composition": "Composition (BM)",
    "Jazz Studies": "Jazz Studies (BM)",
    "Music Industry": "Music Industry (BS)",
    "Music Production": "Music Production (BM)",
    "Organ": "Performance (Organ) (BM)",
    "Piano": "Performance (Piano) (BM)",
    "Popular Music": "Performance (Popular Music) (BM)",
    "Strings": STRINGS,
    "Vocal Arts": "Performance (Vocal Arts) (BM)",
    "Winds & Percussion": WIND,
}


def _text(e):
    return " ".join(e.text_content().split())


def index(folder):
    from lxml import html
    raw = (folder / "req.html").read_bytes()
    dom = html.fromstring(raw, parser=html.HTMLParser(encoding="utf-8"))
    links, sections = [], set()
    for table in dom.xpath("//table"):
        title = table.getprevious()
        while title is not None and not _text(title):
            title = title.getprevious()
        if title is None or "Bachelor" not in _text(title):
            continue
        group = _text(table.xpath("preceding::h3[1]")[0])
        require(group in SECTION_IDS, "unknown section")
        sections.add(group)
        for row in table.xpath(".//tr"):
            cells = row.xpath("./td")
            if not cells:
                continue
            kind, label = _text(cells[0]), _text(cells[-1])
            require(kind in ("Requirements List", "Four-Year Plan", "Four-Year Plan (Songwriting Emphasis)"),
                    "unknown undergraduate row")
            anchor, = cells[-1].xpath(".//a[@href]")
            href = urljoin(INDEX, anchor.get("href"))
            require(re.fullmatch(re.escape(ROOT)+r"\d{4}/\d{2}/(?:BM|BS)-[\w.-]+\.pdf", href), "review link")
            require(label == ("2025/26" if group == "Organ" else "2026/27"), "review latest edition")
            links.append({"group": group, "index_title": _text(title), "table_line": table.sourceline,
                          "anchor_line": anchor.sourceline, "kind": "requirements" if kind == "Requirements List" else "plan",
                          "songwriting": "Songwriting" in kind, "index_edition": label,
                          "filename": href.split("/")[-1], "url": href})
    require(sections == set(SECTION_IDS), "review omitted degree areas")
    return {"url": INDEX, "source_sha256": digest(raw), "items": links}


def _save(url, target):
    with urlopen(url, timeout=90) as response:
        require(response.geturl() == url, "review redirect")
        raw = response.read(4_500_001)
    require(len(raw) < 4_500_001, "file size review")
    if target.suffix == ".pdf":
        require(raw.startswith(b"%PDF"), "expected PDF")
    target.write_bytes(raw)


def fetch(folder):
    require(not folder.exists(), "fresh folder required")
    folder.mkdir(parents=True)
    _save(INDEX, folder / "req.html")
    for url in sorted({i["url"] for i in index(folder)["items"]}):
        time.sleep(1)
        _save(url, folder / url.split("/")[-1])


def pdf_data(path):
    """Return positioned spans and page metadata. Skip images entirely and keep font identity locally."""
    import pymupdf
    raw = path.read_bytes()
    with pymupdf.open(stream=raw, filetype="pdf") as document:
        require(len(document) == 1, "review added pages")
        page = document[0]
        spans = []
        for b in page.get_text("dict", flags=pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES)["blocks"]:
            for line in b.get("lines", []):
                for obj in line["spans"]:
                    s = " ".join(obj["text"].split())
                    if s:
                        x, y = obj["origin"]
                        spans.append((round(x), round(y), s, obj["font"]))
    title, = [t for x, y, t, f in spans if t.startswith("Bachelor of ")]
    year, = [int(t[:4]) for x, y, t, f in spans if re.fullmatch(r"\d{4} Catalogue Year", t)]
    return spans, {"title": title, "catalogue_year": year, "source_sha256": digest(raw)}


def sources(folder):
    data = index(folder)
    by_file, extracted = {}, {}
    for ref in data["items"]:
        name = ref["filename"]
        if name in by_file:
            existing = by_file[name]
            require(all(existing[k] == ref[k] for k in ("group", "kind", "index_edition", "url", "songwriting")),
                    "ambiguous file")
            continue
        spans, facts = pdf_data(folder / name)
        require(facts["catalogue_year"] == int(ref["index_edition"][:4]), "catalogue edition")
        require(facts["title"].startswith("Bachelor of Science" if name.startswith("BS-") else "Bachelor of Music"),
                "verify degree from PDF title")
        by_file[name] = {**facts, **{k: ref[k] for k in ("url", "kind", "group", "songwriting", "index_edition")},
                         "name": SECTION_IDS[ref["group"]]}
        extracted[name] = spans
    data["documents"] = by_file
    return data, extracted


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fetch", type=Path, required=True)
    path = cli.parse_args().fetch
    fetch(path)
    print(len(sources(path)[1]))
