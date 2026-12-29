"""Reparse only the 194 pinned public pages. Do not emit source prose or full documents."""
from __future__ import annotations

from collections import Counter
import re

from ...verify import require
from . import source

EXACT = re.compile(r"\b(?:CAS|CFA|WED|ENG|CGS|KHC|HUB|CDS|SPH|SAR|GMS|MET|QST|COM|SHA) [A-Z]{2} \d{3}\b")
CFA = ("composition/bm","music-education/bm","music","performance/bm")
ENGINEERING = ("biomedical-engineering","computer-engineering","electrical-engineering","mechanical-engineering")
ROLE = {
    "cas/programs/physics/ba":"physics_option",
    "sar/programs/bs-in-behavior-and-health":"behavior_and_health",
    "sar/programs/nutrition-dietetics/bs":"nutrition",
    "sar/programs/physical-therapy/bs-dpt":"preprofessional",
    "sar/programs/speech-language-hearing-sciences/bs":"speech",
    "sar/programs/human-physiology/bsms":"bs_phase",
}
TITLES = {
    "music":["general","musicology","music_theory","global_music"],
    "performance/bm":["piano","organ","strings","harp","voice","winds_brass_percussion"],
}
YEARS = {
    "first year":1,"freshman":1,"freshman year":1,"first-year students":1,
    "sophomore":2,"sophomore year":2,"second year":2,
    "junior":3,"junior year":3,"third year":3,
    "senior":4,"senior year":4,"fourth year":4,
}


def text(node):
    return " ".join(node.get_text(" ",strip=True).replace("\u200b","").split())


def tokens(value):
    return list(dict.fromkeys(EXACT.findall(value)))


def line(sequence,year,term,location,label,amount=None,heading=None):
    """One printed line. Codes describe the line rather than an inferred registration."""
    full = tokens(label)
    codes = [c for c in full if 100 <= int(c[-3:]) < 600]
    marker = [] if len(full) == len(codes) else ["outside_undergraduate_band"]
    if re.search(r"\bor\b|\be\.g\.|elective|alternative|recommended|option",label,re.I):
        marker.append("option_or_example")
    if re.search(r"[A-Z]{2,4} \d{3}\s*(?:&|,|/|–|and|or)\s*(?:[A-Z]{2,4} )?\d{3}\b",label):
        marker.append("abbreviated_series")
    if len(codes) > 1:
        marker.append("multiple_numbers")
    if re.search(r"\b(?:optional|study abroad|transfer|varies)\b|[†*^+]",label,re.I):
        marker.append("check_notes")
    if not codes:
        marker.append("no_full_code")
    return dict(track=sequence,year=year,term=term,locator=location,codes=codes,flags=marker,
                units=amount,printed_total=heading)


def number(value):
    if not value or value in ("–","—","-"):
        return None
    require(bool(re.fullmatch(r"\d*\.?\d+",value)), f"Unexpected printed quantity {value}")
    return float(value)


def arts(key,tables):
    short = key.removeprefix("cfa/programs/school-of-music/")
    for index,tab in enumerate(tables):
        name = TITLES.get(short,["outline"])[index]
        year = None
        for n,row in enumerate(tab.find_all("tr"),1):
            cells = [text(e) for e in row.find_all(["td","th"])]
            label = cells[0]
            if label.casefold().rstrip(" +") in YEARS:
                year = YEARS[label.casefold().rstrip(" +")]
                continue
            if label.casefold() == "program total":
                continue
            require(year is not None and len(cells)==3,"Unknown CFA table form")
            values = [number(c) for c in cells[1:]]
            if label.casefold() == "total units":
                for position,amt in zip(("one","two"),values,strict=True):
                    yield line(name,year,position,f"table{index+1}.row{n}","",heading=amt)
                continue
            for position,amt in zip(("one","two"),values,strict=True):
                if amt is None:
                    continue
                fact = line(name,year,position,f"table{index+1}.row{n}",label,amt)
                if None not in values:
                    fact["flags"].append("shared_row")
                yield fact


