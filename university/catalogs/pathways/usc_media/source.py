"""Optional PDF checks of reviewed official example grids. No PDFs are included in the release."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
from urllib.parse import unquote, urljoin
from urllib.request import urlopen
from time import sleep

from ...model import digest
from ...verify import require
from . import grid


MENU = "https://annenberg.usc.edu/current-students/advisement-and-academic-services/usc-students-applying-annenberg"
ANN = "https://annenberg.usc.edu/sites/default/files/"
CINEMA = "https://cinema.usc.edu/production/"
URLS = {
    "ba": CINEMA+"sample_two_year_plan_ba_production.pdf",
    "bfa": CINEMA+"sample_four_year_plan_bfa_production.pdf",
    "comm": ANN+"2025/08/26/2021%20COMM%204-Year%20Course%20Plan.pdf",
    "comm15": ANN+"COMM_FourYear_Sequencing_Chart_beginning_Fall.pdf",
    "comm2": ANN+"2025/08/26/2021%20COMM%202-Year%20Course%20Plan.pdf",
    "commold": ANN+"Communication_FourYear_Sequencing_prior.pdf",
    "jour": ANN+"JOUR%204%20Year%20Course%20Grid%20with%20Course%20Descriptions%20-%20Fall%202023.pdf",
    "jour15": ANN+"JOUR_FourYear_Sequencing_Chart_beginning_fall.pdf",
    "jour16": ANN+"JOUR_FourYear_Course_Plan_for_20163_Students_fall_later.pdf",
    "jour2": ANN+"JOUR%202%20Year%20Sequencing.pdf",
    "jour26": ANN+"JOUR%204%20Year%20Sequencing.pdf",
    "pra": ANN+"2025/08/26/PRA%204%20Year%20Sequencing.pdf",
    "pra15": ANN+"PREL_FourYear_Sequencing_Chart_beginning_fall.pdf",
    "pra2": ANN+"PRA%202%20Year%20Sequencing.pdf",
    "pra26": ANN+"PRA%20%204%20Year%20Sequencing.pdf",
    "praold": ANN+"PREL_FourYear_Sequencing_Chart_prior.pdf",
}
PROGRAMS = {
    "ba": "Cinematic Arts, Film and Television Production (BA)*",
    "bfa": "Cinematic Arts, Film and Television Production (BFA)",
    "comm": "Communication (BA)*",
    "jour": "Journalism (BA)*",
    "pra": "Public Relations and Advertising (BA)*",
}
EDITION = {
    "pra26": ("fall_2026_or_later", "2026-05"),
    "pra2": ("fall_2026_or_later", "2026-05"),
    "pra": ("fall_2025_or_later", "2025-07"),
    "pra15": ("fall_2015", None),
    "praold": (None, None),
    "comm": ("fall_2021_or_later", "2025-07"),
    "comm2": ("fall_2021_or_later", "2025-07"),
    "comm15": ("fall_2015_or_spring_2016", None),
    "commold": (None, None),
    "jour26": ("fall_2026_or_later", "2026-05"),
    "jour2": ("fall_2026_or_later", "2026-05"),
    "jour": ("fall_2023_or_later", "2023-05"),
    "jour16": ("fall_2016", None),
    "jour15": ("fall_2015_or_spring_2016", None),
    "bfa": ("effective_fall_2013", None),
    "ba": ("effective_fall_2013", None),
}
CURRENT = {"comm", "comm2", "jour26", "jour2", "pra26", "pra2"}
DIRECT = {"ba", "bfa", "jour", "pra"}


def family(key):
    return next(name for name in PROGRAMS if key.startswith(name))


def acquire(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for filename, url in [("intro.html", MENU)]+[(k+".pdf", u) for k, u in URLS.items()]:
        target = folder / filename
        if target.exists():
            continue
        with urlopen(url, timeout=45) as response:
            raw = response.read(5_000_000)
        require(0 < len(raw) < 5_000_000, "missing or oversized file")
        require(filename == "intro.html" or raw.startswith(b"%PDF"), "not a PDF")
        target.write_bytes(raw)
        sleep(1)


def menu(raw):
    from lxml import html
    lookup = {unquote(u): k for k, u in URLS.items()}
    refs = []
    for anchor in html.fromstring(raw).xpath('//a[@href]'):
        url = unquote(urljoin(MENU, anchor.get("href")))
        label = " ".join(anchor.text_content().split()).lower()
        if url not in lookup:
            require("students beginning" not in label, "new advising link requires review")
            continue
        require(label.startswith("students beginning "), "index label")
        refs.append({"key": lookup[url], "cohort": label.removeprefix("students beginning ").replace(" ", "_"),
                     "link": len(refs)+1})
    require(len(refs) == 13 and set(lookup.values())-set(x["key"] for x in refs) == DIRECT, "menu coverage")
    return refs


def columns(page, key):
    # Match the row of consecutive seasonal labels, then use column midpoints.
    words = page.get_text("words")
    if page.rotation:
        import pymupdf
        words = [(*tuple(pymupdf.Rect(*w[:4]) * page.rotation_matrix), *w[4:]) for w in words]
    n = len(grid.GRIDS[key])
    candidates = [w for w in words if w[4].lower() in {"fall", "spring"}]
    for word in candidates:
        y = word[1]
        centers = sorted(((w[0]+w[2])/2, w[4].lower()) for w in candidates if abs(w[1]-y) < 2)
        if [w[1] for w in centers] == ["fall", "spring"]*(n//2):
            break
    else:
        raise ValueError(f"no term header: {key}")
    stop = min((w[1] for w in words if w[1] > y and w[4].lower().strip(":") in
                {"legend", "*this", "this", "created"}), default=page.rect.height)
    found = [Counter() for _ in range(n)]
    for x1, top, x2, _, token, *_ in words:
        if not y+3 < top < stop:
            continue
        j = min(range(n), key=lambda i: abs(centers[i][0]-(x1+x2)/2))
        for code in re.findall(r"(?<!\d)\d{3}(?:[AB])?(?!\d)", token):
            found[j][code] += 1
    return found


def check_pdf(raw, key):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as book:
        page = book[0]
        text = re.sub(r"\s+", " ", page.get_text())
        if key in grid.SCA:
            require("Fall 2013" in text and "128" in text, "historical degree")
            found = Counter(re.findall(r"(?<!\d)\d{3}(?!\d)", text))
            requested = Counter(c.split()[-1] for t in grid.terms(key) for i in t["items"] for c in i["codes"])
            require(not requested-found, f"cinema course drift {key} {requested-found}")
            checked = sum(requested.values())
        else:
            observed = columns(page, key)
            checked = 0
            for term, actual in zip(grid.terms(key), observed, strict=True):
                expected = Counter(c.split()[-1] for item in term["items"] for c in item["codes"])
                require(not expected-actual, f"{key} column {term['ordinal']} missing {expected-actual}")
                checked += sum(expected.values())
        return {"key": key, "url": URLS[key], "sha256": digest(raw), "pages": len(book),
                "checked_code_mentions": checked, "grid_locator": "page_1",
                "check_scope": "course_numbers_by_page" if key in grid.SCA else "course_numbers_by_column"}


def sources(folder):
    raw = (Path(folder) / "intro.html").read_bytes()
    refs = menu(raw)
    pages = [check_pdf((Path(folder) / f"{k}.pdf").read_bytes(), k) for k in sorted(URLS)]
    return {"index_url": MENU, "index_sha256": digest(raw), "links": refs, "items": pages}
