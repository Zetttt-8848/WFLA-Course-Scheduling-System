"""Offline reconstruction of the per-campus source audit, keyed by school_id."""

from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from ..baseline.replay import population
from ..campus.protocol import PROOFS, SPEC, digest, scenarios
from ..policies import load_profiles
from ..policies.offerings import metadata, rooms, school_ids

HERE = Path(__file__).resolve().parent
CENSUS = HERE.parent / "census"
DAY = "2026-12-27"
TERM = "2026-fall"
CHANNELS = {
    "student": {"policy", "request", "research", "restricted", "role", "external"},
    "schedule": {"public", "guide", "sample"},
}
FIELDS = {"kind", "channel", "url", "title", "locator", "scope", "observed",
          "as_of", "checked", "method"}
METHODS = {"official_text", "official_html", "official_text_and_links"}
# These ask what was provided to this study, never what a university keeps internally.
MISSING = {
    "population": "同校区同学期本科名册、实际提出需求人数及例外名单",
    "requests": "选课前冻结的逐人全部需求、优先级、备选组合与未满足请求",
    "qualifications": "匿名学生逐门先修、资格、院系限制与豁免",
    "capacity": "可用席位、跨班共享上限、预留池和释放规则",
    "calendar": "所有教学活动的实际日期、临时调课和校历例外",
    "policies": "逐院系、专业、年级规则与优先级的有效版本",
    "faculty": "真实师资标识、任课资格、教学负荷与可排时间",
    "rooms": "逐室可用窗口、座位、用途、预约与设备限制",
    "travel": "校区间通勤、无障碍通行与连续课缓冲约束",
    "catalog": "全部本科班次、联动教学环节与跨列课对照",
    "coverage": "同版本外部权威总量对账、缺失率与排除记录",
    "exceptions": "变更、特殊许可和紧急停用记录",
}


def _decoded(path):
    def unique(items):
        obj = {}
        for k, v in items:
            if k in obj:
                raise ValueError(f"Duplicate JSON key: {k}")
            obj[k] = v
        return obj
    return json.loads(path.read_text("utf8"), object_pairs_hook=unique)


def allowed_url(domain, url):
    parts = urlsplit(url)
    names = {domain}
    if domain == "wustl.edu":
        names.add("washu.edu")
    return (parts.scheme == "https" and parts.hostname == parts.netloc
            and not parts.query and not parts.fragment
            and not any(c.isspace() or c in '\\<>()' for c in url)
            and any(parts.hostname == d or parts.hostname.endswith("." + d) for d in names))


def validate(sources, schools):
    if len(schools) != 41 or set(sources) != set(schools):
        raise ValueError("Expected exact tied-school population")
    seen = set()
    for key, entries in sources.items():
        if not isinstance(entries, list) or {r["kind"] for r in entries} != set(CHANNELS):
            raise ValueError(f"{key} incomplete stream coverage")
        for item in entries:
            if set(item) != FIELDS or item["channel"] not in CHANNELS[item["kind"]]:
                raise ValueError(f"{key} invalid source field or channel")
            for field, value in item.items():
                if field == "as_of" and value is None:
                    continue
                if (not isinstance(value, str) or not value.strip() or
                        any(ord(c) < 32 for c in value) or value.lstrip().startswith(("=", "+", "@"))):
                    raise ValueError(f"{key} malformed {field}")
            if item["method"] not in METHODS or date.fromisoformat(item["checked"]).isoformat() != DAY:
                raise ValueError(f"{key} unexpected date or method")
            url = item["url"]
            if not allowed_url(key, url) or url in seen:
                raise ValueError(f"{key} untrusted or duplicate URL: {url}")
            seen.add(url)
    return sources


def _index(items, field):
    by_id = {x[field]: x for x in items}
    if len(by_id) != len(items):
        raise ValueError(f"Duplicate {field}")
    return by_id


def _resources(key):
    """Only count actual room rows, never sum seats or infer windows."""
    meta = metadata(key)
    inventory = list(rooms(key))
    used = Counter(r["source_key"] for r in inventory)
    limited = Counter(r["source_key"] for r in inventory if r["capacity"] is not None)
    sources = [
        dict(school_id=key, ref=ref, records=count, with_capacity=limited[ref],
             **{field: meta["sources"][ref][field]
                for field in ("url", "scope", "edition", "extracted")})
        for ref, count in sorted(used.items())
    ]
    return {
        "room_records": len(inventory), "with_capacity": sum(limited.values()),
        "room_references": sources,
    }


def _examples(profile):
    counts = Counter(r["source"] for r in profile["observed"])
    return [dict(school_id=profile["school_id"], ref=src, records=n,
                 **{k: profile["sources"][src][k] for k in ("url", "locator", "edition", "extracted")})
            for src, n in sorted(counts.items())]


