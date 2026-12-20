"""Native catalog structures at Caltech, Dartmouth, UC San Diego and Boston University."""
from __future__ import annotations

import re
from urllib.parse import urljoin

from ..model import clean
from ..plans.parse import text
from ..requirements.leaf.tables import quantity, tags, GRADE, GPA

CAL = "caltech.edu"
DAR = "dartmouth.edu"
SD = "ucsd.edu"
BU = "bu.edu"
FIRST = ("https://catalog.caltech.edu/current/information-for-undergraduate-students/"
         "graduation-requirements-all-options/typical-first-year-course-schedule-all-options/")
CAL_INDEX = "https://www.admissions.caltech.edu/why-caltech/academics/majors-minors"
DAR_INDEX = "https://dartmouth.smartcatalogiq.com/en/current/orc/departments-programs-undergraduate/"
DAR_ATTEST = "https://registrar.dartmouth.edu/faculty-administrators/course-management/orccatalog-editing-reviewing"
DAR_NEURO = DAR_INDEX + "neuroscience/major-in-neuroscience"
CAL_EAS = "https://www.eas.caltech.edu/academics/undergraduate-education"
CAL_ESE = ("https://www.gps.caltech.edu/academics/undergraduate-program/"
           "undergraduate-program-requirements/undergraduate-requirements-ese-major")
SD_INDEX = "https://catalog.ucsd.edu/front/courses.html"
SD_BRANCH = {
    "ANTHROPOLOGY": "ANTH-ug",
    "BIOENGINEERING (BE)": "BENG-ug",
    "BIOLOGICAL SCIENCES, SCHOOL OF": "BIOL-ug",
    "CHEMISTRY AND BIOCHEMISTRY": "CHEM-ug",
    "COGNITIVE SCIENCE": "COGS-ug",
    "COMMUNICATION": "COMM-ug",
    "COMPUTER SCIENCE AND ENGINEERING (CSE)": "CSE-ug",
    "ECONOMICS": "ECON-ug",
    "EDUCATION STUDIES": "EDS-ug",
    "ELECTRICAL AND COMPUTER ENGINEERING (ECE)": "ECE-ug",
    "ETHNIC STUDIES": "ETHN-ug",
    "HALICIOĞLU DATA SCIENCE INSTITUTE": "DSC-ug",
    "HISTORY": "HIST-ug",
    "LINGUISTICS": "LING-ug",
    "LITERATURE": "LIT-ug",
    "MATHEMATICS": "MATH-ug",
    "MECHANICAL AND AEROSPACE ENGINEERING (MAE)": "MAE-ug",
    "MUSIC": "MUS-ug",
    "NANOENGINEERING (NE)": "NANO-ug",
    "PHILOSOPHY": "PHIL-ug",
    "PHYSICS": "PHYS-ug",
    "POLITICAL SCIENCE": "POLI-ug",
    "PSYCHOLOGY": "PSYC-ug",
    "PUBLIC HEALTH": "PH-ug",
    "SCRIPPS INSTITUTION OF OCEANOGRAPHY": "SIO-ug",
    "SOCIOLOGY": "SOC-ug",
    "STRUCTURAL ENGINEERING (SE)": "SE-ug",
    "THEATRE": "THEA-ug",
    "URBAN STUDIES AND PLANNING": "USP",
    "VISUAL ARTS": "VIS-ug",
}
INTER = {
    "Black Diaspora and African American Studies": "BDAAS",
    "Chinese Studies": "CHIN", "Classical Studies": "CLAS-ug", "Critical Gender Studies": "CGS-ug",
    "Environmental Systems": "ESYS", "German Studies": "GERM", "Global Health": "GLBH-ug",
    "Global South Studies": "GSS", "Human Developmental Sciences": "HDS",
    "International Studies": "INTL", "Italian Studies": "ITAL", "Japanese Studies": "JAPN",
    "Jewish Studies": "JWSP-ug", "Latin American Studies": "LATI-ug",
    "Real Estate and Development": "USP", "Russian, East European, and Eurasian Studies": "RUSS",
    "Study of Religion": "RELI",
}
DAR_CONTEXT = {
    "Ancient History": "classics-classical-studies-greek-latin",
    "Classical Archaeology": "classics-classical-studies-greek-latin",
    "Classical Languages and Literatures": "classics-classical-studies-greek-latin",
    "Classical Studies": "classics-classical-studies-greek-latin",
    "Astronomy": "physics-and-astronomy", "Physics": "physics-and-astronomy",
    "Engineering Physics": "physics-and-astronomy",
    "Biological Chemistry": "chemistry", "Biophysical Chemistry": "chemistry",
    "Biomedical Engineering Sciences": "engineering-sciences",
    "Earth and Planetary Science": "earth-and-planetary-sciences",
    "English": "english-and-creative-writing", "Environmental Studies": "environmental-studies-program",
    "French": "french-and-italian-languages-and-literatures",
    "French Studies": "french-and-italian-languages-and-literatures",
    "Italian": "french-and-italian-languages-and-literatures",
    "Italian Studies": "french-and-italian-languages-and-literatures",
    "Romance Languages": "french-and-italian-languages-and-literatures",
    "Hispanic Studies": "spanish-and-portuguese-languages-and-literatures",
    "Romance Studies": "spanish-and-portuguese-languages-and-literatures",
    "Latin American, Latino, and Caribbean Studies": "latin-american-latino-and-caribbean-studies",
    "Native American Studies": "native-american-and-indigenous-studies",
    "Psychology": "psychological-and-brain-sciences",
    "Russian": "east-european-eurasian-and-russian-studies",
    "Russian Area Studies": "east-european-eurasian-and-russian-studies",
    "Women's, Gender & Sexuality Studies": "womens-gender-and-sexualities-studies-program",
}
UNCERTAIN = {"French", "Italian", "Russian", "Russian Area Studies"}
CAL_RENAME = {
    "APh": "applied-physics", "ACM": "applied-and-computational-mathematics",
    "Ay": "astrophysics", "BE": "bioengineering", "Bi": "biology",
    "BEM": "business-economics-and-management", "ChE": "chemical-engineering", "Ch": "chemistry",
    "CNS": "computation-and-neural-systems", "CS": "computer-science", "EC": "economics",
    "EE": "electrical-engineering", "EAS": "engineering-and-applied-science",
    "En": "english", "ESE": "Environmental-Science-and-Engineering",
    "GPS": "geological-planetary-sciences", "H": "history", "HPS": "history-and-philosophy-science",
    "IDS": "information-and-data-sciences", "MS": "materials-science", "Ma": "mathematics",
    "ME": "mechanical-engineering", "Pl": "philosophy", "Ph": "physics", "PS": "political-science",
}
CAL_DEPT = (r"(?:ACM|Ae|An|APh|Art|Ay|BEM|BE|Bi|BMB|CE|ChE|Ch|CMS|CNS|CS|EAS|Ec|EE|En|"
            r"ESE|ES|FS|Ge|GPS|HPS|HSS|H|Hum|IDS|ISP|L|Ma|ME|MS|Mu|NB|PE|Ph|Pl|"
            r"PS|Psy|SEC|SS|VC|Wr|E|B|C|EE|NE|NS)")
