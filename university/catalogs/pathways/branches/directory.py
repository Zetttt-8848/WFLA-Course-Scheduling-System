"""Preserve the distinction between an admission card, an award program and an option."""
from __future__ import annotations

import re
from urllib.parse import urldefrag, urljoin

from ...plans.parse import text
from ...verify import require
from ..fetch import fetch, file, load
from ..native import document
from ..records import normalized

GA = "gatech.edu"
CMU = "cmu.edu"
UT = "utexas.edu"
INDEX = {
    GA: "https://catalog.gatech.edu/programs/",
    UT: "https://catalog.utexas.edu/undergraduate/programs/",
    CMU: "https://coursecatalog.web.cmu.edu/schools-colleges/",
}


def labels(school, doc):
    if school == GA:
        nodes = doc.xpath('//div[@id="bachelorstextcontainer"]//a[@href]')
    elif school == CMU:
        nodes = doc.xpath('//a[starts-with(@href,"/schools-colleges/") or starts-with(@href,"/intercollegeprograms/")]')
    else:
        nodes = doc.xpath('//div[@id="textcontainer"]//a[starts-with(@href,"/undergraduate/programs/")]')
    result = {}
    for i, a in enumerate(nodes, 1):
        label = text(a.getparent()) if school == GA else text(a)
        if school == GA:
            kind = "bachelor"
        elif school == CMU:
            if re.search(r", B\.", label):
                kind = "bachelor"
            elif ", Additional Major" in label:
                kind = "additional_major"
            elif "concentration" in label.lower():
                kind = "concentration_context"
            else:
                continue
        else:
            if not re.search(r"\(B[A-Z]", label):
                continue
            kind = "bachelor_path"
        url = urldefrag(urljoin(INDEX[school], a.get("href")))[0]
        require(url not in result, f"duplicate catalog key {url}")
        result[url] = {"kind": kind, "label": label, "at": i}
    return result


def branches(pages, cache):
    found = {}
    for parent in sorted(pages):
        if not file(cache, parent).is_file():
            continue
        doc = document(load(cache, parent))
        links = doc.xpath('//div[contains(@id,"textcontainer")]//a[starts-with(@href,"/programs/")]')
        for i, a in enumerate(links, 1):
            url = urldefrag(urljoin(parent, a.get("href")))[0]
            if not url.endswith(".html"):
                url = url.rstrip("/") + "/"
            row = found.setdefault(url, {"kind": "option_link", "parent": parent, "via": []})
            require(row["parent"] == parent and url not in pages, "ambiguous parent")
            row["via"].append([i, text(a)])
    return found


def catalog(school, cache, refresh=False):
    if refresh:
        fetch([INDEX[school]], cache)
    tree = document(load(cache, INDEX[school]))
    result = labels(school, tree)
    if refresh:
        fetch(result, cache)
    if school == GA:
        tracks = branches(result, cache)
        if refresh:
            fetch(tracks, cache)
        result.update(tracks)
    return result


def key(label):
    return normalized(label.replace("&", " and "))


def basic_join(school, label, programs):
    """Resolve only explicit names. A department's other subjects are not fallback matches."""
    if school == GA:
        title = label.removesuffix(". BS")
        if title == "International Affairs and Modern Language":
            title += "s"
    else:
        title = re.split(r", B\.|, Additional Major", label)[0]
        if title == "Chemistry/Biological Chemistry Track":
            title = title.removesuffix(" Track")
    return sorted(p["program_id"] for p in programs if key(
        p["name"].removesuffix(" (BS)").removeprefix("BXA: ").removesuffix(" (EDIE)")) == key(title))


UT_REVIEWED = {
    "Architecture (BArch)/Architectural Engineering (BSArchE)": ("Architecture/Architectural engineering", "BArch/BSArchE"),
    "Architecture (BArch)/Plan II Honors (BA)": ("Architecture/Plan II", "BArch/BA"),
    "Computational Engineering (BSCompE/MSCSEM)": (
        "Computational Engineering/Computational Science, Engineering, and Mathematics", "BSCompE/MSCSEM"),
    "Computer Science, Honors/Business Administration, Honors (BSCompSci/BBA)": (
        "Business/Computer science", "BBA/BSCompSci"),
    "Electrical and Computer Engineering/Business Administration, Honors (BSECE/BBA)": (
        "Electrical and computer engineering/Business", "BSECE/BBA"),
    "Management Information Systems (BBA)": ("Management informations systems", "BBA"),
    "Nutrition, Integrated Coordinated Program in Dietetics/Nutritional Sciences (BSNtr/MSNS)": (
        "Nutrition/Nutritional Sciences", "BSNtr/MSNS"),
    "Plan II Honors (BA)": ("Plan II honors program", "BA"),
    "Statistics and Data Science Honors (BSSDS)": ("Statistics and data science", "BSSDS"),
    "Women’s and Gender Studies, Integrated Program (BA/MA)": ("Women's and Gender Studies", "BA/MA"),
}


def ut_join(label, programs):
    """Match degree abbreviation first, then full subject name or the longest track parent."""
    if label in UT_REVIEWED:
        title, degree = UT_REVIEWED[label]
        mode = "reviewed"
    else:
        match = re.fullmatch(r"(.+?) \((B[A-Za-z/&]+)\)\*?", label)
        if not match:
            return "unmatched", []
        title, degree = match.groups()
        mode = "subject_degree"
    ranked = []
    for p in programs:
        if key(degree) not in {key(x) for x in p["degree"].split(", ")}:
            continue
        name = p["name"].split(" (")[0]
        if key(title) == key(name):
            ranked.append((len(name) + 1000, p["program_id"], mode))
        elif title.casefold().startswith((name.casefold() + ", ", name.casefold() + ": ")):
            ranked.append((len(name), p["program_id"], "parent_degree"))
    if not ranked:
        return "unmatched", []
    best = max(x[0] for x in ranked)
    return max(ranked)[2], sorted(pid for score, pid, _ in ranked if score == best)


def join(school, meta, programs):
    kind = meta["kind"]
    if kind == "concentration_context":
        return "college_context", []
    if school == UT:
        return ut_join(meta["label"], programs)
    if school == GA and kind == "option_link":
        return "parent_link", meta["parent_program_ids"]
    keys = basic_join(school, meta["label"], programs)
    return ("name" if keys else "unmatched"), keys
