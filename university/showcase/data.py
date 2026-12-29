"""Derive the public explorer strictly from versioned, shareable aggregate evidence.

A fixed set of identifiers in the archive gives two *illustrations*. Every registered
discussion cancellation and every target university is represented in the explorer.
No term upload, local solver state, alternate data source, or individual ID is read
into the exported data.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from itertools import product
import json
from pathlib import Path
from urllib.parse import urlsplit

from ..baseline.replay import population
from ..berkeley.econ_grid import DESIGN, cases, evidence
from ..campus.protocol import at_least, scenarios
from ..campus.runner import read
from ..catalogs.pathways.reach14 import decisions
from ..catalogs.pathways.reach15 import decisions as followup
from ..catalogs.pathways.recovery import coverage
from ..ledger import lines
from . import reviews
from . import sources as campus_sources
from .architecture import profiles as architecture_profiles

ROOT = Path(__file__).resolve().parents[1]
DIR_VERSION = "recovery"
BASE = "berkeley-economics-"
# Never infer assignment for an untested parameter combination, even on a page preview.
MODES = ("v2-withdrawn", "v2-local", "v2-global", "v2a-target95", "v2a-target100",
         "v2d-eight-95", "v2d-eight-100")
RUNS = {BASE + key for key in MODES}
HEADERS = (
    "affected", "local", "global", "moved", "new", "upper", "bound_reason",
    "local_low", "global_low", "max_with_extra", "as_is", "withdrawn_low",
    "r95", "extra95", "low95", "harm95", "ease95", "days95",
    "r100", "extra100", "low100", "harm100", "ease100", "days100",
)
CAUSES = ("no_exposure", "seat_shortfall", "timing_or_walk", "not_proven_below", "linked_demand")
HIGHLIGHT = ("econ-050-walk15-isolate", "26166")
OTHER = ("econ-050-walk00-isolate", "21857")
LIMIT = ("econ-000-walk00-isolate", "21858")
EMPTY = ("econ-000-walk00-isolate", "21890")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def link(value):
    # Active research tools use no links, files or network from the browser. Links
    # below are ordinary, opt-in citations, with no embedded credentials.
    u = urlsplit(value)
    require(u.scheme == "https" and u.hostname and not u.username and not u.password, "Bad reference URL")
    return value


def study():
    """Keep the complete, unaudited campus denominator separate from all model runs."""
    gaps = defaultdict(set)
    selected = defaultdict(dict)
    for line in lines():
        if '"real_full"' not in line and BASE + 'v2' not in line:
            continue
        r = json.loads(line)
        domain = r["school_id"]
        if r["evidence_type"] == "real_full":
            require(r["status"] == "unverified" and r["run_id"] == "evidence-gap-v1" and
                    r["term"] == DESIGN["term"] and all(r[k] is None for k in
                    ("N", "K", "pass_95", "hard_violations")), "Refresh full-campus reporting")
            require(r["scenario_id"] not in gaps[domain], "Duplicate real scenario")
            gaps[domain].add(r["scenario_id"])
        elif r["run_id"] in RUNS:
            require(domain == DESIGN["school_id"] and r["term"] == DESIGN["term"]
                    and r["evidence_type"] == "public_simulation" and r["pass_95"] is None
                    and r["status"] == "simulation_checked" and r["hard_violations"] == 0
                    and r["newly_unserved"] == 0 and r["coverage"]["timely"] is True,
                    "Scenario outside the verified scope")
            tag, ccn = r["scenario_id"].rsplit("-cancel-", 1)
            bucket = selected[tag, ccn]
            key = r["run_id"][len(BASE):]
            require(key not in bucket, "Duplicate policy")
            bucket[key] = r
    return gaps, selected


def program_reviews(snapshot):
    """Publish only credited links and bounded observations, preserving unresolved entries."""
    rows = decisions.index()
    checked = followup.verify()
    previous = read(coverage.baseline.SNAPSHOT)
    school_plans = architecture_profiles(previous)
    changes = reviews.rechecks(snapshot, {pid for pid, r in checked.items() if not r["references"]}, link)
    notes = read(ROOT / "showcase" / "program_notes.json")
    require(set(notes) == set(rows) and school_plans.keys() <= rows.keys() and
            checked.keys() == {k for k, r in rows.items() if not r["references"]} and
            followup.summary(checked) == previous["added_program_editions"], "Refresh the program notes")
    result = defaultdict(list)
    periods = {"current": "Fall 2026 or 2026–27", "historical": "Earlier edition",
               "cohort": "Entry cohort", "future": "Future program", "undated": "Undated"}
    for pid, original in rows.items():
        item = {**original, **checked.get(pid, {})}
        require(all(item[k] == original[k] for k in ("name", "school_id", "program_id", "url")),
                "Review does not match the admission ID")
        refs = []
        for ref in item["references"]:
            edition = ref["edition"]
            label = periods[ref["period"]]
            if edition:
                edition = edition.replace("-fall-onward", " fall onward").replace("-fall", " fall").replace("-spring", " spring")
                label = (label + " · " if ref["period"] != "current" else "") + edition
            refs.append(dict(url=link(ref["url"]), period=ref["period"], edition=ref["edition"],
                             label=label, codes=ref["codes"] if "named_list" in ref["metrics"] else [],
                             sample=ref["sample"] if "sample" in ref["metrics"] else []))
        require(bool(notes[pid]) and bool(refs) == (item["status"] == "linked"), "Review scope changed")
        duplicate = sum(other["school_id"] == item["school_id"] and other["name"] == item["name"]
                        for other in rows.values()) > 1
        name = item["name"] + (" · " + (item["degree"] or item["identity"]) if duplicate else "")
        record = dict(id=pid, name=name, directory=link(item["url"]), status=item["status"],
                      caption=notes[pid], references=refs)
        if pid in checked:
            review = checked[pid]["review"]
            record["caption"] = review["note"]
            if not refs:
                record["candidate"] = dict(url=link(review["url"]), access=review["access"])
        if pid in changes:
            reviews.annotate(record, changes[pid])
        if pid in school_plans:
            plan = school_plans[pid]
            link(plan["source"])
            if seasonal := plan.get("fall"):
                for key in ("source", "policy", "bands"):
                    link(seasonal[key])
                for row in seasonal["examples"]:
                    link(row["url"])
            record["semester_check"] = plan
        result[item["school_id"]].append(record)
    grouped = {domain: sorted(group, key=lambda x: (x["name"].casefold(), x["id"]))
               for domain, group in result.items()}
    review = reviews.summarize(grouped)
    require(review["reviewed"] - review["linked"] == snapshot["directory"]["no_link_in_scope"],
            "Remaining gaps do not match the published directory")
    return grouped, review


def directory(gaps):
    notes, atlas = campus_sources.build(link)
    ranks, requests, rank_review, request_review = reviews.campus_evidence(link)
    people = {d["school_id"]: d for d in read(ROOT / "census" / "institutions.json")}
    calendar = read(ROOT / "policies" / "profiles.json")
    sources = coverage.verify()
    by_id = {d["school_id"]: d for d in sources["schools"]}
    programs, cohort = program_reviews(sources)
    require(programs.keys() <= by_id.keys(), "Unknown program campus")
    university = {s["domain"]: s["en"] for s in population()}
    required = set(scenarios())
    require(set(gaps) == set(university) == set(people) == set(calendar) == set(by_id) == set(notes)
            == set(ranks) == set(requests)
            and atlas["term"] == DESIGN["term"],
            "Targets do not match")
    schools = []
    for domain, name in sorted(university.items(), key=lambda item: item[1]):
        require(gaps[domain] == required, "Missing institutional evaluation row")
        site, stats, paths = calendar[domain], people[domain], by_id[domain]
        term = site["calendar"]
        link_ids = dict.fromkeys([term["source"], term.get("last_source", term["source"])])
        counts = paths["counts"]
        note = notes[domain]
        require(note["unit"] == str(stats["unitid"]) and term["first"] and
                all("2026-08-01" <= d <= "2026-12-31" for d in (term["first"], term["last"]) if d)
                and (not term["last"] or term["last"] >= term["first"]),
                "Review the campus identity or date-axis bounds")
        require(site["term"] == DESIGN["term"] and site["system"] in {"semester", "quarter"}
                and 0 <= counts["evidence"] <= paths["primary"] and
                counts["evidence"] + counts["no_link_in_scope"] == paths["primary"],
                "Campus scope changed")
        schools.append(dict(id=domain, name=name, system=site["system"], ranking=ranks[domain],
            request=requests[domain], named=counts["named_list"], year_code=counts["sample_with_year_code"],
            first=term["first"], last=term["last"], status=term["status"],
            calendar=[link(site["sources"][key]["url"]) for key in link_ids],
            unit=stats["unitid"], state=stats["state"], city=stats["city"],
            enrollment_year=stats["enrollment_year"], undergrads=stats["undergraduates"],
            staff_year=stats["staff_year"], instructors=stats["instructional_total"],
            entries=paths["primary"], links=counts["evidence"], samples=counts["sample"],
            four_year=counts["sample_with_four_year_codes"], real_rate=None, timing=note["timing"],
            pages=note["pages"], need=note["need"], formal=note["formal"], programs=programs.get(domain, [])))
    require(sum(s["entries"] for s in schools) == sources["directory"]["primary"],
            "Directory denominator changed")
    for name, metric in zip(("links", "named", "samples", "year_code", "four_year"), coverage.METRICS, strict=True):
        values = [s[name] for s in schools if s[name] is not None]
        require(sources["summary"][metric] == dict(checked_schools=len(values),
                positive_schools=sum(n > 0 for n in values), program_ids=sum(values)), "Directory totals changed")
    return dict(schools=schools, directory=DIR_VERSION, atlas=atlas, term=DESIGN["term"],
                ranking=rank_review, request_review=request_review,
                directory_counts=dict(schema=sources["schema"], listed=sources["directory"]["primary"],
                                      mixed_editions=True, current_count=None, metrics=sources["summary"]),
                added_program_editions=sources["added_program_editions"], review_cohort=cohort,
                scenarios=sorted(required), unverified=sum(map(len, gaps.values())))


def summarize(rows, case, course):
    """Recompute consistency, denominator, target, timing and cross-policy checks."""
    require(set(rows) == set(MODES), "Incomplete policy group")
    off, local, broad = [rows[x] for x in MODES[:3]]
    total, affected, prior = case["N"], off["affected"], off["coverage"]["prior_K"]
    require(0 <= affected <= prior <= total and off["recovered"] == 0, "Invalid exposure")
    for r in rows.values():
        require(r["affected"] == affected and r["N"] == total and 0 <= r["recovered"] <= affected
                and prior - affected + r["recovered"] + r["coverage"].get("new_complete", 0)
                == r["K"] <= total, "Wrong restoration denominator")
    for r in (off, local, broad):
        d = r["coverage"]
        require(d["course"] == course and d["prior_K"] == prior and
                d["overall_95"] == at_least(r["K"], total) and
                0 <= d["unrelated_moved"] <= prior - affected and d["stable"],
                "Invalid pre-event comparison")
    gc, lc = broad["coverage"], local["coverage"]
    require(not lc["new_complete"] and not lc["unrelated_moved"]
            and local["recovered"] <= broad["recovered"] <= gc["restored_upper"] <= affected,
            "Invalid original-resource ceiling")
    capacity = rows["v2a-target95"]["coverage"]
    values = [affected, local["recovered"], broad["recovered"],
              gc["unrelated_moved"], gc["new_complete"], gc["restored_upper"],
              CAUSES.index(gc["reason"]), lc["below"], gc["below"], capacity["physical_max"],
              capacity["without_approval"], off["coverage"]["below"]]
    for goal in (95, 100):
        paid, guarded = rows[f"v2a-target{goal}"], rows[f"v2d-eight-{goal}"]
        a, c = paid["coverage"], guarded["coverage"]
        recovery = paid["recovered"]
        limit = at_least(recovery, affected, goal)
        require(a["course"] == course and a["prior_K"] == prior
                and a["without_approval"] == capacity["without_approval"]
                and a["physical_max"] == capacity["physical_max"]
                and a["without_approval"] <= recovery <= a["physical_max"] <= affected
                and a["attainable"] is limit and c["attainable"] is limit
                and a["need"] == (affected * goal + 99) // 100
                and a["actual_extra"] == recovery - a["without_approval"] == c["added"]
                and a["minimum_added"] == (a["actual_extra"] if limit else None)
                and a["below"] == c["below"] and paid["K"] == guarded["K"]
                and recovery == guarded["recovered"] and 0 <= c["harmed"] <= c["before_harmed"] <= recovery
                and 0 <= c["more_days"] <= recovery, "Changed seat approval or personal protection")
        values.extend([recovery, a["actual_extra"], a["below"], c["before_harmed"],
                       c["harmed"], c["more_days"]])
    require(len(values) == len(HEADERS), "Archive header mismatch")
    return prior, values


def matrix(selected):
    all_cases = list(cases())
    labels = evidence()[0]
    discussions = [s for s in labels.values() if s["component"] == "DIS"]
    discussions.sort(key=lambda x: (x["course"], x["section"], x["ccn"]))
    scope = set(product((x["scenario_id"] for x in all_cases), (x["ccn"] for x in discussions)))
    require(set(selected) == scope, "Unexpected cancellation set")
    classes = [dict(id=d["ccn"], course=d["course"], section=d["section"],
                    url=link(d["source"])) for d in discussions]
    panels = []
    for case in all_cases:
        base = set()
        rows = []
        for section in classes:
            group = selected[case["scenario_id"], section["id"]]
            prior, row = summarize(group, case, section["course"])
            base.add(prior)
            rows.append(row)
        require(len(base) == 1, "Baseline varies within one condition")
        panels.append(dict(id=case["scenario_id"], walk=case["gap"], share=case["pair_share"],
                           room=case["policy"], paired=case["paired"], n=case["N"],
                           complete=base.pop(), rows=rows))
    return dict(panels=panels, sections=classes, headers=list(HEADERS), reasons=list(CAUSES),
                events=len(scope), evidence_type="public_simulation", pass_95=None)


def pick(m, key):
    panel = next(p for p in m["panels"] if p["id"] == key[0])
    idx = next(i for i, x in enumerate(m["sections"]) if x["id"] == key[1])
    return panel, dict(zip(m["headers"], panel["rows"][idx], strict=True))


def overview(m):
    rows = [dict(zip(m["headers"], r, strict=True))
            for p in m["panels"] for r in p["rows"] if r[0]]
    totals = {k: sum(at_least(r[k], r["affected"]) is True for r in rows)
              for k in ("local", "global", "r95")}
    return dict(exposed=len(rows), empty=m["events"] - len(rows),
                short=len(rows) - totals["r95"], **totals)


def one_person(m):
    """Independently replay all twelve solutions shown in the full desk before export."""
    from ..web.economics import project
    data = project(*HIGHLIGHT, 95)
    states = {item["mode"]: item for item in data["strategies"]}
    panel, row = pick(m, HIGHLIGHT)
    require(data["N"] == panel["n"] and data["K"] == panel["complete"]
            and data["affected"] == row["affected"] and data["real_full"] is None,
            "Illustration does not belong to matrix")
    seats = row["extra95"]
    listings = {}
    for mode in ("approval", "nine", "eight"):
        s = states[mode]
        require(s["hard_violations"] == 0 and s["extra"] == seats and s["recovered"] == row["r95"]
                and not s["lost"] and not s["moved"], "Changed exposure or cost")
        listings[mode] = {c["sid"]: c for c in s["changes"] if c["direct"] and c["now"]}
    require(listings["approval"].keys() == listings["nine"].keys() == listings["eight"].keys()
            and len(listings["eight"]) == row["r95"], "Inconsistent roster")
    chosen = min(listings["eight"])
    variants = {"before": listings["eight"][chosen]["before"],
                "compact": listings["nine"][chosen]["now"], "spread": listings["eight"][chosen]["now"]}
    times = data["classroom"]
    schedules = {}
    for key, route in variants.items():
        meetings = [times[n] for n in route["sections"]]
        require(len(meetings) == 2 and {r["kind"] for r in meetings} == {"LEC", "DIS"}
                and {r["course"] for r in meetings} == {"ECON C125"}, "Changed illustrated components")
        daily = defaultdict(int)
        for record in meetings:
            for d in record["dates"]:
                daily[d] += record["end"] - record["instruction"]
        require(max(daily.values()) == route["loads"]["peak"]
                and len(daily) == route["loads"]["days"], "Incorrect individual calendar")
        schedules[key] = dict(peak=max(daily.values()), days=len(daily), sections=sorted(route["sections"]))
    references = {k: {field: times[k][field] for field in
                      ("days", "instruction", "end", "kind", "room", "section", "course", "source")}
                  for x in schedules.values() for k in x["sections"]}
    for k, v in references.items():
        link(v["source"])
        v["week"] = [d for d in times[k]["dates"] if "2026-09-14" <= d <= "2026-09-18"]
        require("".join("MTWRF"[date.fromisoformat(d).weekday()] for d in v["week"]) == v["days"],
                "Illustrated calendar week changed")
    # The story compares the same pre-event and repaired people. Fail closed
    # rather than describing the first person as representative of others.
    for sid in listings["eight"]:
        pre = listings["eight"][sid]["before"]
        compact = listings["nine"][sid]["now"]
        spread = listings["eight"][sid]["now"]
        for label, state in (("before", pre), ("compact", compact), ("spread", spread)):
            require(state["loads"]["peak"] == schedules[label]["peak"] and
                    state["loads"]["days"] == schedules[label]["days"],
                    "Illustrated trade-off no longer applies to the full recovered group")
    require(row["affected"] == 24 and row["r95"] == 23 and seats == 23
            and schedules["compact"]["peak"] == 100 and schedules["spread"]["peak"] == 50
            and schedules["compact"]["days"] == 40 and schedules["spread"]["days"] == 54
            and schedules["before"]["peak"] == 50 and schedules["before"]["days"] == 54,
            "Update the introductory case study and figure")
    require(states["nine"]["more_days"] == 0 and states["eight"]["more_days"] == row["days95"]
            and states["nine"]["primary_after"] == row["harm95"]
            and states["eight"]["primary_after"] == row["ease95"],
            "Policy values do not match the individual replay")
    return dict(when=list(HIGHLIGHT), variants=schedules, courses=references,
                hashes={key: states[key]["assignment_hash"] for key in ("nine", "eight", "approval")},
                staff_labels=data["teacher_labels"], missing=data["missing_labels"])


def build():
    gaps, selected = study()
    m = matrix(selected)
    scope = directory(gaps)
    return dict(scope=scope, matrix=m, totals=overview(m), example=one_person(m),
                links=dict(highlight=list(HIGHLIGHT), ripple=list(OTHER), shortage=list(LIMIT), empty=list(EMPTY)))
