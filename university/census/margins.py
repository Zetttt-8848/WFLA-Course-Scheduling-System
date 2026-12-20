"""Observed enrollment and workforce margins, without synthetic joint assignments."""
from __future__ import annotations

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import re

from . import mit
from .cds import fetch, numbers
from .detail import lines, check, number
from .source import read


def visible_sum(items):
    listed = [n for n in items if n is not None]
    return sum(listed) if listed else None


def mit_balance(year: int) -> dict:
    """Preserve the difference between enrolled people, rows and major registrations."""
    matches = [r for r in read("mit_enrollment.json") if r["term"] == f"Fall {year}"]
    if len(matches) != 1:
        raise ValueError("No unique MIT term")
    raw = matches[0]
    primary, second = raw["primary"], raw["secondary"]
    output = {"unique_undergraduates": primary["total"],
              "first_year_only": primary["by_year"]["1"],
              "undesignated_sophomores": primary["undesignated_sophomores"],
              "registrar_major_registrations": raw["check"]["totals"][2],
              "registrations_minus_people": raw["check"]["totals"][2]-primary["total"]}
    for kind, panel in (("primary", primary), ("secondary", second)):
        programs = panel["programs"]
        subtotal = sum(r["total"] for r in programs)
        repeated = sum(len(r["duplicate_rows"])*r["total"] for r in programs)
        by_class = {}
        for col, total in panel["by_year"].items():
            rows = visible_sum(p["by_year"].get(col) for p in programs)
            gap = total - rows if rows is not None and total is not None else None
            by_class["Y"+col] = dict(registrar=total, observed_program_rows=rows,
                                     registrar_minus_observed=gap)
        output[kind] = dict(accepted_program_rows=len(programs), counted_program_total=subtotal,
                            repeated_registrations_removed=repeated, registrar_total=panel["total"],
                            registrar_minus_programs=panel["total"]-subtotal,
                            programs_minus_people=subtotal-primary["total"],
                            registrar_minus_people=panel["total"]-primary["total"], by_class=by_class)
    return output


def panel(school_id, term, measure, scope, dimensions, columns, rows, sources, limit, *,
          eligible=True, balance=None):
    check(rows and len(set(columns)) == len(columns), measure)
    for key, vals in rows.items():
        check(len(vals) == len(columns) and key and
              all(x is None or (type(x) is int and x >= 0) for x in vals), key)
    missing = {key: [c for c, val in zip(columns, vals) if val is None] for key, vals in rows.items()
               if None in vals}
    blanks = sum(map(len, missing.values()))
    return dict(school_id=school_id, term=term, measure=measure, scope=scope, dimensions=dimensions,
                columns=columns, rows=rows, source_keys=sources, use_limit=limit,
                usable_as_observed_margin=eligible, balance=balance,
                coverage=dict(numeric_cells=len(rows)*len(columns)-blanks, blank_cells=blanks,
                              unavailable=missing))


