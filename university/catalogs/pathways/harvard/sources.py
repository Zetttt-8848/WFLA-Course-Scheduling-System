"""Official handbook and directory reconciliation for concentrations, not secondary fields."""
from ...plans.collect import candidates
from ...verify import require

SCHOOL = "harvard.edu"
BOOK = "https://handbook.college.harvard.edu/sites/g/files/omnuum5551/files/2026-07/Fields%20of%20Concentration%202026-27_0.pdf"
TITLE = "Fields of Concentration"
EDITION = "2026-27"
ACCESSED = "2026-12-26"
OUE = "https://oue.fas.harvard.edu/academics/concentrations/"
CODING = {
    "Human Evolutionary Biology": ["https://heb.fas.harvard.edu/undergraduate-program"],
    "Slavic Literatures and Cultures": ["https://slavic.fas.harvard.edu/pages/academics",
                                       "https://slavic.fas.harvard.edu/pages/basic-requirements"],
}
ALIASES = {
    "Applied Mathematics": "Applied Math",
    "Germanic Languages and Literatures": "Germanic Languages and Literature",
    "History & Literature": "History and Literature",
    "Human Biology, Behavior, and Evolution": "Human Evolutionary Biology",
    "Romance Languages and Literatures": "Romance Languages and Literature",
    "Slavic Languages and Literatures": "Slavic Literatures and Cultures",
}


def page_url(printed_page):
    """Printed numbers trail PDF page numbers by one."""
    require(type(printed_page) is int and 1 <= printed_page <= 399, "page")
    return BOOK + "#page=" + str(printed_page + 1)


def link(chapters):
    directory = {p["name"]: p for p in candidates(SCHOOL)}
    found = {}
    for ch in chapters:
        heading = ch["heading"]
        if heading == "Special Concentrations":
            continue
        key = ALIASES.get(heading, heading)
        require(key in directory, f"unknown program {key}")
        found[ch["first"]] = directory[key]
    require(len(chapters) == 51 and len(found) == len(directory) == 50 and
            len({p["program_id"] for p in found.values()}) == 50, "directory mismatch")
    return found