CAL_CODE = re.compile(r"(?<![A-Za-z/])" + CAL_DEPT + r"(?:/" + CAL_DEPT +
                      r")*\s+\d{1,3}(?:/\d{1,3})*(?:\s?[a-fxX]{1,3})?(?!\w)")
DAR_CODE = re.compile(r"[A-Z0-9&]{2,7} \d{1,4}(?:\.\d{1,3})?[A-Z]?")
SD_CODE = re.compile(r"(?<![A-Za-z/])(?:[A-Z]{2,5}(?:/[A-Z]{2,5})*)\s+\d{1,3}[A-Z]{0,3}(?![A-Za-z0-9])")
BU_CODE = re.compile(r"(?<![A-Za-z])(?:[A-Z]{2,4} )?[A-Z]{2,5}\s+\d{3}[A-Z]?(?![A-Za-z0-9])")
YEAR = re.compile(r"(First|Second|Third|Fourth|Fifth|Sixth) Year(?: \(for (?:project|thesis)\))?|Summer", re.I)
CELL = re.compile(r"(?:(?:or|and/or|Up to) )?\d+(?:[-–]\d+)?|[-–x]")
COUNT = re.compile(r"\b(\d{1,3}) (units|courses|credits|subjects)\b", re.I)
STAGE = re.compile(r"\b(?:(?:first|second|third|fourth|fifth|sixth)[- ]year|(?:senior|sophomore|junior|freshman) year)\b", re.I)


def document(raw):
    from lxml import html
    return html.fromstring(raw.decode("utf8"))


def index_links(school, doc):
    if school == CAL:
        base = CAL_INDEX
        links = doc.xpath('//a[starts-with(@href,"/why-caltech/academics/majors-minors/")]/@href')
    elif school == DAR:
        base = DAR_INDEX
        links = doc.xpath('//a[starts-with(@href,"/en/current/orc/departments-programs-undergraduate/")]/@href')
    else:
        base = SD_INDEX
        links = [a.get("href") for a in doc.xpath('//a[@href]') if text(a).lower() == "undergraduate program"]
    return sorted(set(urljoin(base, x) for x in links))


def sd_name(p, units):
    unit = units[p["unit_ids"][0]]
    if unit == "INTERDISCIPLINARY MAJORS":
        key = next((v for k, v in INTER.items() if p["name"].removeprefix("5-year ").startswith(k)), None)
    else:
        key = SD_BRANCH.get(unit)
    if key:
        return urljoin(SD_INDEX, "../curric/" + key + ".html")
    return None


