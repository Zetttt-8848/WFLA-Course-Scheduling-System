"""Reconcile exported counts without relying on the downloader or extraction loop."""
from __future__ import annotations

import math

from .schema import CONTROLS, ENROLLMENT, FIELDS, FLAGS, LEVELS, MEASURES, RANKS, STATUS


def _index(rows, extra=None):
    items = {}
    for row in rows:
        key = row["school_id"] if not extra else (row["school_id"], row[extra])
        if key in items:
            raise ValueError(f"重复记录 {key}")
        items[key] = row
    return items


def _numbers(row, fields, missing=None):
    for key in fields:
        number = row[key]
        if number is None:
            if missing is not None and missing.get(key) not in ("absent", "A"):
                raise ValueError(f"未解释的缺失 {key}")
            continue
        allowed = (int, float) if key.endswith("_fte") else (int,)
        if type(number) not in allowed or not math.isfinite(number) or number < 0:
            raise ValueError(f"非负数值无效 {key}")
    if missing is not None and set(missing) != {k for k in fields if row[k] is None}:
        raise ValueError("缺失字段与缺失说明不一致")


class Reconciliation:
    def __init__(self, school_id):
        self.school_id = school_id
        self.complete = 0
        self.incomplete = []
        self.alerts = []

    def balance(self, label, total, *parts):
        subtotal = sum(v for v in parts if v is not None)
        if total is None or None in parts:
            if total is not None and subtotal > total:
                raise ValueError(f"{self.school_id} 已知分项超过总数 {label}")
            self.incomplete.append(label)
            return
        if total != subtotal:
            raise ValueError(f"{self.school_id} 不平衡 {label} {total} vs {subtotal}")
        self.complete += 1

    def institution(self, row, controls):
        _numbers(row, MEASURES, controls["missing"])
        _numbers(controls["controls"], CONTROLS, controls["controls_missing"])
        # DRVEF is calculated from EF. This catches a wrong selection but does
        # not provide an independent second survey of the same population.
        for name in (*ENROLLMENT, "instructional_total", "instructional_full_time",
                     "instructional_part_time", "teaching_assistants", "distance_total"):
            key = "undergraduates" if name == "distance_total" else name
            self.balance("control." + name, row[key], controls["controls"][name])
        for name, components in (
            ("students_total", "undergraduates graduates"),
            ("students_total", "students_full_time students_part_time"),
            ("undergraduates", "undergraduates_full_time undergraduates_part_time"),
            ("graduates", "graduates_full_time graduates_part_time"),
            ("students_full_time", "undergraduates_full_time graduates_full_time"),
            ("students_part_time", "undergraduates_part_time graduates_part_time"),
            ("undergraduates", "seeking non_seeking"),
            ("seeking", "first_time transfer_in continuing"),
            ("undergraduates", "distance_only distance_some distance_none"),
            ("instructional_total", "instructional_full_time instructional_part_time"),
            ("instructional_total", "instructional_nonmedical instructional_medical"),
            ("instructional_total", "primarily_instruction combined_instruction"),
            ("graduate_assistants", "teaching_assistants research_assistants other_assistants"),
            ("instructional_full_time", "all_ranks"),
        ):
            self.balance(name + "." + components.split()[0], row[name],
                         *(row[k] for k in components.split()))
        ft, pt = row["instructional_full_time"], row["instructional_part_time"]
        self.balance("SFTEINST", row["instructional_fte"],
                     None if None in (ft, pt) else round(ft + pt / 3, 2))

    def ranks(self, school, ranks):
        for status, r in ranks.items():
            _numbers(r, RANKS)
            self.balance(f"rank.{status}", r["all_ranks"],
                         *(r[k] for k in RANKS if k != "all_ranks"))
        for k in RANKS:
            self.balance("rank_total." + k, school[k], ranks[0][k])
            self.balance("faculty." + k, ranks[0][k], ranks[10][k], ranks[50][k])
            self.balance("tenure." + k, ranks[10][k], ranks[20][k], ranks[30][k], ranks[40][k])

    def field(self, school, cip, r):
        _numbers(r, LEVELS)
        self.balance(cip + ".attendance", r["undergraduates"], r["full_time"], r["part_time"])
        self.balance(cip + ".seeking", r["undergraduates"], r["seeking"], r["non_seeking"])
        self.balance(cip + ".entry", r["seeking"], r["first_time"], r["transfer_in"], r["continuing"])
        # Groups can overlap. Do not add the six fields or impute a residual.
        for k in LEVELS:
            school_key = "undergraduates_" + k if k in ("full_time", "part_time") else k
            total = school[school_key]
            if total is not None and r[k] is not None and r[k] > total:
                self.alerts.append(dict(cipcode=cip, metric=k, field_value=r[k],
                                        school_value=total, status="review_before_use"))


def reconcile(data, mapping):
    schools = _index(data["institutions.json"])
    audit = _index(data["controls.json"])
    fields = _index(data["field_counts.json"], "cipcode")
    ranks = _index(data["rank_counts.json"], "facstat")
    codes = [c for c, _ in FIELDS.values()]
    expected = _index(mapping)
    if not expected or len({r["unitid"] for r in mapping}) != len(expected):
        raise ValueError("学校列表为空或 UNITID 重复")
    if set(schools) != set(expected) or set(audit) != set(expected):
        raise ValueError("学校清单不一致")
    if set(fields) != {(s, c) for s in expected for c in codes}:
        raise ValueError("缺少或多出大类观察单元")
    if set(ranks) != {(s, f) for s in expected for f in STATUS}:
        raise ValueError("缺少或多出职级观察单元")
    result = []
    for s in sorted(expected):
        row, metadata = schools[s], audit[s]
        for k in ("unitid", "name", "state", "host"):
            if row[k] != expected[s][k]:
                raise ValueError(f"{s} 身份字段不匹配 {k}")
        if (row["enrollment_year"], row["staff_year"]) != (2024, 2024):
            raise ValueError(f"{s} 统计年份不匹配")
        if set(metadata["flags"]) != set(FLAGS):
            raise ValueError(f"{s} 缺少填报状态")
        rs = {i: ranks[s, i] for i in STATUS}
        fs = {c: fields[s, c] for c in codes}
        if any(x["unitid"] != row["unitid"] for x in [metadata, *rs.values(), *fs.values()]):
            raise ValueError(f"{s} 关联键不匹配")
        check = Reconciliation(s)
        check.institution(row, metadata)
        check.ranks(row, rs)
        for code, field in fs.items():
            check.field(row, code, field)
        absent = [c for c in codes if fs[c]["undergraduates"] is None]
        review = {x["cipcode"] for x in check.alerts}
        flags = metadata["flags"]
        result.append(dict(
            school_id=s, unitid=row["unitid"], complete_balances=check.complete,
            incomplete_balances=check.incomplete, field_scope_alerts=check.alerts,
            fields_present=len(codes) - len(absent), missing_cip=absent,
            fields_requiring_review=sorted(review), missing_metrics=sorted(metadata["missing"]),
            response_review=[part for part in ("EF", "HR")
                             if flags["STAT_" + part] != 1 or flags["IMP_" + part] != -2],
        ))
    return result
