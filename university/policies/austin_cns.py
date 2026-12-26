"""UT Austin CNS 2026–28 advising maps. Sample terms are not registration requests."""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

FILE = Path(__file__).with_name("austin_cns_plans.json")
HASH = "1e4932b4d27f1e68734f128c919b12c5fda7f016619c405ccf1050e98b93c10c"
INDEX = "https://cns.utexas.edu/academics/departments-schools/computer-science"
LABELS = {
    "bsa": "BSA Computer Science",
    "bs": "BS Computer Science · Option 1",
    "turing": "BS Computer Science · Option 2 Turing Scholars",
    "honors": "BS Computer Science · Option 3 Honors",
    "integrated": "BS/MS Computer Science · Option 4, undergraduate portion",
    "business": "Business Honors + Computer Science",
    "history": "History + Computer Science",
    "linguistics": "Linguistics + Computer Science",
    "neuroscience": "Neuroscience + Computer Science",
}


def _read():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    # Verify normalized JSON, independent of checkout line endings.
    serialized = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode()
    if sha256(serialized).hexdigest() != HASH or data["index"] != INDEX:
        raise ValueError("CNS advising projection changed")
    return data


def plans():
    return {p["id"]: {**p, "name": LABELS[p["id"]]} for p in _read()["plans"]}


def term(plan, year, season="fall"):
    """A sample term. Slot units are printed string ranges, not selected-course credits."""
    if type(year) is not int or year not in range(1, 5):
        raise ValueError("Expected undergraduate year 1–4")
    for block in plans()[plan]["terms"]:
        if block["year"] == year and block["season"] == season:
            return block
    raise KeyError((plan, year, season))


def _sum(items):
    return [sum(int(s["units"].split("-")[j]) for s in items) for j in (0, -1)]


def _has_offer(slot, available):
    if "codes" not in slot:
        return False
    decide = all if slot["mode"] == "all" else any
    return decide(c in available for c in slot["codes"])


def _checked_index(rows):
    by_course = defaultdict(list)
    used = set()
    for record in rows:
        u = record["unique"]
        if u in used:
            raise ValueError("Duplicate printed number")
        used.add(u)
        if record["rank"] in ("lower", "upper"):
            by_course[record["course"]].append(u)
    return dict(by_course)


def matches(rows):
    """Match exact fall codes, never categories, aliases, or topic/suffix approximations."""
    available = _checked_index(rows)
    for key, plan in plans().items():
        for block in plan["terms"]:
            if block["season"] != "fall":
                continue
            slots = []
            for item in block["slots"]:
                offers = {c: available.get(c, []) for c in item.get("codes", [])}
                slots.append(dict(**item, printed_numbers=offers, has_code_match=_has_offer(item, available)))
            yield dict(plan=key, year=block["year"], source=plan["source"], units=block["units"],
                       slots=slots, fully_named=all(s["has_code_match"] and not s.get("condition") for s in slots),
                       confirmed_request=None, eligibility=None, capacity=None)


def match_summary(rows):
    fall = list(matches(rows))
    code_space = {code for b in fall for s in b["slots"] for code in s["printed_numbers"]}
    all_numbers = {u for b in fall for s in b["slots"] for ids in s["printed_numbers"].values() for u in ids}
    absent = {c for b in fall for s in b["slots"] for c, v in s["printed_numbers"].items() if not v}
    return dict(fall_code_labels=len(code_space), unobserved_labels=sorted(absent),
                observed_numbers=len(all_numbers),
                fully_named_terms=[[b["plan"], b["year"]] for b in fall if b["fully_named"]])


def verify_folder(folder):
    """Check original edition and source lines. Only official PDFs obtained by the user."""
    import pymupdf
    verified = 0
    for p in plans().values():
        binary = (Path(folder) / p["source"].rsplit("/", 1)[1]).read_bytes()
        if sha256(binary).hexdigest() != p["sha256"]:
            raise ValueError("Source edition changed")
        with pymupdf.open(stream=binary, filetype="pdf") as doc:
            pages = [[" ".join(s.split()).replace("–", "-") for s in page.get_text().splitlines()]
                     for page in doc]
        for block in p["terms"]:
            if pages[block["page"] - 1][block["line"] - 1] != f"Total {block['units']} hours":
                raise ValueError("Term value changed")
            for slot in block["slots"]:
                line = pages[slot["page"] - 1][slot["line"] - 1]
                if not re.fullmatch(re.escape(slot["units"]) + r" hours?", line, re.I):
                    raise ValueError("Slot value changed")
                verified += 1
    return verified


def summary():
    data = list(plans().values())
    terms = [t for p in data for t in p["terms"]]
    slots = [s for t in terms for s in t["slots"]]
    return dict(paths=len(data), terms=len(terms), term_breakdown=dict(Counter(t["season"] for t in terms)),
                slots=len(slots), modes=dict(Counter(s["mode"] for s in slots)),
                conditional_rows=sum("condition" in s for s in slots),
                credit_variances=[[p["id"], t["year"], t["season"]] for p in data for t in p["terms"]
                                  if _sum(t["slots"]) != [int(t["units"].split("-")[j]) for j in (0, -1)]],
                actual_enrollment=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_cns_cs_planning",
               run_id="austin-cns-p84-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_CNS.md", status="reference_only",
               blocker="advising_map_without_assignment_demand_entitlement_or_seats", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
