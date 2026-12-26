"""Read the eight public SDA undergraduate program pages linked from its index."""
from __future__ import annotations

import argparse
import re
import time
from pathlib import Path
from urllib.request import urlopen

from ...model import digest
from ...verify import require

BASE = "https://dramaticarts.usc.edu/"
INDEX = BASE + "programs/undergraduate/"
BA, VPA = "ba-in-dramatic-arts", "ba-in-visual-performing-arts"
EMPHASES = ["Acting", "Comedy", "Design", "Directing", "Musical Theatre"]
LABELS = {
    BA: "Dramatic Arts (BA)*",
    VPA: "Visual and Performing Arts Studies (BA)*",
    "bfa-in-acting-for-stage-and-screen": "Acting, Stage and Screen (BFA)",
    "bfa-in-musical-theatre": "Musical Theatre (BFA)",
    "bfa-in-sound-design": "Sound Design (BFA)",
    "bfa-in-stage-management": "Stage Management (BFA)",
    "bfa-in-technical-direction": "Technical Direction (BFA)",
    "bfa-in-theatrical-design": "Theatrical Design (BFA)",
}
CORE = ("eight courses in six Core Literacies", "two courses in Global Perspectives",
        "may double-count", "two courses in writing")
PARTNERS = ["School of Dramatic Arts", "School of Dance", "School of Architecture", "School of Cinematic Arts",
            "School of Art and Design", "School of Music", "College of Letters, Arts and Sciences"]
YEAR_LABELS = ("One", "Two", "Three", "Four")


def _norm(s):
    return " ".join(s.split())


def url(slug):
    return INDEX if slug == "index" else BASE + f"programs-archive/{slug}/"


def _document(folder, slug):
    from lxml import html
    raw = (folder / f"{slug}.html").read_bytes()
    parser = html.HTMLParser(encoding="utf-8")
    return html.fromstring(raw, parser=parser), {"slug": slug, "url": url(slug), "source_sha256": digest(raw)}


def index(folder):
    doc, info = _document(folder, "index")
    ids = sorted(set(doc.xpath('//a[contains(@href,"/programs-archive/b")]/@href')))
    require(ids == sorted(url(s) for s in LABELS), "review new or missing undergraduate program page")
    return {**info, "linked": ids}


def fetch(folder):
    require(not folder.exists(), "fresh folder required")
    folder.mkdir(parents=True, exist_ok=False)
    for slug in ("index", *LABELS):
        if slug != "index":
            time.sleep(1)
        with urlopen(url(slug), timeout=30) as answer:
            require(answer.geturl() == url(slug), "review redirect")
            data = answer.read(2_000_001)
        require(len(data) <= 2_000_000, "unexpected page size")
        (folder / f"{slug}.html").write_bytes(data)
        if slug == "index":
            index(folder)


def emphasis_names():
    return [f"Dramatic Arts, {e} Emphasis (BA)*" for e in EMPHASES]


def facts(dom, slug):
    def check(*patterns):
        hits = [row.sourceline for row in dom.xpath("//main//p")
                if all(x in _norm(row.text_content()) for x in patterns)]
        require(len(hits) == 1, f"review {slug} curriculum condition: {patterns!r}")
        return hits[0]

    refs = dom.xpath('//main//a[starts-with(@href,"https://catalogue.usc.edu/preview_program.php?")]')
    links = [r.get("href") for r in refs]
    require(len(links) == (6 if slug == BA else 1) and len(set(links)) == len(links), "catalogue links")
    info = {"catalogue_pointer": links[0], "catalogue_pointer_read": False}
    if slug == VPA:
        return {**info, "joint_program_line": check("Visual & Performing Arts Studies", "jointly", *PARTNERS),
                "partner_labels": PARTNERS,
                "rule_line": check("foreign language", "128 units"), "foreign_language": True, "degree_units": 128,
                "access_line": check("only available to current USC students", "apply to the BA in Dramatic Arts"),
                "current_usc_only": True, "suggested_application_program": LABELS[BA]}
    info["core_line"] = check(*CORE)
    info["core"] = {"courses": 8, "literacies": 6, "global_perspectives": 2,
                    "may_overlap_global_with_literacies": True, "writing": 2}
    info["approval_note_line"] = (None if slug == "bfa-in-technical-direction"
                                  else check("subject to final review and approval"))
    if slug == BA:
        require([_norm(e.text_content()) for e in refs[1:]] == emphasis_names(), "review emphasis order")
        info.update(foreign_language=True, language_line=check("foreign-language requirement"),
                    earliest_emphasis_semester=2, elective_line=check("second semester of their first year", "elect"),
                    emphases=[{"name": title, "catalogue_pointer": r.get("href"), "line": r.sourceline}
                              for title, r in zip(emphasis_names(), refs[1:])],
                    audition={"for": emphasis_names()[-1], "effective": "2026-fall",
                              "line": check("Beginning Fall 2026", "musical theatre emphasis", "audition")})
    return info


