"""Emory and Georgia Tech advising matrices, official source keys, and extraction."""
from __future__ import annotations

import re
from time import sleep
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from ...model import BASE, clean, digest
from ...plans.collect import AGENT, read
from ...verify import require
from ..fetch import fetch, file, load
from ..records import provenance
from ..engineering.collect import local, text

URL = {
    "index": "https://oue.college.emory.edu/dual-degree/engineering/index.html",
    "advice": "https://oue.college.emory.edu/dual-degree/engineering/advising.html",
    "transfer": "https://oue.college.emory.edu/dual-degree/engineering/transfer.html",
    "completion": "https://oue.college.emory.edu/dual-degree/engineering/graduation.html",
    "bba": "https://goizueta.emory.edu/undergraduate-business-degree/academic-pathways/dual-degrees",
    "matrix": "https://admission.gatech.edu/transfer/retp-requirements-major",
    "admit": "https://admission.gatech.edu/transfer/dual-degree-pathway",
    "coop": "https://coe.gatech.edu/academics/work-experience-through-co-op-and-internships",
    "student": "https://career.gatech.edu/coops-internships/",
    "catalog": "https://catalog.gatech.edu/rules/2/",
    "ox": "https://oxford.emory.edu/academics/major-minor/engineering-dual-degree.html",
    "manual": "https://oue.college.emory.edu/dual-degree/includes/documents/dual-degree-handbook.pdf",
    "req": "https://career.gatech.edu/coops-internships/requirements"
}
# Manuals and prose-only policies are tied to a human review, dated in the release.
REVIEWED = {
    "index": "8f0e28a63dffd9ef1a7eccd917ba056d5286a0365c2deca0a00fb902b4bbb3ae",
    "advice": "40fd86b38e4bb9908c4ea518f3dfbca8ab28a253708756474a5730747604a948",
    "transfer": "278782dd710b3712fbce25e66a03171f2c66eae09708f744722e2ff5e07c7000",
    "completion": "397859faa1256d6f31088e4179922a4c962f5e4a55595d436176351f15259798",
    "bba": "2e69e8afc1c8566a4eface6e517aeecd902b72c1c66ce6aa61018588403e3d02",
    "matrix": "9e22f570373e3c5b090974be43fa5b33b27ee75f76b6a87553533dafa95d5aba",
    "admit": "9c2375270add722c2a4ed95d9a8ab53040bb81f8e8039edf39e669b33af01306",
    "coop": "97ff278b17d539c375624dc2c17b6515a4b146b3ced878f6fa3719fb4e3249bf",
    "student": "ecc9d69adcecd61c66bce26481ccfec8be4db1c470a66ec2477e754c4b7a0a94",
    "catalog": "8e016862947aa974998a8934f16ae89cd8ca543ac5e349ada90ab6f5abedab40",
    "ox": "e32120ddefd10993e16a1b9edb55f5d03cc6abd82d2179d8884d6622c6d6aaba",
    "manual": "1d44cf557bcce373909ac8f182f12812306fe698a85eb0a50117d4cb856be3ee",
    "req": "bb403836633f44ebb11443b39a15691fc3593a768ea3d9359e569741bc700ed0"
}

MAJORS = {
    "AE": ("AE", "Aerospace Engineering", 3.3),
    "BMED": ("BME", "Biomedical Engineering", 3.3),
    "CHBE": ("ChE", "Chemical and Biomolecular Engineering", 3.3),
    "CE": ("CE", "Civil Engineering", 3.0),
    "ENVR": ("EnvE", "Environmental Engineering", 3.0),
    "EE": ("EE", "Electrical Engineering", 3.3),
    "CMPE": ("CmpE", "Computer Engineering", 3.3),
    "ISYE": ("ISyE", "Industrial Engineering", 3.3),
    "MSE": ("MSE", "Materials Science and Engineering", 3.0),
    "ME": ("ME", "Mechanical Engineering", 3.3),
    "NRE": ("NRE", "Nuclear and Radiological Engineering", 3.0),
}
# Page 3 row labels normalized for comparison, preserving source names and alternatives.
# Four sciences have a separate lab condition. ENGL 1102 remains under individual review.
MAP = [
    ("MATH 1551", ["MATH_OX 111"], ["Math 111"], []),
    ("MATH 1552", ["MATH_OX 112"], ["Math 112"], []),
    ("MATH 2551", ["MATH_OX 211"], ["Math 211"], []),
    ("MATH 2552", ["MATH_OX 212"], ["Math 212"], []),
    ("MATH 1553", ["MATH_OX 221"], ["Math 221"], []),
    ("MATH 2602", None, None, ["no_emory_equivalent_listed"]),
    ("CHEM 1211K", ["CHEM_OX 150"], ["Chem 150"], ["lab"]),
    ("CHEM 1212K", ["CHEM_OX 202"], ["Chem 202"], ["lab"]),
    ("PHYS 2211", ["PHYS_OX 151"], ["Physics 151"], ["lab"]),
    ("PHYS 2212", ["PHYS_OX 152"], ["Physics 152"], ["lab"]),
    ("science_elective", None, None, ["elective", "lab"]),
    ("CS 1301", ["CS_OX 170"], ["Computer Science 170"], []),
    ("ENGL 1101", ["ENG_OX 185", "ENG_OX 186"], ["ENGRD 101", "CPLT 101"], ["AP_IB_possible"]),
    ("ENGL 1102", None, None, ["continuing_writing_evaluation"]),
]
# Limited to GT's official HTML matrix. Preserve its separate CHEM 1310 row.
KEY = {"Required Course": "required", "Chem 1310 or Chem 1211K": "chem_choice",
       "Courses may be taken at Georgia Tech": "recommended"}


