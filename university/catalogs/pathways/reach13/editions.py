"""Independently recover the two additions from program and plan records, by source edition."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from ...verify import require
from ..nashville import records as nashville
from ..pittsburgh import records as pittsburgh
from ..reach12 import coverage as baseline

MODULES = (pittsburgh, nashville)
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = baseline.METRICS
PERIODS = ("current", "historical", "future")
TABLE = Path(__file__).with_name("evidence.md")


def _plan_metrics(source):
    """Determine year presence separately for each plan, then deduplicate program claims."""
    result = defaultdict(set)
    for plan in source.load_paths():
        require(plan["edition"] == "2026-27" and plan["school_id"] == source.SCHOOL, "unexpected plan scope")
        metrics = result[plan["program_id"], plan["url"]]
        metrics.add(SAMPLE)
        named_years = set()
        for term in plan["terms"]:
            for item in term["items"]:
                if item["codes"] and (source is pittsburgh or max(item["units"]) > 0):
                    named_years.add(term["year"])
                    break
        if named_years:
            metrics.add(YEAR)
        if named_years == {1, 2, 3, 4}:
            metrics.add(FOUR)
    return result


def _sources(source, program, historical):
    """A 2024 major and a 2026–27 concentration can describe the same admissions identifier."""
    if source is pittsburgh:
        key = program["keys"][0]
        if program["mode"] != "2024_major_only":
            yield program["url"], "2026-27", "current", (
                "ba_concentration" if key in historical else program["mode"])
        if key in historical:
            archived = historical[key]
            require(archived["as_of"].startswith("2024-") and archived["program"] == program["name"],
                    "historical language join")
            yield archived["url"], archived["as_of"], "historical", "historical_major"
    else:
        edition = program["edition"]
        if program["future_only"]:
            require(edition == "fall_2027_earliest", "future program edition")
            yield program["url"], edition, "future", "future_degree"
        elif edition == "2025-26":
            yield program["url"], edition, "historical", "peabody_catalog"
        else:
            require(edition == "2026-27", "unknown handbook edition")
            yield program["url"], edition, "current", "blair_handbook"


def reconstruct():
    """No calls to either source's support() or to the cumulative ledger."""
    result = {}
    historical = {row["key"]: row for row in pittsburgh.policies()["historical"]}
    for source in MODULES:
        plans = _plan_metrics(source)
        for p in source.programs():
            pid = p["program_id"]
            require(pid not in result and p["school_id"] == source.SCHOOL, "duplicate program claim")
            refs = []
            for url, edition, period, basis in _sources(source, p, historical):
                metrics = {EVIDENCE} if period == "future" else {EVIDENCE, NAMED}
                metrics.update(plans.pop((pid, url), set()))
                require(url.startswith("https://") and (period == "current" or SAMPLE not in metrics),
                        "unexpected plan or URL")
                refs.append({"url": url, "edition": edition, "period": period, "basis": basis,
                             "metrics": [k for k in baseline.METRICS if k in metrics]})
            require(refs and len(refs) == len({x["url"] for x in refs}), "missing or repeated source")
            periods = {x["period"] for x in refs}
            require("future" not in periods or len(periods) == 1, "future and recorded evidence mixed")
            state = ("current" if "current" in periods else
                     "historical_only" if "historical" in periods else "future_only")
            result[pid] = {"school_id": p["school_id"], "name": p["name"], "program_id": pid,
                           "scope": state, "references": refs}
        require(not plans, "unattributed study plan")
    return result


@lru_cache(maxsize=1)
def index():
    """Read-only lookup for the web panel and exports. Unlisted legacy editions remain unclassified."""
    return reconstruct()


def exclusions():
    return pittsburgh.policies()["excluded_from_support"]


def claims(rows):
    return {(metric, pid, ref["url"]) for pid, row in rows.items()
            for ref in row["references"] for metric in ref["metrics"]}


def summary(rows):
    fields = Counter(row["scope"] for row in rows.values())
    return {"current": fields["current"], "historical_only": fields["historical_only"],
            "future_only": fields["future_only"],
            "current_with_older_source": sum(len(row["references"]) > 1 for row in rows.values()),
            "program_url_pairs": sum(len(row["references"]) for row in rows.values())}


def table(rows):
    """GitHub-readable proof for each addition. Dashes describe this limited release only."""
    lines = [
        "# 新增培养依据逐项表",
        "",
        "本表仅列第十三版新增 ID 与单独核查的 CMU 缺口。学年按 2026–27 比较。"
        "课号列和样表列用项目 ID 去重，同一行可含两个不同年份的来源。"
        "年份链接可打开校方资料，分支表格和冲突记录见 [CMU](../pittsburgh/) 与 [Vanderbilt](../nashville/)。",
        "",
        "具名、样表、年级、四年依次对应具名课程、培养表、表内年级课号、同表四年都有课号。"
        "勾号表示本批有相应依据。空缺仅表示本批未获得该项。所有行均不证明真实学生选课或全校排课结果。",
        "",
        "|学校|招生项目|资料范围|校方来源|具名|样表|年级|四年|稳定 ID 后缀|",
        "|---|---|---|---|:---:|:---:|:---:|:---:|---|",
    ]
    labels = {"current": "当版", "historical_only": "仅旧版", "future_only": "未来"}
    for item in sorted(rows.values(), key=lambda x: (x["school_id"], x["name"])):
        refs = item["references"]
        urls = " · ".join("[{}]({})".format("最早 2027 秋" if r["period"] == "future" else r["edition"], r["url"])
                          for r in refs)
        flags = ["✓" if any(key in ref["metrics"] for ref in refs) else "—" for key in baseline.METRICS[1:]]
        status = "当版与旧版" if len(refs) > 1 else labels[item["scope"]]
        school = "CMU" if item["school_id"] == pittsburgh.SCHOOL else "Vanderbilt"
        line = [school, item["name"], status, urls, *flags, "`" + item["program_id"].split("/")[-1] + "`"]
        lines.append("|" + "|".join(line) + "|")
    lines += ["", "## CMU 仍未归入的五项", "",
              "原因代码取自[校对记录](../pittsburgh/data/rules.json)，同名方向和无可核原件的索引不计入新增依据。",
              "", "|项目|保留原因|", "|---|---|"]
    lines.extend(f"|{name}|{reason}|" for name, reason in sorted(exclusions().items()))
    return "\n".join(lines) + "\n"