def slot(s, order):
    """Normalize only fully printed course IDs, with flags on ranges and ambiguous combinations."""
    found = re.findall(r"\((\d+) units?\)", s)
    require(len(found) <= 1, "several unit values in one row")
    units = int(found[0]) if found else None
    flags, category, span = [], None, None
    if "optional" in s:
        flags.append("optional")
    if "alt years" in s:
        flags.append("alternate_years")
    codes = []
    if s.startswith("THTR 300 – 499"):
        kind, category, span = "range", "THTR", [300, 499]
    elif s.startswith("THTR List A: 405, 406, 476"):
        kind, codes, category = "list_examples", ["THTR 405", "THTR 406", "THTR 476"], "critical_studies_A"
    elif match := re.match(r"^(THTR|MTEC) (\d{3}\w?)/(\d{3}\w?) ", s):
        kind, codes = "slash_review", [match[1]+" "+i for i in match.groups()[1:]]
    elif match := re.search(r"(?:GE|General Education) Seminar (\d{3})-(\d{3})", s):
        kind, category, span = "range", "GE_seminar", list(map(int, match.groups()))
    else:
        codes = re.findall(r"\b(?:THTR|THTE|CTCS|WRIT|Writing|MTEC|MUIN|MPKS) \d{3}[a-zA-Z]*\b", s)
        if s.startswith("Writing "):
            flags.append("writing_label")
        if s.endswith("or Elective"):
            kind, category = "course_or_category", "elective"
            flags.append("units_on_course_only")
        elif s.startswith("Gen. Ed.") and codes:
            kind, category = "slash_review", "GE"
            flags.append("units_on_category_only")
        elif codes:
            if len(codes) > 1:
                require(s.count(" or ") == len(codes)-1, "review conjunction")
                kind = "one_of" if units != 6 else "or_credit_review"
            else:
                kind = "course"
        else:
            kind = "category"
            for start, label in (
                ("General Education + GESM", "GE_plus_GESM"), ("General Elective+ GESM", "elective_plus_GESM"),
                ("General Education", "GE"), ("Education", "education_unspecified"),
                ("Foreign Language ", "foreign_language"), ("Elective/Major/Minor", "elective_major_minor"),
                ("THTR List A or B", "critical_studies_A_B"), ("THTR List A/B", "critical_studies_A_B"),
                ("THTR Critical Studies A/B", "critical_studies_A_B"), ("THTR List A", "critical_studies_A"),
                ("THTR Design + Production", "design_production"), ("THTR Elective", "theatre_elective"),
                ("Theatre Elective", "theatre_elective"), ("MT Elective", "MT_elective"),
                ("General Elective", "general_elective"), ("Elective", "elective")):
                if s.startswith(start):
                    category = label
                    if label == "foreign_language":
                        category += "_" + s.split()[2]
                    break
            require(category, "unclassified non-course row")
    if units is None:
        flags.append("units_unknown")
    return {"slot": order, "kind": kind, "category": category, "codes": codes, "range": span,
            "units": [units, units] if units is not None else None, "flags": flags}


def sections(dom, slug):
    titles = dom.xpath('//main//h4[contains(.,"Year ")]')
    require(len(titles) == (0 if slug == VPA else 4), "year count")
    for year, heading in enumerate(titles, 1):
        require(_norm(heading.text_content()).endswith("Year "+YEAR_LABELS[year-1]), "year heading")
        groups = []
        for pos, p in enumerate(heading.getnext().xpath("./p"), 1):
            for br in p.xpath(".//br"):
                br.tail = "\n"+(br.tail or "")
            lines = [_norm(s) for s in p.text_content().split("\n") if _norm(s)]
            if lines:
                groups.append({"year": year, "season": None, "heading_line": heading.sourceline,
                               "paragraph": pos, "group": len(groups)+1,
                               "items": [slot(s, i) for i, s in enumerate(lines, 1)]})
        require(len(groups) == 2, "review changed grouping")
        yield from groups


def extract(folder):
    inventory = [index(folder)]
    paths = []
    for slug, name in LABELS.items():
        dom, meta = _document(folder, slug)
        inventory.append({**meta, "name": name, "facts": facts(dom, slug)})
        groups = list(sections(dom, slug))
        if groups:
            paths.append({"slug": slug, "groups": groups})
    return inventory, paths


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--fetch", required=True, type=Path)
    target = cli.parse_args().fetch
    fetch(target)
    print(len(extract(target)[1]))
