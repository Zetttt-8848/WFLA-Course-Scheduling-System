"""Screen published incidence data and keep incompatible populations out of school totals."""

from __future__ import annotations

from math import comb
from pathlib import Path
from urllib.parse import urlsplit

from ...baseline.replay import population
from ...campus.protocol import digest
from ..cornell_enrollment.review import build as cornell
from ..registry import allowed_url
from ..relocations.review import NONE, read, require

HERE = Path(__file__).resolve().parent
SOURCES = "920fae5b6c5bf06cd4fd755461a1f57cf297ed37c0d6b660c8d8075af39ac814"
SEARCH = "04e1dadebbb44113a0880e1386412a84ccc0ace283a8b8d880744a075df66198"
OFFICES = "6c9f2d8a8d352af5ebcec43e524eb54c24193b33b02ec90eb8e12ca9660457b5"
UNATTRIBUTED = {"unverified_files", "unattributed", "simulation", "different_population"}
ASSIGNED = {"observed_public_graph", "approval_required", "private_study", "article_only",
            "cohort_summary", "internal_report"}


def load():
    data = read(HERE / "sources.json")
    search = read(HERE / "search.json")
    offices = read(HERE.parent / "sources.json")
    require(digest(data) == SOURCES and digest(search) == SEARCH and digest(offices) == OFFICES,
            "Revisit source editions, search log and office links")
    return data, search, offices


def screen(d, log, schools):
    domains = {s["domain"] for s in schools}
    batches = log["retained_links_per_batch"]
    require(len(domains) == len(schools) and set(batches) == domains - {"cornell.edu"},
            "Cohort or batch list changed")
    require(all(type(v) is int and 0 <= v <= 11 for v in batches.values()), "Bad search window")
    require(log["date"] == d["checked"] and len(log["templates"]) == 3, "Search design changed")
    refs = d["sources"]
    urls = set()
    for source in refs.values():
        u = urlsplit(source["url"])
        require(u.scheme == "https" and u.hostname == u.netloc and not u.query and not u.fragment
                and source["url"] not in urls and source["locator"] and source["field"],
                "Check public reference")
        urls.add(source["url"])
    used = set()
    linked = {domain: [] for domain in domains}
    for key, x in d["cases"].items():
        require(x["sources"] and x["period"] and x["limit"], "Case needs scope and methods")
        used.update(x["sources"])
        if x["stage"] in UNATTRIBUTED:
            require(x["school_id"] is None, "Do not attribute a host, simulation or anonymous institution")
        else:
            require(x["school_id"] in domains and x["stage"] in ASSIGNED, "Check school identity")
            linked[x["school_id"]].append(key)
    require(used == set(refs), "References are missing or unused")
    require([k for k, x in d["cases"].items() if x["stage"] == "observed_public_graph"] == ["cornell"],
            "A new public archive needs separate release and population checks")
    return linked


def overlap(d):
    left, right, both = d["earlier"], d["later"], d["both"]
    require(all(type(v) is int and v >= 0 for v in d.values())
            and both + d["earlier_only"] == left and both + d["later_only"] == right,
            "Course overlap margins do not agree")
    union = left + right - both
    return {"union": union, "only_one": union - both, "shared": both}


def group_lower_bounds(people, groups):
    """If everyone belongs to one group, balancing group sizes minimizes within-group pairs."""
    require(type(people) is int and type(groups) is int and people >= groups > 0,
            "Expected positive, nonempty groups")
    q, r = divmod(people, groups)
    return {"minimum_largest_group": q + int(r > 0),
            "minimum_group_pairs": (groups - r) * comb(q, 2) + r * comb(q + 1, 2)}


def reconcile(cases):
    obs = {k: x["values"] for k, x in cases.items()}
    g = cornell()["aggregate"]["level0"]
    require(obs["cornell"] == {"people": g["people"], "class_nodes": g["classes"],
                               "registrations": g["registrations"]}, "Recheck the public graph")
    h, a, m, b = (obs[k] for k in ("harvard", "ease", "mic", "berkeley"))
    require(a["participants"] + a["other_students"] == a["sample"], "Check the EASE participant table")
    require(m["people"] > 1 and 0 <= m["undirected_pairs"] <= comb(m["people"], 2),
            "Invalid student-pair graph")
    require(b["course_ids_before"] >= b["course_ids_after"] > 0, "Recheck Berkeley course count")
    return {
        "harvard_course_comparison": {k: overlap(h[k]) for k in ("raw_2014", "clean_2014")},
        "uci_ease_conditional": {
            **group_lower_bounds(a["participants"], a["groups"]),
            "sample_share_tenths": (2000 * a["participants"] + a["sample"]) // (2 * a["sample"]),
        },
        "michigan_possible_student_pairs": comb(m["people"], 2),
        "berkeley_course_ids_removed": b["course_ids_before"] - b["course_ids_after"],
    }


def build():
    d, log, offices = load()
    schools = population()
    require(set(offices) == {s["domain"] for s in schools}, "Office coverage differs from the roster")
    linked = screen(d, log, schools)
    rows = []
    for s in schools:
        k = s["domain"]
        refs = [{"url": r["url"], "channel": r["channel"]} for r in offices[k] if r["kind"] == "student"]
        require(refs and all(allowed_url(k, r["url"]) for r in refs), "Invalid campus office")
        retained = log["retained_links_per_batch"].get(k)
        queries = [] if retained is None else [
            t.format(school=s["en"].replace(" - ", ", "), domain=k) for t in log["templates"]]
        rows.append(dict(school_id=k, name=s["en"], student_offices=refs, cases=linked[k],
                         queries=queries, retained_links=retained,
                         public_graph_reviewed="cornell" in linked[k], full_request_archive_verified=False,
                         status="reference_only", evidence_type="real_partial", holdout_eligible=False, **NONE))
    return dict(schema=d["schema"], checked=d["checked"], source_digest=SOURCES, search_digest=SEARCH,
                offices_digest=OFFICES, school_count=len(rows), rows=rows, observations=d["cases"],
                sources=d["sources"], derived=reconcile(d["cases"]), evidence_type="real_partial",
                status="reference_only", holdout_eligible=False, **NONE)


def progress_rows():
    x = build()
    for r in x["rows"]:
        yield dict(school_id=r["school_id"], term="review-" + x["checked"],
                   scenario_id="enrollment_archive_screen", run_id=x["schema"],
                   coverage={"cases": r["cases"], "public_graph_reviewed": r["public_graph_reviewed"],
                             "complete_request_archive_verified": False, "search_batch": bool(r["queries"])},
                   evidence_type=x["evidence_type"], status=x["status"],
                   blocker="no_verified_complete_student_request_archive", **NONE,
                   artifact_path="university/provenance/archive_screen/README.md")
