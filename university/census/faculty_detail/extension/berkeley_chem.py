"""UC Berkeley CHEM Spring 2026: shared secondary rosters and conditional overlap bounds."""
from __future__ import annotations

from collections import Counter, defaultdict, deque
from datetime import date
from itertools import combinations, product
from time import sleep

from ..common import check, digest, source_record
from . import berkeley_sections as b
from .audit import cli, progress, read

FILE = "berkeley_chem.json"
A, L = "CHEM 1A", "CHEM 1AL"
KIND = {A: "DIS", L: "LAB"}
SAMPLES = {A: "20905", L: "20913"}
SECTIONS = ("001", "002")
META = {
    "school_id": "berkeley.edu", "term": "Spring 2026", "source": "UC Berkeley Class Search",
    "selection": "CHEM 1A and 1AL, lecture 001 and 002, their linked sections and every child's public page. Reverse-panel sample per course.",
    "unit": "Post-term section enrollment margins. Each component counted once by class number. No student-level observations.",
    "reverse_check": SAMPLES,
    "limits": ["actual registrations common to both courses", "number with prior passing grade", "other requested courses",
               "student-level eligibility", "major and year", "campus travel", "holidays", "effective seat limits", "faculty availability"],
}


def url(code, section):
    return b.BASE + "content/2026-spring-" + code.lower().replace(" ", "-") + "-" + section + "-lec-" + section


def collect():
    f, sources = {}, {}
    for code in KIND:
        for sec in SECTIONS:
            key = code + "-" + sec
            link = url(code, sec)
            row, raw, h = b.main_page(link)
            entry = f[key] = {"class": row}
            if code == L:
                notes = b.clean(h.select_one("#section-class-notes"))
                for phrase in ("Co-enrollment or a previous passing grade in Chem 1A is required",
                               "will not be able to join the Chem 1AL waitlist",
                               "enrolled in (not waitlisted for) Chem 1A, or have previously passed Chem 1A"):
                    check(phrase in notes, "CHEM 1AL co-requisite")
                entry["requirement"] = {"companion": A, "one_of": ["prior_pass", "concurrently_enrolled"],
                                        "applies_to_waitlist": True, "companion_waitlist_sufficient": False}
            sources[key] = source_record(link, raw, entry)
            sleep(.85)
            panel = key + " panel"
            f[panel], sources[panel] = b.associated(row)
            sleep(.85)
        for linked in f[code + "-001 panel"]:
            number = linked["class_number"]
            row, raw, h = b.main_page(linked["url"])
            f[number] = row
            sources[number] = source_record(row["url"], raw, row)
            sleep(.85)
            if number == SAMPLES[code]:
                f[code + " reverse"], sources[code + " reverse"] = b.associated(row)
                sleep(.85)
    return {**META, "facts": f, "sources": sources, "controls": controls(f)}

def course_groups(f, code):
    primaries = [f[code + "-" + x]["class"] for x in SECTIONS]
    children = [f[item["class_number"]] for item in f[code + "-001 panel"]]
    return primaries, children


def conflict(x, y):
    """Recurring meetings within the printed ranges. No holidays, commute or actual attendance inferred."""
    for a, c in product(x["meetings"], y["meetings"]):
        if max(a["start"], c["start"]) >= min(a["end"], c["end"]):
            continue
        lo, hi = max(a["first"], c["first"]), min(a["last"], c["last"])
        first = date.fromisoformat(lo)
        width = (date.fromisoformat(hi) - first).days
        if any(("MTWRFSU".index(day) - first.weekday()) % 7 <= width for day in set(a["days"]) & set(c["days"])):
            return True
    return False


def index(f):
    parent, sections = {}, {}
    for code in KIND:
        lectures, children = course_groups(f, code)
        first = f[code + "-001 panel"]
        check(first == f[code + "-002 panel"], "Lectures must point to identical secondary panels")
        for sec, lec in zip(SECTIONS, lectures, strict=True):
            check(lec["section"] == sec and lec["kind"] == "LEC" and lec["url"] == url(code, sec), "Lecture source")
            check(lec["units"] == (3 if code == A else 2), "Course units")
        for page, linked in zip(children, first, strict=True):
            b.crosscheck(page, linked)
            check(page["kind"] == KIND[code] and page["url"] == linked["url"], "Child check")
        for row in lectures + children:
            ccn = row["class_number"]
            b.validate_row(row)
            check(row["course"] == code and row["term"] == META["term"] and ccn not in sections, "Class identity")
            check(row["enrolled"] + row["open"] == row["limit"], "Seat arithmetic")
            check(row["meetings"] and all(m["first"] and m["last"] and m["days"] and m["start"] is not None
                                          and m["start"] < m["end"] for m in row["meetings"]), "Missing dates or times")
            sections[ccn] = row
            parent[ccn] = [p["class_number"] for p in lectures] if row["kind"] != "LEC" else [ccn]
        reverse = f[code + " reverse"]
        check({r["class_number"] for r in reverse} == {r["class_number"] for r in lectures + children} - {SAMPLES[code]},
              "Reverse associated sections")
        for linked in reverse:
            b.crosscheck(sections[linked["class_number"]], linked)
        check(sum(x["enrolled"] for x in lectures) == sum(x["enrolled"] for x in children), "Enrollment conservation")
    return sections, parent