def dar_url(name):
    stem = DAR_CONTEXT.get(name, re.sub("[^a-z0-9]+", "-", name.lower()).strip("-"))
    return DAR_INDEX + stem


def without_notes(node):
    return clean(" ".join(node.xpath(".//text()[not(ancestor::sup)]")))


def reconcile(rows):
    """Compare numeric entries with the printed total. No imputation of blank cells."""
    checks = []
    for i in range(3):
        totals = [r[-1][i] for r in rows if "total" in r[2]]
        values = [r[-1][i] for r in rows if "total" not in r[2] and r[-1][i] not in {"-", "–"}]
        if (len(totals) != 1 or not values or not all(x and x.isdigit() for x in totals + values)):
            checks.append("unavailable")
        else:
            checks.append("equal" if sum(map(int, values)) == int(totals[0]) else "difference")
    return checks


def cal_grids(doc, common):
    grids = []
    for i, table in enumerate(doc.xpath("//table"), 1):
        records = table.xpath(".//tr")
        if not records or "Units per term" not in text(records[0]):
            continue
        terms = [text(n) for n in records[1].xpath("./td|./th")][-3:]
        if terms != ["1st", "2nd", "3rd"]:
            raise ValueError("changed term labels")
        headers = table.xpath("preceding::*[self::h2 or self::h3 or self::h4 or self::h5][1]")
        title = text(headers[0]) if headers else None
        if common:
            title = "Integrated Core" if "Integrated Core" in text(records[0]) else "Common first-year schedule"
        elif title and YEAR.fullmatch(title):
            title = None
        buckets = [{"year": "First Year", "header": None, "rows": []}] if common else []
        skipped = []
        for n, r in enumerate(records[2:], 3):
            cols = [without_notes(c) for c in r.xpath("./td|./th")]
            if YEAR.fullmatch(text(r)):
                buckets.append({"year": text(r), "header": n, "rows": []})
                continue
            if len(cols) < 4 or not buckets:
                skipped.append(n)
                continue
            flags = tags(" ".join(cols[:-3]))
            if "total" in " ".join(cols[:-3]).lower():
                flags.append("total")
            if r.xpath(".//sup"):
                flags.append("footnote")
            values = [x if CELL.fullmatch(x) else None for x in cols[-3:]]
            if any(v is None for v in values):
                flags.append("blank_or_unparsed")
            if any("or" in (v or "") for v in values):
                flags.append("term_options")
            codes = CAL_CODE.findall(cols[0])
            if len(codes) != 1 or not CAL_CODE.fullmatch(cols[0]):
                flags.append("review")
            buckets[-1]["rows"].append([n, codes, flags, values])
        for b in buckets:
            b["checks"] = reconcile(b["rows"])
        grids.append({"table": i, "heading": title, "term_columns": terms, "stages": buckets,
                      "unparsed_rows": skipped})
    return grids


def paragraph_codes(node, school, label):
    if school == DAR:
        values = [text(n) for n in node.xpath('.//a[contains(@class,"sc-courselink")]')]
        return [v for v in values if DAR_CODE.fullmatch(v)]
    pattern = {CAL: CAL_CODE, SD: SD_CODE, BU: BU_CODE}[school]
    ignore = {"BA", "BS", "GPA", "SAT", "ACT", "AP", "UC", "SD", "PDF", "OR"}
    if school == SD:
        ignore.update({"EBU", "SSB", "SH"})  # building abbreviations, e.g. SH 245
    return [x for x in pattern.findall(label) if x.split()[0] not in ignore]


def observations(doc, school):
    """Keep hints on native paragraph nodes, never assign a named course to a student year."""
    parent = {CAL: '//div[contains(@class,"js-sidebar-content")]', DAR: '//div[@id="main"]',
              SD: '//main[@id="main-content"]', BU: '//div[contains(@class,"content-panel")]'}[school]
    blocks = doc.xpath(parent)
    records = []
    for j, block in enumerate(blocks, 1):
        for n, item in enumerate(block.xpath('.//*[self::p or self::li][not(ancestor::table)]'), 1):
            # Exclude nested list text. Each child has its own ordinal.
            node = item
            if item.xpath(".//ul|.//ol|.//p"):
                from copy import deepcopy
                node = deepcopy(item)
                for nested in node.xpath("./ul|./ol|./p"):
                    nested.drop_tree()
            label = without_notes(node)
            courses = paragraph_codes(node, school, label)
            prompts = tags(label)
            if item.tag == "li":
                prompts.append("list")
            qty = quantity(label)
            grade = GRADE.search(label)
            gpa = GPA.search(label)
            if not courses and not (qty and (prompts or len(label) < 110)) and not grade and not gpa:
                continue
            positions = sorted({s.lower() for s in STAGE.findall(label)})
            amounts = [[int(a), b.lower()] for a, b in COUNT.findall(label)]
            records.append([j, n, courses, prompts, qty, grade[1] if grade else None,
                            gpa[1] if gpa else None, positions, amounts])
    return records