def mit_panels(sources):
    snapshots = read("mit_enrollment.json")
    mit.validate(snapshots)
    for record in snapshots:
        year = int(record["term"].split()[1])
        balance = mit_balance(year)
        for kind in ("primary", "secondary"):
            src = f"mit{year}{kind}"
            data = record[kind]
            cols = ["Y1", "Y2", "Y3", "Y4", "Y5", "total"]
            rows = {p["code"]: [p["by_year"].get(str(i)) for i in range(1, 6)] + [p["total"]]
                    for p in data["programs"]}
            if kind == "primary":
                rows["@first_year"] = [balance["first_year_only"], None, None, None, None,
                                       balance["first_year_only"]]
                q = balance["undesignated_sophomores"]
                rows["@undesignated_sophomores"] = [None, q, None, None, None, q]
            for col in range(5):
                check(visible_sum(values[col] for values in rows.values()) == data["by_year"].get(str(col+1)),
                      f"{src} class {col+1}")
            check(sum(row[-1] for row in rows.values()) == data["total"], src)
            status = ("主专业合办重复行已剔除。@ 开头的行仅代表未分配到具体专业的汇总"
                      if kind == "primary" else "第二专业为另一次登记。只列 Y2–Y4，不能推断个人第一专业或新增学生")
            out = panel("mit.edu", f"{year}-fall", "primary_students" if kind == "primary" else
                        "second_major_registrations", "MIT Registrar", ["course_code", "class_standing"],
                        cols, rows, [src, f"mit{year}check"], status, balance=balance[kind])
            out["row_metadata"] = {p["code"]: {k: p[k] for k in ("title", "school", "source_row", "duplicate_rows")}
                                   for p in data["programs"]}
            out["registrar"] = {k: v for k, v in balance.items() if k not in ("primary", "secondary")}
            yield out
    source = sources["mit_faculty"]
    appointments, shared = source["faculty_by_school"], source["computing_shared_with"]
    gross, overlap = sum(appointments.values()), sum(shared.values())
    total = source["professors_all_ranks"]
    check(gross-overlap == total and overlap == appointments["Computing"], "MIT shared appointments")
    yield panel("mit.edu", "2025-fall", "faculty_affiliations", "October 2025",
                ["school", "affiliation"], ["listed", "also_in_computing"],
                {s: [n, shared.get(s)] for s, n in appointments.items()}, ["mit_faculty"],
                "Computing 全部为合聘。共享列是校方披露的交叉，空白不补零。不得按各院行数累加工时",
                balance=dict(gross=gross, shared=overlap, unique_professors=total))
    staff = source["instructional_staff"]
    check(sum(staff[k] for k in ("professors", "associate_professors", "assistant_professors")) == total
          and sum(v for k, v in staff.items() if k != "total") == staff["total"], "MIT instructional")
    yield panel("mit.edu", "2025-fall", "instructional_staff", "October 2025", ["category"], ["people"],
                {k: [v] for k, v in staff.items()}, ["mit_faculty"],
                "含荣休、实践类、兼职与教学人员。与教授头数不可相加，也不能换算为本科任课人数")


class SiebelTables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.active = False
        self.parts = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
            self.active = True
        if self.active:
            if tag == "tr":
                self.tables[-1].append([])
            if tag in ("th", "td"):
                self.parts = []

    def handle_data(self, data):
        if self.parts is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.parts is not None:
            self.tables[-1][-1].append(" ".join(" ".join(self.parts).split()))
            self.parts = None
        if tag == "table":
            self.active = False


def illinois_enroll(raw):
    parser = SiebelTables()
    parser.feed(raw.decode("utf-8"))
    selected = [t for t in parser.tables if t and t[0][0].startswith("Undergraduate Enrollments")]
    check(len(selected) == 2, "Siebel undergraduate headings")
    for label, table in zip(("CS + X", "X + DS"), selected):
        check(label in table[0][0] and table[-1][0] == "Total", label)
        for year in (2024, 2025, 2026):
            index = table[0].index(f"Fall {year}")
            rows = {}
            for line in table[1:-1]:
                check(len(line) == len(table[0]) and line[0] not in rows, line)
                rows[line[0]] = [None if line[index] == "-" else number(line[index])]
            total = number(table[-1][index])
            subtotal = visible_sum(v[0] for v in rows.values())
            gap = total-subtotal
            yield panel("illinois.edu", f"{year}-fall", "program_enrollments", label,
                        ["program"], ["enrollment"], rows, ["siebel"],
                        "项目登记数。未提供学年交叉或双专业去重规则" +
                        ("。分项与合计不符，暂停作为校准目标" if gap else ""),
                        eligible=not gap, balance=dict(reported=total, listed=subtotal, gap=gap))


def read_groups(raw, compare):
    records = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    header = next(records)
    check(header[:2] == ["Compare Headcount", "Fiscal Year"] and header[3].startswith("Distinct count"),
          compare)
    out = {}
    for name, fiscal, dimension, count, _ in records:
        check(name and dimension == compare and name not in out.get(fiscal, {}), (name, fiscal))
        out.setdefault(fiscal, {})[name] = number(count)
    return out


