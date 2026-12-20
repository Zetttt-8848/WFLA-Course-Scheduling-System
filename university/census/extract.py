"""Transform the pinned NCES files into aggregate observations."""
from __future__ import annotations

import math
from urllib.parse import urlsplit

from .schema import CONTROLS, FIELDS, FLAGS, ITEM_TABLES, KEYS, LEVELS, MEASURES, RANKS, STATUS
from .source import check_cache, read, records


def identities(mapping):
    if not isinstance(mapping, list) or not mapping:
        raise ValueError("学校映射为空")
    units, domains = set(), set()
    for entry in mapping:
        domain, unit = entry["school_id"], entry["unitid"]
        if not isinstance(domain, str) or not domain.endswith(".edu") or domain != domain.lower():
            raise ValueError("应使用学校域名")
        if type(unit) is not int or not 100000 <= unit <= 999999:
            raise ValueError("UNITID 必须是六位整数")
        if unit in units or domain in domains or unit in entry["exclude_unitids"]:
            raise ValueError(f"重复或相互排斥的学校映射 {domain} {unit}")
        units.add(unit)
        domains.add(domain)
    return units


def identity(entry, directory):
    unit = entry["unitid"]
    row = directory[unit, None]
    host = urlsplit("https://" + row["WEBADDR"].split("://")[-1]).hostname
    if (row["INSTNM"], row["STABBR"], host) != (entry["name"], entry["state"], entry["host"]):
        raise ValueError(f"学校名称、州或网址变更 {unit}")
    if (row["RPTMTH"], row["UGOFFER"], row["ICLEVEL"]) != ("1", "1", "1"):
        raise ValueError(f"请复审秋季填报方式和本科范围 {unit}")
    scope = f"IPEDS {unit} · {row['INSTNM']} 报告单位"
    excluded = [f"{directory[e, None]['INSTNM']} ({e})" for e in entry["exclude_unitids"]]
    if excluded:
        scope += "，未合并 " + "、".join(excluded)
    return dict(school_id=entry["school_id"], unitid=unit, name=row["INSTNM"], state=row["STABBR"],
                city=row["CITY"], host=host, scope=scope, enrollment_year=2024, staff_year=2024)


def value(row, column, *, flagged=True, unit="headcount"):
    """Only explicit reported counts are accepted in this release."""
    if row is None:
        return None, "absent"
    text = row[column]
    flag = row["X" + column] if flagged else "derived"
    if flag == "A" and not text:
        return None, flag
    if flag not in ("R", "derived"):
        raise ValueError(f"未复核的插补或缺失标志 {column}={flag}")
    if not text:
        raise ValueError(f"缺失数值 {column}")
    number = float(text) if unit == "FTE" else int(text)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"无效数值 {column}={text}")
    return number, flag


def select(tables, unit, definitions):
    values, missing = {}, {}
    for key, m in definitions.items():
        row = tables[m.table].get((unit, m.code))
        number, status = value(row, m.column, flagged=m.table in ITEM_TABLES, unit=m.unit)
        values[key] = number
        if number is None:
            missing[key] = status
    return values, missing


def breakdowns(tables, key):
    unit = key["unitid"]
    fields, ranks = [], []
    for group, (cip, _) in FIELDS.items():
        cells = {}
        for name, (suffix, _) in LEVELS.items():
            row = tables["EF2024CP"].get((unit, group * 100 + suffix))
            if row is not None and row["CIPCODE"] != cip:
                raise ValueError(f"专业分类码不匹配 {unit} {cip}")
            number, status = value(row, "EFTOTLT")
            if status not in ("R", "absent"):
                raise ValueError(f"请检查专业单元 {unit} {cip} {status}")
            cells[name] = number
        fields.append(dict(key, cipcode=cip, **cells))
    for status in STATUS:
        row = tables["S2024_SIS"].get((unit, status))
        cells = {}
        for name, (column, _) in RANKS.items():
            number, flag = value(row, column)
            if flag not in ("R", "absent"):
                raise ValueError(f"请检查职级单元 {unit} {column} {flag}")
            cells[name] = number
        ranks.append(dict(key, facstat=status, **cells))
    return fields, ranks


def extract(cache):
    changed = check_cache(cache)
    mapping = read("crosswalk.json")
    units = identities(mapping)
    exclusions = {u for entry in mapping for u in entry["exclude_unitids"]}
    tables = {name: records(cache, name, (units | exclusions) if name == "HD2024" else units)
              for name in KEYS}
    institutions, fields, ranks, audit = [], [], [], []
    for entry in sorted(mapping, key=lambda r: r["school_id"]):
        unit = entry["unitid"]
        key = dict(school_id=entry["school_id"], unitid=unit)
        flags = {k: int(tables["FLAGS2024"][unit, None][k]) for k in FLAGS}
        if flags["PRCH_EF"] != -2 or flags["PRCH_HR"] != -2:
            raise ValueError(f"请复审跨报告单位的归并关系 {unit}")
        metrics, missing = select(tables, unit, MEASURES)
        controls, gaps = select(tables, unit, CONTROLS)
        institutions.append(dict(identity(entry, tables["HD2024"]), **metrics))
        audit.append(dict(key, flags=flags, missing=missing, controls=controls, controls_missing=gaps))
        groups, faculty = breakdowns(tables, key)
        fields.extend(groups)
        ranks.extend(faculty)
    return {
        "institutions.json": institutions, "field_counts.json": fields,
        "rank_counts.json": ranks, "controls.json": audit,
    }, changed
