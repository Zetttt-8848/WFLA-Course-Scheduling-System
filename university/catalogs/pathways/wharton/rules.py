"""Published concentration distinctions, selected quantitative rules and code references."""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit

from ...plans.parse import text
from ...verify import require

HOME = "https://undergrad-inside.wharton.upenn.edu/"
INDEX = HOME + "concentrations/"
COMMON = HOME + "curriculum/"
SAMPLE = HOME + "sample-curriculum/"
POLICY = "https://mgmt.wharton.upenn.edu/management-101-enrollment-policy/"
SCHOOL = "upenn.edu"
RULES = {
    "econ": "Economics", "math": "Math", "writing": "Writing", "leadership": "Leadership Journey",
    "senior": "senior capstone course", "fundamentals": "Business Fundamentals",
    "gebs": "Global Economy, Business, and Society", "tia": "Technology, Innovation, and Analytics",
    "breadth": "Business Breadth", "language": "Foreign Language",
    "las": "Liberal Arts and Sciences", "electives": "Electives"}
DETAIL = {
    1: ["acct-concentration"],
    3: ["behavioral-economics"],
    17: ["decision-processes-track", "information-systems-track", "operations-management-management-science-track"],
    18: ["undergraduate-concentration"]}
COURSES = re.compile(r"(?<![\w/])([A-Z]{2,6}(?:/[A-Z]{2,6})*)[\s-]?([0-9]{4}[a-zA-Z]?(?:\s*/\s*\d{4}[a-zA-Z]?)*)\b")
TRACKS = {13: ["General", "Multinational Management", "Organizational Effectiveness",
               "Strategic Management"],
          17: ["General", "Decision Processes", "Information Systems",
               "Operations Management/Management Science"]}


def key(n):
    return f"c{n:02d}"


def codes(value):
    value = re.sub(r"\b(?:Math|Acct|Stat)\b(?=\s*\d{4})", lambda m: m[0].upper(), value)
    return list(dict.fromkeys(a + " " + b.strip() for x, y in COURSES.findall(value)
                              for a in x.split("/") for b in y.split("/")))


def document(raw):
    from lxml import html
    return html.fromstring(raw.decode("utf8"))


def links(doc, base):
    return [(text(a), urljoin(base, a.get("href"))) for a in doc.xpath("//main//a[@href]")]


def scope(index, common):
    targets = {"index": INDEX, "curriculum": COMMON, "sample": SAMPLE}
    for n, li in enumerate(index.xpath("//main//li"), 1):
        a, = li.xpath(".//a[@href]")
        targets[key(n)] = urljoin(INDEX, a.get("href"))
    published = dict(links(common, COMMON))
    require(published["sample course sequence"] == SAMPLE, "sample source")
    for ref, title in RULES.items():
        targets[ref] = published[title]
    require(len(targets) == 3 + 21 + len(RULES), "concentration scope changed")
    require(all(v.startswith("https://") and urlsplit(v).hostname.endswith(".wharton.upenn.edu")
                and not urlsplit(v).query for v in targets.values()), "public university sources")
    return targets


def detail(targets, doc):
    more = {}
    for n, suffixes in DETAIL.items():
        paths = {u for _, u in links(doc(key(n)), targets[key(n)])}
        for label in suffixes:
            url, = {v for v in paths if v.endswith("/" + label + "/")}
            require(urlsplit(url).hostname == urlsplit(targets[key(n)]).hostname, "department change")
            more[label] = url
    require(POLICY in dict(links(doc("fundamentals"), targets["fundamentals"])).values(), "MGMT policy")
    more["mgmt_policy"] = POLICY
    return more


def norm(label):
    return re.sub("[^a-z0-9]", "", label.lower().replace("&", "and"))


def mapping(n, name, selected):
    matches = [p for p in selected if norm(p["name"].split(", BS")[0]) == norm(name)]
    tracked = {p["name"].split(", BS: ")[-1].removesuffix(" Track") if ", BS:" in p["name"] else None: p
               for p in matches}
    if n == 7:
        require(not matches, "recheck historical ESGB")
        return []
    require(set(tracked) == set(TRACKS.get(n, [None])) and len(tracked) == len(matches), "track " + name)
    return [{"program_id": p["program_id"], "unit_ids": p["unit_ids"], "track": track}
            for track, p in tracked.items()]