def illinois_staff(raw, sources):
    college = read_groups(raw["ui_units"], "College/Administrative Unit")
    groups = {k: read_groups(v, "Employee Group") for k, v in raw.items() if k.startswith("group")}
    ranks = {k: read_groups(v, "Rank/Classification") for k, v in raw.items() if k.startswith("rank")}
    for year in ("FY 2024-2025", "FY 2025-2026", "FY 2026-2027"):
        rank_cols = sorted(ranks["rank0"][year])
        units = {}
        comparisons = {}
        keys = []
        for group_id in sorted(groups):
            rk = group_id.replace("group", "rank")
            dept = sources[group_id]["home_department"]
            check(sources[rk]["home_department"] == dept and dept not in units, group_id)
            counts, totals = ranks[rk][year], groups[group_id][year]
            check(counts.keys() <= set(rank_cols) and sum(counts.values()) == totals["Faculty"], dept)
            units[dept] = [counts.get(c) for c in rank_cols] + [totals["Faculty"]]
            comparisons[dept] = [totals.get("Graduate Assistants")]
            keys.extend([group_id, rk])
        check(sum(college[year].values()) == units["All"][-1], year)
        term = year.replace(" ", "")
        status = "财年口径。Faculty 组含 Postdoc 等。All 为全校，其他为 7 个 Home Department 样本，不能跨组累加"
        yield panel("illinois.edu", term, "faculty_by_home_department", "Employee Headcount",
                    ["home_department", "rank_or_classification"], [*rank_cols, "Faculty"],
                    units, keys, status)
        yield panel("illinois.edu", term, "graduate_assistants", "Employee Headcount", ["home_department"],
                    ["Graduate Assistants"], comparisons, sorted(groups),
                    "全校与七个主部门分列。研究生助理不等于教学助理，未给出本科工作量")
        yield panel("illinois.edu", term, "faculty_by_unit", "Employee Headcount",
                    ["college_or_administrative_unit"], ["Faculty"],
                    {k: [v] for k, v in sorted(college[year].items())}, ["ui_units", "group0"],
                    "校级公共视图按 College/Administrative Unit 分组，未推定是支付单位或具体授课单位",
                    balance=dict(reported=units["All"][-1], listed=sum(college[year].values()), gap=0))