def lists(key, panel, role):
    year = term = total = None
    track = role
    nutrition_tracks = {"Nutrition Science Track":"science","Nutrition and Health Track":"health",
                        "Dietetics Track":"dietetics"}
    for n,tag in enumerate(panel.select("h2,h3,h4,h5,p,li"),1):
        label = text(tag)
        if tag.name in ("h2","h3"):
            if label in nutrition_tracks:
                track = nutrition_tracks[label]
            if label.startswith("Professional Curriculum: DPT") and role == "preprofessional":
                break
            year = term = total = None
        elif tag.name in ("h4","h5"):
            year = YEARS.get(label.casefold())
            term = total = None
        elif year is not None and tag.name == "p":
            matched = re.fullmatch(r"(Fall|Spring|First Term|Second Term)(?: Term)?(?: \((\d+) units\))?",label)
            if matched:
                term = {"First Term":"one","Second Term":"two"}.get(matched[1],matched[1].lower())
                total = number(matched[2])
                if total is not None:
                    yield line(track,year,term,f"node{n}","",heading=total)
        elif year is not None and tag.name == "li" and not tag.find_parent("li"):
            credit = re.findall(r"\((\d+(?:\.\d+)?) units?\)",label)
            amount = number(credit[0]) if len(credit) == 1 else None
            position = term
            if role == "physics_option":
                offered = re.search(r"offered (fall|spring) only",label,re.I)
                position = offered[1].lower() if offered else None
            yield line(track,year,position,f"node{n}",label,amount)


def physiology(tables):
    require(len(tables)==5,"Unexpected BS/MS table count")
    for year,table in enumerate(tables[:4],1):
        rows = [[text(c) for c in tr.find_all(["td","th"])] for tr in table.find_all("tr")]
        require(rows[0] == ["Fall","Spring"],"Check undergraduate columns")
        for n,row in enumerate(rows[1:],2):
            for position,value in zip(("fall","spring"),row,strict=True):
                if value:
                    yield line("bs_phase",year,position,f"table{year}.row{n}",value)


def research(tab):
    out = []
    prior = None
    for n,row in enumerate(tab.find_all("tr")[1:],2):
        condition,credits,code = [text(cell) for cell in row.find_all(["td","th"])]
        if condition:
            prior = condition
        require(prior is not None and EXACT.fullmatch(code) and code.startswith(("CAS BI ","CAS BB ")),
                "Research options changed")
        known = re.match(r"(First Year|Sophomore|Junior|Senior) and",prior)
        prior_count = 0 if "No Prior" in prior else 1 if "One Prior" in prior else None
        out.append(dict(row=n,code=code,units=int(credits.split()[0]),
                        standing=YEARS[known[1].lower()] if known else None,
                        prior_terms=prior_count,research_stage=("junior" if "Junior Research" in prior
                        else "senior" if "Senior Research" in prior else None),
                        prior_options=re.findall(r"\b(?:BI|BB) \d{3}\b",prior),carry_down=not bool(condition)))
    return out


def page_record(key, panel, kind, canonical):
    tables = panel.find_all("table")
    rows,options = [],[]
    role = ROLE.get(key)
    if key.startswith("cfa/programs/school-of-theatre/") or (
            key.startswith("cfa/programs/school-of-music/") and key.removeprefix("cfa/programs/school-of-music/") in CFA):
        rows = list(arts(key,tables))
    elif key == "sar/programs/human-physiology/bsms":
        rows = list(physiology(tables))
    elif key in {f"eng/programs/{major}/bs" for major in ENGINEERING} or role:
        rows = list(lists(key,panel,role or "engineering"))
    elif key.startswith("cas/") and tables and text(tables[-1]).startswith("Standing (and any prerequisites)"):
        options = research(tables[-1])
    mentions = Counter(c for c in EXACT.findall(text(panel)) if 100 <= int(c[-3:]) < 600) if kind == "bachelor" else {}
    headline = text(panel)[:1600]
    closed = re.search(r"no longer (?:accepting new students|admits new students|be admitted to)",headline,re.I)
    entry = ("closed_since_fall_2022" if "Effective fall 2022" in headline else "closed_date_unspecified") if closed else None
    return dict(path=key,scope=kind,canonical=canonical,entry_notice=entry,table_count=len(tables),
                course_tokens=dict(sorted(mentions.items())),rows=rows,options=options)


def extract(cache):
    from bs4 import BeautifulSoup
    result = []
    pages, by_url = source.directory()
    for page in pages:
        html = source.snapshot(cache,page)
        doc = BeautifulSoup(html,"lxml")
        panel, = doc.select(".content-panel")
        require(doc.find("a",href=re.compile(r"/academics/bulletin/?$")) is not None, "Bulletin link missing")
        url = page["url"]
        canonical, = [e["href"] for e in doc.select("link[rel=canonical]")]
        require(bool(re.fullmatch(re.escape(source.BASE_URL) + r"[a-z0-9/-]+/",canonical)),
                f"Non-canonical Bulletin URL {canonical!r}")
        result.append(page_record(source.key(url),panel,source.scope(source.key(url),by_url[url]),canonical))
    return result
