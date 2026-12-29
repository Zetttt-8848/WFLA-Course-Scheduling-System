"""Optional strict replay of locally held publisher documents. No downloads or writes."""
from __future__ import annotations

from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import unicodedata

from ...verify import require
from . import records


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).replace("–", "-").split())


def expect(text, *values):
    for value in values:
        require(normalize(value) in text, "publisher text differs at " + value[:50])


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.content = []

    def handle_data(self, data):
        self.content.append(data)


def check_files(source, refs):
    """Reject changed bytes, wrong files and incomplete evidence before extracting text."""
    if source.is_dir():
        paths = {key: source / (key + "." + r["media"]) for key, r in refs.items()}
        paths.update({key: source / (key + ".meta") for key in ("emory_bs", "emory_alt")})
    else:
        mapping = json.loads(source.read_text(encoding="utf-8"))
        paths = {k: source.parent / v for k, v in mapping.items()}
    require(paths.keys() == refs.keys() | {"emory_bs", "emory_alt"}, "exact source set required")
    for key, ref in refs.items():
        path = paths[key]
        require(path.is_file() and path.stat().st_size == ref["size"], "missing or changed " + key)
        require(sha256(path.read_bytes()).hexdigest() == ref["sha256"], "different bytes " + key)
    return paths


def emory(items, paths, programs):
    pid, = [pid for pid in items if pid.startswith("emory.edu/")]
    detail = items[pid]["comparison"]
    for key, target in (("emory_bs", pid), ("emory_alt", detail["other_id"])):
        receipt = json.loads(paths[key].read_text(encoding="utf-8"))
        require(receipt["url"] == programs[target]["url"] and
                receipt["status"] == detail["first_status"] == 301 and
                receipt["location"] == detail["first_location"] and
                receipt["when"] == records.CHECKED, "HTTP receipt mismatch")
    parser = Text()
    parser.feed(paths["emory_rollins"].read_text(encoding="utf-8"))
    expect(normalize(" ".join(parser.content)), "BS/MPH in Environmental Sciences and Environmental Health",
           "six credits of EH coursework", "spring of their sophomore or junior year",
           "matriculate into Rollins in their fifth year")


def check_grid(words, x, y, columns):
    """Independently locate each selected code inside its printed year/season column."""
    for target, left, right, top, bottom in columns:
        hits = [word for word in words if left <= word[0] < right and top <= word[1] < bottom
                and word[4].rstrip(",") == target]
        require(len(hits) == 1, "ambiguous or missing grid item " + target)
    for i, heading in enumerate(x):
        expect(" ".join(w[4] for w in words if y - 2 <= w[1] <= y + 2 and
                        heading - 2 <= w[0] < heading + 40), "Spring" if i % 2 else "Fall")


def cmu(pages, words, accepted):
    dt = pages["cmu25degrees"][2]
    expect(dt, "B.A. in Applied Multilingual Studies", "B.A. in Social and Political History",
           "B.S. in Social and Political History")
    current = " ".join(pages["cmu26degrees"].values())
    expect(current, "History, B.A.", "Languages and Cultures, B.A.")
    require(not any(t in current for t in ("Applied Multilingual Studies", "Social and Political History",
                                            "Social & Political History", "Mathematical and Statistical Sciences")),
            "recheck current degree titles")
    expect(pages["cmu08"][1], "2008-2010")
    first = pages["cmu08"][101].split("Major in Psychology & Biological Sciences")[0]
    expect(first, "The Major in Mathematical and Statistical Sciences (B.S.)",
           "admission to both colleges", "Mathematical Sciences: 85 Units",
           "Probability and Statistics: 36 Units", "Data Analysis: 27 Units",
           "Statistics and Data Analysis Electives: 18 Units", "103-107 Units", "reach 360 Units",
           "21-325 Probability is preferred")
    rules, table = first.split("Sample Course Sequence:", maxsplit=1)
    labels = re.findall(r"(Freshman|Sophomore|Junior|Senior) Year: (Fall|Spring)", table)
    require(labels == [(year, term) for year in ("Freshman", "Sophomore", "Junior", "Senior")
                       for term in ("Fall", "Spring")], "archival semester order")
    cells = re.split(r"(?:Freshman|Sophomore|Junior|Senior) Year: (?:Fall|Spring)", table)[1:]
    for cell, code in zip(cells, accepted["cmu08"]["plan"]["terms"], strict=True):
        expect(normalize(cell), code)
        expect(rules, code)
    hist = pages["cmu25history"]
    expect(hist[2], "primary major in Social & Political History", "B.A. or B.S.", "Curriculum (93 units)",
           "“C” or better", "Required General Education Course (9 units)", "Courses (21 units)",
           "18 units", "Elective Courses (45 units)", *accepted["cmu25history"]["codes"])
    expect(hist[3], "Social & Political History Major", "Sample Curriculum", "up to 27 units")
    expect(hist[4], "internship credits do not count", "45 of the required 93 units")
    hist_words = words["cmu25history", 3]
    check_grid(hist_words, (335, 396, 456, 517), 100,
               [("First-Year", 332, 392, 85, 95), ("Second-Year", 452, 515, 85, 95),
                ("79-145", 332, 394, 109, 215)])
    check_grid(hist_words, (335, 396, 456, 517), 243,
               [("Third-Year", 332, 392, 225, 240), ("Fourth-Year", 452, 515, 225, 240),
                ("79-200", 332, 394, 250, 325), ("79-420", 453, 515, 250, 325)])
    ams = pages["cmu25ams"]
    expect(ams[1], "Major in Applied Multilingual Studies (108-114 units)", "placement credit",
           "double count four courses", "4 courses, 36-42 units", "3 courses, 27 units",
           *accepted["cmu25ams"]["codes"])
    expect(ams[2], "5 courses, 45 units", "with advisor approval", "Sample Curriculum")
    check_grid(words["cmu25ams", 2], (38, 99, 160, 220), 601,
               [("Third-Year", 35, 96, 585, 595), ("Fourth-Year", 155, 215, 585, 595),
                ("82-283", 35, 96, 607, 685), ("82-580", 218, 277, 607, 685)])