def cornell(raw, sources):
    import pymupdf

    def extract(key):
        with pymupdf.open(stream=raw[key], filetype="pdf") as doc:
            normalized = "\n".join(" ".join(page.get_text(sort=True).split()) for page in doc)
            check(sha256(normalized.encode()).hexdigest() == sources[key]["text_sha256"], key)
            return lines(doc, 1)

    students, facts, staff = map(extract, ("cornell_e", "cornell_quick", "cornell_f"))
    check("Fall2026" in students[2] and "College All" in students[2] and
          "WeillCornellMedicalCollege" in students[1], "Cornell student filters")
    ug, post, total = numbers(students[4])
    check([numbers(facts[i])[0] for i in (6, 8, 9, 10)] == [ug, 7224, 2720, total] and
          post == 7224+2720 and total == ug+post, "Cornell quick facts")
    columns = ["undergraduate", "graduate_and_professional"]
    statuses = {"first_time_first_year": [numbers(students[7])[0], None],
                "new_transfer": [numbers(students[8])[0], None],
                "first_time_grad_prof": [None, numbers(students[9])[0]],
                "continuing": numbers(students[10]), "special_non_degree": numbers(students[11])}
    sites = {"on_campus": numbers(students[44]), "cornell_tech": [None, numbers(students[45])[0]],
             "off_ithaca": numbers(students[46])}
    for name, rows in (("entry_status", statuses), ("study_location", sites)):
        check([visible_sum(col) for col in zip(*rows.values())] == [ug, post], name)
        yield panel("cornell.edu", "2026-fall", name, "Ithaca including Cornell Tech", [name, "level"],
                    columns, rows, ["cornell_e", "cornell_quick"],
                    "不含 Weill Cornell Medicine 及 in absentia。入学状态不是年级，地点与入学状态没有交叉",
                    balance=dict(undergraduate=ug, graduate_and_professional=post, all_levels=total))

    check(staff[7].startswith("2026 ") and "Nov1" in staff[6], "Cornell faculty date")
    _, prof, rte, others, overall = numbers(staff[7])
    ft, pt, rte_ft, rte_pt, staff_ft, staff_pt, reported = numbers(staff[23])
    check((ft+pt, rte_ft+rte_pt, staff_ft+staff_pt, reported) == (prof, rte, others, overall), "Cornell status")
    yield panel("cornell.edu", "2026-fall", "faculty_status", "2026-11-01", ["family", "appointment"],
                ["full_time", "part_time", "total"],
                {"Professorial Faculty": [ft, pt, prof], "RTE Faculty": [rte_ft, rte_pt, rte]},
                ["cornell_f"], "按 tenure 或主要学术任命归入学院。RTE 包含研究、教学或推广人员，不含医学院")

    keys = [("Tenured", "Professorial Faculty"), ("On Tenure Track", "Professorial Faculty"),
            ("Not on Tenure Track", "Professorial Faculty"), ("Not on Tenure Track", "RTE Faculty"),
            ("All", "All")]
    ranks = ["Assistant Professor", "Associate Professor", "Full Professor", "Not ranked faculty", "All"]
    rows = {r: [None]*len(keys) for r in ranks}
    reader = csv.reader(io.StringIO(raw["cornell_rank"].decode("utf-8-sig")))
    check(next(reader)[1:3] == ["Faculty Rank", "Job Family Group New"], "Cornell rank columns")
    for tenure, rank, family, count in reader:
        col = keys.index((tenure, family))
        check(rows[rank][col] is None, rank)
        rows[rank][col] = number(count)
    for i, (rank, row) in enumerate(rows.items(), 37):
        check([n for n in row if n is not None] == numbers(staff[i]) and visible_sum(row[:-1]) == row[-1], rank)
    check([visible_sum(col) for col in zip(*(rows[r] for r in ranks[:-1]))] == rows["All"], "Cornell rank")
    check(rows["All"][-2:] == [rte, prof+rte], "Cornell family")
    yield panel("cornell.edu", "2026-fall", "faculty_rank", "2026-11-01", ["rank", "family_and_tenure"],
                ["tenured", "on_tenure_track", "professorial_not_on_track", "RTE_not_on_track", "total"],
                rows, ["cornell_rank", "cornell_f"], "Professorial 和 RTE 的同一群人按职级重列。无跨院可用工时信息")


def extract(cache, sources):
    cache.mkdir(exist_ok=True, parents=True)

    def collect(key):
        info = sources[key]
        path = cache/(key+"."+info["format"])
        raw = fetch(path, info["url"])
        if sha256(raw).hexdigest() != info["observed_sha256"]:
            check(info["format"] == "pdf" and info.get("text_sha256"), "changed source "+key)
            print("PDF bytes changed; enforcing normalized text pin: "+key)
        return key, raw

    direct = [k for k, s in sources.items() if s["format"] in ("pdf", "html", "csv")]
    with ThreadPoolExecutor(max_workers=2) as pool:
        raw = dict(pool.map(collect, direct))
    records = [*mit_panels(sources), *illinois_enroll(raw["siebel"]), *illinois_staff(raw, sources),
               *cornell(raw, sources)]
    for key, content in raw.items():
        path = cache/(key+"."+sources[key]["format"])
        if not path.exists():
            path.write_bytes(content)
    return records