def blocks(doc):
    """Anchors count nonempty main content blocks, including repeated nested source entries."""
    main, = doc.xpath("//main")
    nodes = main.xpath(".//p|.//li[not(.//p)]|.//tr[not(.//p)]|.//h2|.//h3|.//h4")
    return [text(t) for t in nodes if not t.xpath("ancestor::aside|ancestor::script") and text(t)]


def reference_blocks(rows):
    return [[j, codes(t)] for j, t in enumerate(rows, 1) if codes(t)]


def analytics(rows):
    require(rows[10].startswith("Approved Undergraduate Courses") and "CIS5200" in rows[77], "skills menu")
    menu = []
    for j, row in enumerate(rows[11:77], 12):
        heading = row.split(":")[0]
        skills = re.search(r"\(([aco, ]+)\)", heading)
        labels = codes(heading)
        require(labels, "skill label")
        menu.append({"n": j, "labels": labels, "skills": sorted(set(skills[1]) & set("aco")) if skills else []})
    return menu


def real_estate(doc):
    table, = doc.xpath("//main//table[.//tr]")
    trs = table.xpath(".//tr")[1:]
    items = []
    for i, tr in enumerate(trs, 1):
        label, _, cu, pre = [text(t) for t in tr.xpath("./td")]
        require(codes(label) and (pre == "–" or codes(pre)) and cu in {"1", "0.5"}, "real estate columns")
        items.append({"row": i, "labels": codes(label), "cu": float(cu), "pre_labels": codes(pre)})
    return items


def choices(n, doc):
    """'required' and 'elective_cu' are local fragments, not a complete degree audit."""
    if n == 1:
        return {"required": ["ACCT 1010", "ACCT 1020", "ACCT 2120"],
                "choose_courses": 3, "menu": ["ACCT 2420", "ACCT 2430", "ACCT 2640", "ACCT 2700",
                                             "ACCT 2970", "ACCT 2900", "ACCT 3990", "FNCE 2070"],
                "contingent_if_2970_unavailable": {"course": "ACCT 7970", "request_required": True}}
    if n == 2:
        rows = blocks(doc(key(n)))
        return {"cu": 4, "required": ["STAT 4230", "LGST 2420"],
                "F": {"required_cu": 1, "additional_cu": 1, "listed_references": codes(rows[18])},
                "I": {"required_cu": 0.5, "additional_cu": 1.5, "listed_references": codes(rows[20])}}
    if n == 3:
        return {"foundation_as_printed": ["BEPP 2200x", "OIDD 2900"], "elective_cu": 2,
                "outside_wharton_course_max": 1, "elective_references": codes(blocks(doc("behavioral-economics"))[4])}
    if n == 4:
        return {"required": ["OIDD 1010", "STAT 1010", "STAT 1020"], "additional_cu": 4,
                "skill_cu_min": {"a": 1, "c": 1, "o": 1}, "outside_wharton_cu_max": 1,
                "credit_max_one_row": [["CIS 4190", "CIS 5190"], ["CIS 5200"]],
                "menu": analytics(blocks(doc(key(n))))}
    if n == 5:
        return {"choose_courses": 4, "bepp_course_min": 3, "fundamental_min": 1,
                "fundamentals": ["BEPP 2010", "BEPP 2840", "BEPP 3050"],
                "advisory_tracks": ["Business Economics", "Insurance and Risk Management", "Public Policy"]}
    if n == 6:
        return {"foundation_cu": 1, "required": ["MGMT 2300"],
                "one_of": ["MGMT 2120", "MGMT 2670"], "elective_cu": 3}
    if n == 7:
        return {"cu": 4, "declaration_closed_after": "Spring 2026", "continuing_students_only": True}
    if n == 8:
        return {"required": ["FNCE 1000", "FNCE 1010"], "additional_fnce_cu_min": 4}
    if n == 9:
        rows = blocks(doc(key(n)))
        return {"required": ["HCMG 1010"], "elective_cu": 3,
                "undergraduate_menu": [codes(t)[0] for t in rows[3:15]], "other_conditions_apply": True}
    if n == 10:
        return {"from_academic_year": "2026-2027", "cu": 4, "specialization_optional": ["BEES", "SOGO"],
                "specialization_cu_min": 3}
    if n == 11:
        rows = blocks(doc(key(n)))
        return {"additional_cu": 4, "foundation_cu_min": 1.5, "foundation": [codes(r)[0] for r in rows[5:11]]}
    if n == 12:
        return {"one_of": ["LGST 1000", "LGST 1010"], "additional_approved_cu": 4}
    if n == 13:
        return {"additional_mgmt_cu": 4, "specialization_cu_min": 3, "tracks": {
            "Multinational Management": {"required": ["MGMT 1110"], "additional_menu_cu_min": 2},
            "Organizational Effectiveness": {"menu_cu_min": 3},
            "Strategic Management": {"required": ["MGMT 2230"], "additional_menu_cu_min": 2}}}
    if n == 14:
        return {"one_of": ["MKTG 1010", "MKTG 1018"], "required": ["MKTG 2110"],
                "methods_cu": 1, "selected_methods": ["MKTG 2120", "MKTG 2710", "MKTG 4760"],
                "elective_cu": 2, "other_options_exist": True}
    if n == 15:
        return {"dual_total_cu": 8, "requires_primary": "Marketing", "comm_course_count": 4,
                "core_courses_min": 2, "core": ["COMM 1230", "COMM 1250", "COMM 1300"],
                "excluded": ["COMM 3091", "COMM 3999", "COMM 4797", "COMM 4897", "COMM 4997"]}
    if n == 16:
        return {"one_of": ["MKTG 1010", "MKTG 1018"], "unless_exempt": "OIDD 1010",
                "oidd_cu": 2, "mktg_cu": 2, "exclude_duplicate_topics": True}
    if n == 17:
        return {"track_rules": {
            "Decision Processes": {"unless_exempt": "OIDD 1010", "required": ["OIDD 2900", "OIDD 2910"],
                                   "elective_cu": 2, "source": DETAIL[n][0]},
            "Information Systems": {"unless_exempt": "OIDD 1010", "elective_cu": 4, "source": DETAIL[n][1]},
            "Operations Management/Management Science": {
                "unless_exempt": "OIDD 1010", "one_of": ["OIDD 2200", "OIDD 2210"],
                "elective_cu": 3, "source": DETAIL[n][2]}}}
    if n == 18:
        return {"required_labels": ["REAL 2090", "FNCE 2090"], "required_cu": 1,
                "required_pre": ["FNCE 1000"], "elective_cu": 3,
                "menu": real_estate(doc("undergraduate-concentration"))}
    if n == 19:
        return {"second_only": True, "components_cu": {"core": 1, "marketing": 1, "operations": 1, "design": 1},
                "core_required": ["MKTG 2250"], "core_one_of": ["OIDD 3970", "OIDD 6970"]}
    if n == 20:
        return {"math_pre_one_of": ["MATH 1080", "MATH 1410", "MATH 1610"],
                "no_both": ["STAT 1020", "STAT 4310"],
                "paths": [{"courses": ["STAT 1010", "STAT 1020", "STAT 4300"], "extra_stat_cu_min": 3},
                          {"courses": ["STAT 4300", "STAT 4310"], "extra_stat_cu_min": 4}]}
    require(n == 21, "unreviewed concentration")
    return {"business_courses_min": 3, "faculty_approval": True}