def network(f):
    """Path order: 1A lecture, 1AL lab in/out, 1A discussion in/out, 1AL lecture."""
    a, dis = course_groups(f, A)
    l, lab = course_groups(f, L)
    # Non-neighbours on every path must be mutually compatible. Fail closed if the design changes.
    for left, right in [(a, dis), (l, lab), (a, l)]:
        check(not any(conflict(x, y) for x, y in product(left, right)), "Need an additional non-neighbor constraint")
    cap, excluded = {}, {}
    m = 1 + min(sum(r["enrolled"] for r in lects) for lects in (a, l))
    for row in a:
        cap["source", row["class_number"]] = row["enrolled"]
    for row in lab + dis:
        ccn = row["class_number"]
        cap[ccn, ccn + "+"] = row["enrolled"]
    for row in l:
        cap[row["class_number"], "sink"] = row["enrolled"]
    for label, left, right in [("1A lecture vs lab", a, lab), ("lab vs discussion", lab, dis),
                               ("discussion vs 1AL lecture", dis, l)]:
        excluded[label] = []
        for i, j in product(left, right):
            x, y = i["class_number"], j["class_number"]
            if conflict(i, j):
                excluded[label].append([x, y])
            else:
                cap[x if i["kind"] == "LEC" else x + "+", y] = m
    return cap, excluded


def path(cap):
    seen, queue = {"source": None}, deque(["source"])
    outgoing = defaultdict(list)
    for (a, c), qty in cap.items():
        if qty > 0:
            outgoing[a].append(c)
    while queue and "sink" not in seen:
        a = queue.popleft()
        for c in outgoing[a]:
            if c not in seen:
                seen[c] = a
                queue.append(c)
    if "sink" not in seen:
        return [], sorted(seen)
    vertices = ["sink"]
    while vertices[-1] != "source":
        vertices.append(seen[vertices[-1]])
    order = vertices[::-1]
    return list(zip(order, order[1:])), None


def maximum(cap):
    """Integral augmentations, then decompose into anonymous co-registration counts."""
    residual = cap.copy()
    while True:
        edges, reachable = path(residual)
        if not edges:
            break
        add = min(residual[e] for e in edges)
        for i, j in edges:
            residual[i, j] -= add
            residual[j, i] = residual.get((j, i), 0) + add
    flow = {e: n-residual[e] for e, n in cap.items()}
    paths = []
    while True:
        edges, _ = path(flow)
        if not edges:
            break
        count = min(flow[e] for e in edges)
        for e in edges:
            flow[e] -= count
        # Reorder the four IDs into course pairs for the assignment checker.
        paths.append({"classes": [edges[i][1] for i in [0, 3, 5, 1]], "count": count})
    check(not any(flow.values()), "Incomplete flow decomposition")
    return paths, reachable


def complete_witness(f, paths):
    """Attach all unpaired course registrations to a lecture and a component exactly once."""
    groups = list(paths)
    used = Counter()
    for row in groups:
        for key in row["classes"]:
            used[key] += row["count"]
    for code in KIND:
        roots, sections = course_groups(f, code)
        for a, c in product(roots, sections):
            i, j = a["class_number"], c["class_number"]
            n = min(a["enrolled"]-used[i], c["enrolled"]-used[j])
            if n > 0:
                groups.append({"classes": [i, j], "count": n})
                used[i] += n
                used[j] += n
    return groups

def verify_assignments(f, groups):
    """Recount every CCN and all within-group clock pairs, without using any flow paths."""
    lookup, parent = index(f)
    observed = Counter()
    overlap = singles = prior = 0
    for item in groups:
        keys, n = item["classes"], item["count"]
        check(type(n) is int and n > 0 and all(c in lookup for c in keys), "Class code or count")
        shape = [(lookup[c]["course"], lookup[c]["kind"]) for c in keys]
        x, y = [(A, "LEC"), (A, "DIS")], [(L, "LEC"), (L, "LAB")]
        check(shape in (x, y, x + y), "Incomplete or duplicate registration")
        if "units" in item or "prior_pass_assumed" in item:
            check(item.get("units") == sum(lookup[key]["units"] for key in keys[::2]), "Wrong units")
            check(item.get("prior_pass_assumed") is (shape == y), "Prior pass needed only for standalone 1AL")
        for lecture, secondary in zip(keys[::2], keys[1::2], strict=True):
            check(lecture in parent[secondary], "Association not available")
        for left, right in combinations(keys, 2):
            check(not conflict(lookup[left], lookup[right]), "Overlapping component times")
        for key in keys:
            observed[key] += n
        if shape == x + y:
            overlap += n
        elif shape == x:
            singles += n
        else:
            prior += n
    check(all(observed[k] == r["enrolled"] for k, r in lookup.items()), "Class margins not reproduced")
    return {"paired": overlap, "1A_only": singles, "1AL_only_requires_previous_pass": prior}