def _campus(key, base, profile, census, entries):
    if profile["term"] != TERM or profile["school_id"] != key or not profile["observed"]:
        raise ValueError(f"{key} invalid policy snapshot")
    if not (census["enrollment_year"] == census["staff_year"] == 2024):
        raise ValueError(f"{key} inconsistent census year")
    for field in ("undergraduates", "instructional_total"):
        if type(census[field]) is not int or census[field] < 0:
            raise ValueError(f"{key} invalid IPEDS count")
    if census["undergraduates_full_time"] + census["undergraduates_part_time"] != census["undergraduates"]:
        raise ValueError(f"{key} undergraduate count mismatch")
    if census["instructional_full_time"] + census["instructional_part_time"] != census["instructional_total"]:
        raise ValueError(f"{key} instructional count mismatch")
    index = [dict(school_id=key, source_id="src-" + digest([key, r["url"]])[:14], **r)
             for r in entries]
    refs = {kind: [s["source_id"] for s in index if s["kind"] == kind] for kind in CHANNELS}
    return {
        "school_id": key, "rank": base["rank"], "school": base["en"], "cn": base["cn"],
        "calendar_system": profile["system"], "review_term": TERM,
        "calendar_scope": profile["scope"], "calendar_source": base["calendar"]["url"],
        "unitid": census["unitid"], "city": census["city"], "state": census["state"],
        "ipeds_scope": census["scope"], "enrollment_year": census["enrollment_year"],
        "undergraduates": census["undergraduates"], "staff_year": census["staff_year"],
        "instructional_total": census["instructional_total"],
        "instructional_fte": census["instructional_fte"],
        "profile_version": profile["version"], "schedule_examples": len(profile["observed"]),
        "example_references": _examples(profile), **_resources(key),
        "reviewed": index, "references": refs, "evidence_type": "real_partial",
        "status": "reference_only", "missing_full_proofs": list(PROOFS),
        "N": None, "K": None, "hard_violations": None, "pass_95": None,
    }


def build():
    base = _index(population(), "domain")
    profiles = load_profiles()
    census = _index(_decoded(CENSUS / "institutions.json"), "school_id")
    if set(base) != set(census) or set(base) != set(profiles) or set(base) != set(school_ids()):
        raise ValueError("Domain mismatch across baseline, census, policy or room files")
    if SPEC["term"] != TERM or set(MISSING) != set(PROOFS):
        raise ValueError("Coverage protocol changed. Review evidence definitions.")
    sources = validate(_decoded(HERE / "sources.json"), base)
    rows = [_campus(k, item, profiles[k], census[k], sources[k]) for k, item in base.items()]
    reviews = [source for r in rows for source in r["reviewed"]]
    if len({s["source_id"] for s in reviews}) != len(reviews):
        raise ValueError("Duplicate source ID")
    census_meta = _decoded(CENSUS / "sources.json")
    ranking = _decoded(HERE.parent / "baseline" / "ranking.json")
    totals = {
        "institutions": len(rows), "reviewed_pages": len(reviews),
        "by_kind": dict(sorted(Counter(s["kind"] for s in reviews).items())),
        "by_channel": dict(sorted(Counter(s["channel"] for s in reviews).items())),
        "schedule_examples": sum(r["schedule_examples"] for r in rows),
        "room_records": sum(r["room_records"] for r in rows),
        "with_capacity": sum(r["with_capacity"] for r in rows),
        "required_units": len(rows) * len(tuple(scenarios())),
        "full_input_packages_in_review": sum(not r["missing_full_proofs"] for r in rows),
    }
    return {
        "version": "provenance-20261227-1", "checked": DAY, "term": TERM,
        "scope": "Official publication and access audit only. No acceptance run.",
        "population": {key: ranking[key] for key in ("edition", "published", "retrieved", "threshold",
                                                     "next_rank", "direct_list_verified")},
        "ipeds": {key: census_meta[key] for key in ("collection", "release", "term", "ef_as_of",
                                                   "hr_as_of", "extracted_utc", "references")},
        "school_ids": list(base), "full_proofs_not_established": MISSING,
        "totals": totals, "schools": rows,
    }


def progress_rows(report=None):
    report = report or build()
    for r in report["schools"]:
        yield dict(
            school_id=r["school_id"], term=report["term"], scenario_id="public_source_review",
            run_id=report["version"], evidence_type=r["evidence_type"],
            coverage={key + "_pages": len(value) for key, value in r["references"].items()},
            N=None, K=None, hard_violations=None, pass_95=None, student_load_p95=None,
            instructor_load_p95=None, affected=None, recovered=None, newly_unserved=None,
            runtime_s=None, status=r["status"], blocker="no_linked_authorized_full_inputs",
            artifact_path="university/provenance/SCHOOL_INDEX.md")