def verify(records, sources):
    keys, used = set(), set()
    for r in records:
        key = tuple(r[k] for k in ("school_id", "term", "measure", "scope"))
        check(key not in keys, key)
        keys.add(key)
        used.update(r["source_keys"])
        rebuilt = panel(*key, r["dimensions"], r["columns"], r["rows"], r["source_keys"], r["use_limit"])
        check(rebuilt["coverage"] == r["coverage"], key)
        if r["school_id"] == "illinois.edu":
            sums = [visible_sum(row) for row in r["rows"].values()]
            if r["measure"] == "faculty_by_home_department":
                check(all(visible_sum(v[:-1]) == v[-1] for v in r["rows"].values()), key)
            if r["balance"]:
                diff = r["balance"]
                check(sum(x for x in sums if x is not None) == diff["listed"] and
                      diff["reported"]-diff["listed"] == diff["gap"] and
                      r["usable_as_observed_margin"] == (diff["gap"] == 0), key)
    check(used == set(sources), "unreferenced sources")
    check([r for r in records if r["school_id"] == "mit.edu"] == list(mit_panels(sources)), "MIT replay")
    for row in read("mit_enrollment.json"):
        for kind, data in row["sources"].items():
            ref = sources[f"mit{row['term'][-4:]}{kind}"]
            check((ref["table_sha256"], ref["url"]) == (data["table_sha256"], data["url"]), "MIT source")
    # Offline integrity lock complements the row/column checks. A source update
    # requires deliberate review even when the visible totals still balance.
    digest = sha256(json.dumps([sources, records], sort_keys=True, ensure_ascii=False,
                               separators=(",", ":")).encode()).hexdigest()
    check(digest == DIGEST, "source or observation drift")


DIGEST = "819e423701a3102038577664ad4adbf97452a14cdea7072726b76b7d4bf2a7d3"


def progress_rows():
    for r in read("margins.json"):
        key = r["measure"]
        if key == "program_enrollments":
            key += "_cs" if r["scope"] == "CS + X" else "_ds"
        yield dict(school_id=r["school_id"], term=r["term"], scenario_id="margin_"+key,
                   run_id="margins-v1", evidence_type="real_partial",
                   coverage={**{k:r["coverage"][k] for k in ("numeric_cells", "blank_cells")},
                             "usable_as_observed_margin": r["usable_as_observed_margin"]},
                   status="reference_only", blocker=("no_joint_individual_observations"
                                                    if r["usable_as_observed_margin"] else "table_discrepancy"),
                   artifact_path="university/census/margins.json")


def export_book(path, rows, sources):
    from ..reports import export_book as write_book
    data = [["school_id", "统计期", "量", "范围", "分项", "字段", "数值", "证据", "允许核对已知边缘",
             "使用限制", "来源键"]]
    refs = [["来源键", "学校页面", "原表", "位置", "查阅日", "文件或表格摘要", "PDF 规范化文本摘要"]]
    for r in rows:
        for label, vals in r["rows"].items():
            for col, n in zip(r["columns"], vals):
                data.append([r["school_id"], r["term"], r["measure"], r["scope"], label, col, n,
                             "原表留空或未分列" if n is None else "校方统计", r["usable_as_observed_margin"],
                             r["use_limit"], ", ".join(r["source_keys"])])
    for k, src in sources.items():
        refs.append([k, src["publisher"], src["url"], src["fields"], src["checked_utc"],
                     src.get("observed_sha256") or src.get("table_sha256"), src.get("text_sha256")])
    write_book(path, {"统计边缘": data, "原始材料": refs})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("check", "replay", "export", "workbook"))
    cli.add_argument("--cache", type=Path, default=Path("tmp/census/margins"))
    cli.add_argument("--output", type=Path, default=Path("output/research/margins.xlsx"))
    args = cli.parse_args()
    sources = read("margin_sources.json")
    rows = extract(args.cache, sources) if args.mode in ("replay", "export") else read("margins.json")
    verify(rows, sources)
    if args.mode == "replay":
        check(rows == read("margins.json"), "published margins")
    if args.mode == "export":
        Path(__file__).with_suffix(".json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    if args.mode == "workbook":
        export_book(args.output, rows, sources)
    print(f"OK: {len(rows)} margins")


if __name__ == "__main__":
    main()