def download(cache):
    require(not cache.resolve().is_relative_to(BASE), "must cache outside published data")
    fetch([u for k, u in URL.items() if k != "manual"], cache)
    url = URL["manual"]
    target = local(cache, url)
    if target.is_file():
        return
    host = urlsplit(url).hostname
    robot = RobotFileParser()
    try:
        robot.parse(read("https://" + host + "/robots.txt", host).decode("utf8").splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            raise
        robot.parse([])
    require(robot.can_fetch(AGENT, url), "not public for indexing")
    sleep(max(2, robot.crawl_delay(AGENT) or 0))
    raw = read(url, host)
    require(raw.startswith(b"%PDF-"), "unexpected handbook")
    target.parent.mkdir(parents=True, exist_ok=True)
    chunk = target.with_suffix(".part")
    chunk.write_bytes(raw)
    chunk.replace(target)


def origins(cache, previous):
    result = {}
    for k, u in URL.items():
        path = local(cache, u) if k == "manual" else file(cache, u)
        raw = path.read_bytes() if k == "manual" else load(cache, u)
        require(digest(raw) == REVIEWED[k], f"review revised source before reusing policy ({k})")
        result[k] = provenance(u, raw, path, previous.get(k))
    return result


def page(cache, name):
    from lxml import html
    return html.fromstring(load(cache, URL[name]).decode("utf8"))


def gt_rows(cache):
    raw = page(cache, "matrix").xpath("//table//tr")
    columns = [text(td) for td in raw[1].xpath("./th|./td")][1:]
    require(columns == list(MAJORS), "recheck major codes")
    result = {}
    for i, tr in enumerate(raw[2:], 1):
        label, *tds = tr.xpath("./th|./td")
        require(len(tds) == len(columns), "matrix column count")
        original = text(label)
        if original.startswith("Lab Science Elective"):
            code = "science_elective"
        else:
            code = re.search(r"\(([A-Z]+ [\d/]+k?)\)", original)[1].upper().split("/")[0]
        values = {}
        for k, cell in zip(columns, tds):
            values[k] = None
            if pics := cell.xpath(".//img"):
                require(len(pics) == 1, "multiple markers")
                value, = [v for prefix, v in KEY.items() if pics[0].get("alt", "").startswith(prefix)]
                values[k] = value
            else:
                require(not text(cell), "unexpected text in matrix")
        require(code not in result, "duplicate row")
        result[code] = {"row": i, "header": original, "roles": values}
    return result


def handbook(cache):
    import pymupdf
    with pymupdf.open(local(cache, URL["manual"])) as pdf:
        table = pdf[2].get_text("words")
    titles = {code: variant for code, (variant, _, _) in MAJORS.items()}
    xs = {s: (x + x2) / 2 for x, y, x2, _, s, *_ in table if 85 < y < 102 and x > 410}
    require(sorted(xs, key=xs.get) == list(titles.values()), "handbook header change")
    points = [(round(y), (x + x2) / 2, s) for x, y, x2, _, s, *_ in table if x > 410 and 104 < y < 426]
    ys = sorted({y for y, x, s in points})
    require(len(ys) == len(MAP), "handbook row count")
    result = {}
    for i, (code, oxford, emory, notes) in enumerate(MAP, 1):
        roles = dict.fromkeys(MAJORS)
        for y, x, marker in points:
            if y != ys[i - 1]:
                continue
            k, = [name for name, title in titles.items() if abs(xs[title] - x) < 10]
            require(roles[k] is None, "duplicate handbook cell")
            roles[k] = {"✓": "required", "❖": "recommended"}[marker]
        result[code] = {"row": i, "oxford": oxford, "emory": emory, "notes": notes, "roles": roles}
    return result


def participation(cache, directory):
    rows = page(cache, "req").xpath("//table//tr")
    require(text(rows[0]) == "BS Program Co-Op", "co-op table changed")
    for index, tr in enumerate(rows[1:], 1):
        name, value = [text(td) for td in tr.xpath("./td")]
        canonical = name.replace(" & ", " and ") + " (BS)"
        require(value in ("", "Yes"), "inspect co-op indicator")
        yield {"row": index, "program_id": directory[canonical], "name": name, "mark": value or None}
