"""Optional local retrieval and formatting check of the public undergraduate advising sheets."""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from ...model import read_json
from ...verify import require


INDEX = "https://smtd.umich.edu/silent-advisors-browse-undergraduate/"
CATALOG = Path(__file__).with_name("advisors.json")
DOC = re.compile(r"https://docs\.google\.com/document/d/([a-zA-Z0-9_-]+)/edit(?:\?[^#]*)?")
WORD = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def retrieve(link, fmt="txt"):
    require(fmt in ("txt", "docx"), "unsupported projection")
    match = DOC.fullmatch(link["doc"])
    require(match and link["site"].startswith("https://smtd.umich.edu/links-documents/"), "public advising source")
    # No credentials, personal workspace, login or durable download tokens.
    url = "https://docs.google.com/document/d/"+match[1]+"/export?format="+fmt
    with urlopen(url, timeout=26) as fp:
        mime = "text/plain" if fmt == "txt" else WORD
        require(fp.headers.get_content_type() == mime and fp.status == 200, "unexpected content type")
        require(urlparse(fp.url).hostname == "docs.google.com" or
                urlparse(fp.url).hostname.endswith(".googleusercontent.com"), "unexpected redirect")
        raw = fp.read(300000)
    require(500 < len(raw) < 300000, "unexpected size")
    if fmt == "txt":
        text = raw.decode("utf-8-sig")
        require("2026" in text and "2027" in text and "credit" in text.lower(), "entry cohort")
    return raw


def bold_projection(path, rows):
    """Acting only. Compare every schedule paragraph against the same plain-text layout."""
    with ZipFile(path) as src:
        require(src.getinfo("word/document.xml").file_size < 1500000, "Word content size")
        root = ET.fromstring(src.read("word/document.xml"))
    para = []
    for idx, p in enumerate(root.iter(W+"p"), 1):
        runs = []
        for r in p.iter(W+"r"):
            t = "".join(element.text or "" for element in r.iter(W+"t"))
            if t.strip():
                b = r.find(W+"rPr/"+W+"b")
                runs.append((t, b is not None and b.get(W+"val") not in ("0", "off", "false")))
            elif t and runs:
                runs[-1] = (runs[-1][0]+t, runs[-1][1])
        if runs:
            s = " ".join("".join(text for text, flag in runs).split())
            if s.startswith("FIRST YEAR FALL TERM") or para:
                para.append((s, idx, runs[0][1]))
    require([x[0] for x in para] == [x.lstrip("* ") for n, x in rows], "Acting document versions differ")
    return {n: idx for (n, text), (_, idx, bold) in zip(rows, para) if bold and text.startswith("*")}


def acquire(links, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for key, info in links.items():
        require(re.fullmatch(r"t\d{3}", key), "unrecognized source label")
        path = folder / (key+".txt")
        if path.exists() or not info.get("doc"):
            continue
        try:
            data = retrieve(info)
            path.write_bytes(data)
            print(key, len(data), flush=True)
        except HTTPError as ex:
            print(key, "HTTP", ex.code, flush=True)
        except (TimeoutError, OSError, ValueError) as ex:
            print(key, type(ex).__name__, flush=True)
        sleep(1)
    if not (folder / "t234.docx").exists():
        (folder / "t234.docx").write_bytes(retrieve(links["t234"], "docx"))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--raw", type=Path, required=True)
    acquire(read_json(CATALOG), args.parse_args().raw)