# Reviewed interval bounds in the public main body. Never retain free text or contact data.
INTERVALS = {1: [3, 15], 2: [7, 21], 3: [2, 5], 4: [4, 78], 5: [3, 14], 6: [5, 42], 7: [2, 73],
             8: [3, 62], 9: [2, 16], 10: [2, 90], 11: [4, 20], 12: [6, 8], 13: [3, 42],
             14: [15, 57], 15: [19, 29], 16: [15, 38], 17: [3, 5], 18: [1, 21],
             19: [17, 44], 20: [1, 5], 21: [3, 6]}


def concentrations(doc, selected):
    rows = []
    for n, li in enumerate(doc("index").xpath("//main//li"), 1):
        name = text(li.xpath(".//a")[0])
        bounds = INTERVALS[n]
        primary = DETAIL[n][0] if n in (1, 3, 18) else key(n)
        line = blocks(doc(primary))
        require(len(line) >= bounds[1], "source intervals changed")
        citations = {primary: [[j, refs] for j, refs in reference_blocks(line) if bounds[0] <= j <= bounds[1]]}
        if n == 17:
            for extra, last in zip(DETAIL[n], (9, 6, 12)):
                citations[extra] = [[j, refs] for j, refs in reference_blocks(blocks(doc(extra))) if j <= last]
        rows.append({"n": n, "name": name, "entry": key(n), "principal": primary,
                     "blocks": bounds, "cited_codes": citations, "rules": choices(n, doc),
                     "links": mapping(n, name, selected)})
    return rows