def penn(pages, record):
    body = " ".join(pages["penn"].values())
    curriculum, schedule = body.split("Sample Plan of Study", maxsplit=1)
    expect(curriculum, "Middle Eastern Languages & Cultures, BA: Hebrew and Judaic Studies",
           "Fall of 2026 and later", "placement test required", "6 course units", "Free Electives 20",
           "Total Course Units 34", "no more than one course", "3.0 and a GPA of 3.5",
           *record["codes"], *record["rules"]["attributes"], *record["rules"]["optional_honors"]["codes"])
    expect(schedule, "2026-27 Catalog", "Total Course Units 34.00")
    pairs = re.findall(r"(Fall|Spring) Courses ([0-9.]+) Course Units ([0-9.]+)", schedule)
    require([term for term, _, _ in pairs] == ["Fall", "Spring"] * 4 and
            [float(a) for _, a, _ in pairs] == [float(b) for _, _, b in pairs] == record["plan"]["terms"]
            and re.findall(r"(First|Second|Third|Fourth) Year", schedule) == ["First", "Second", "Third", "Fourth"],
            "load-only semester mismatch")


def compare(pages, links, programs, items):
    expect(" ".join(pages["cornell"].values()), "Business Analytics (BANA-MS)", "16-month",
           "Master of Science in Business Analytics", "26.5 credits of online", "3.5 credits of residential")
    directory = pages["ilIndex"]
    expect(directory[1], "Agricultural & Biological Engineering Sciences ACES BS")
    expect(directory[2], "Art & Design FAA BFA")
    expect(directory[13], "Sustainable Design FAA BS", "BS-MFA")
    expect(directory[14], "Urban Planning FAA BA", "BS + MFA")
    for pid in items:
        if pid.startswith("illinois.edu/"):
            p = programs[pid]
            expected = {"Urban Planning": {13, 14}, "Art & Design": {2},
                        "Agricultural & Biological Engineering Sciences": {1}}[p["name"]]
            require({page for page in directory if p["url"] in links[page]} == expected,
                    "Illinois directory destination drift")
    expect(pages["ilDesign"][1], "Sustainable Design, BS", "Design for Responsible Innovation, MFA")
    expect(pages["ilEngineering"][1], "Engineering, BS and Agricultural & Biological Engineering, BSAG",
           "Five Year Academic Program")
    expect(pages["ilArt"][1], "Art Undeclared", "December 1", "art & art history, art education,",
           "graphic design, industrial design, and studio art")


def verify(source):
    """Replay the archived observations. A changed document requires renewed review."""
    items = records.verify()
    _, refs = records.read()
    _, programs = records.directory()
    paths = check_files(Path(source), refs)
    emory(items, paths, programs)
    import pymupdf
    pages, words, links = {}, {}, {}
    for key, ref in refs.items():
        if ref["media"] != "pdf":
            continue
        pages[key] = {}
        with pymupdf.open(paths[key]) as doc:
            for index in ref["pages"]:
                page = doc[index - 1]
                pages[key][index] = normalize(page.get_text())
                if (key, index) in {("cmu25history", 3), ("cmu25ams", 2)}:
                    words[key, index] = page.get_text("words")
                if key == "ilIndex":
                    links[index] = {v.get("uri", "").replace("http://", "https://", 1)
                                    for v in page.get_links()}
    accepted = {r["primary"]: r for r in items.values() if r["primary"]}
    cmu(pages, words, accepted)
    penn(pages, accepted["penn"])
    compare(pages, links, programs, items)
    return {"publisher_pdfs": len(pages), "publisher_html": 1, "redirect_receipts": 2,
            "checked_pdf_pages": sum(map(len, pages.values())), "strict": True}