def check_cut(f, side, value):
    cap, _ = network(f)
    left = set(side)
    check("source" in left and "sink" not in left and left <= {v for e in cap for v in e}, "Invalid source side")
    check(sum(n for (u, v), n in cap.items() if u in left and v not in left) == value, "Cut and witness disagree")


def controls(f):
    rows, _ = index(f)
    ledgers = {}
    for code in KIND:
        primary, secondary = course_groups(f, code)
        totals = [{key: sum(r[key] for r in items) for key in b.NUMERIC} for items in (primary, secondary)]
        ledgers[code] = {"lecture": totals[0], "secondary": totals[1], "shared_secondary_sections": len(secondary)}
    cap, blocked = network(f)
    positive, cut = maximum(cap)
    top = complete_witness(f, positive)
    hi, lo = verify_assignments(f, top), verify_assignments(f, complete_witness(f, []))
    check_cut(f, cut, hi["paired"])
    a, dis = course_groups(f, A)
    l, lab = course_groups(f, L)
    combos = len(a)*len(dis)*len(l)*len(lab)
    feasible = sum(all(not conflict(x, y) for x, y in combinations(q, 2)) for q in product(a, dis, l, lab))
    return {"layers": ledgers, "class_numbers": len(rows), "time_excluded_edges": blocked,
            "unweighted_component_combinations": combos, "clock_compatible_combinations": feasible,
            "maximum_assignment": top, "cut_source_side": cut, "minimum_counts": lo, "maximum_counts": hi,
            "true_common_students": None}


def validate(d):
    f, sources = d["facts"], d["sources"]
    check(all(d[k] == v for k, v in META.items()), "Snapshot scope")
    urls = {}
    for code in KIND:
        for sec in SECTIONS:
            key = code + "-" + sec
            urls[key] = url(code, sec)
            urls[key + " panel"] = f[key]["class"]["associated_url"]
        for item in f[code + "-001 panel"]:
            urls[item["class_number"]] = item["url"]
        urls[code + " reverse"] = f[SAMPLES[code]]["associated_url"]
    check(set(urls) == set(f) == set(sources), "Source list")
    for key, link in urls.items():
        check(sources[key]["url"] == link and sources[key]["selected_sha256"] == digest(f[key]), "Source " + key)
    c = d["controls"]
    check(verify_assignments(f, c["maximum_assignment"]) == c["maximum_counts"], "Maximum counts")
    check_cut(f, c["cut_source_side"], c["maximum_counts"]["paired"])
    check(c == controls(f), "Snapshot accounting")
    return [{"term": d["term"], "class_numbers": c["class_numbers"], "courses": len(KIND),
             "reported_course_registrations": {k: v["lecture"]["enrolled"] for k, v in c["layers"].items()},
             "verified_cross_course_students": None}]

def class_rows():
    d = read(FILE)
    validate(d)
    rows, parent = index(d["facts"])
    for key, r in rows.items():
        yield {**r, "school_id": d["school_id"], "candidate_lectures": parent[key],
               "effective_capacity": None, "observed_person_intersection": None}


def anonymous_model(overlap):
    """Produce one compatible grouped simulation for a requested overlap, never an observed person-level match."""
    d = read(FILE)
    validate(d)
    f, c = d["facts"], d["controls"]
    check(type(overlap) is int and 0 <= overlap <= c["maximum_counts"]["paired"], "Outside conditional overlap range")
    paired, left = [], overlap
    for r in c["maximum_assignment"]:
        if left and len(r["classes"]) == 4:
            take = min(r["count"], left)
            paired.append({"classes": r["classes"], "count": take})
            left -= take
    groups = complete_witness(f, paired)
    lookup, _ = index(f)
    for group in groups:
        group["prior_pass_assumed"] = lookup[group["classes"][0]]["course"] == L
        group["units"] = sum(lookup[key]["units"] for key in group["classes"][::2])
    counts = verify_assignments(f, groups)
    check(counts["paired"] == overlap, "Requested overlap")
    return {"school_id": d["school_id"], "term": d["term"], "evidence_type": "public_simulation",
            "counts": counts, "groups": groups, "true_common_students": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_chem_lecture_component_margins", FILE,
                        "historical_class_aggregates_only_synthetic_joint_witnesses_not_real_student_pairs")


if __name__ == "__main__":
    cli(FILE, validate, collect)
