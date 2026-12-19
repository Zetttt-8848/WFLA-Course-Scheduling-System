"""Validate offline logs and compare matched route-days, never individual time cells."""
from collections import defaultdict
import csv
from datetime import date, time
from io import StringIO
import json
import re
from statistics import mean, median

FIELDS = "CBUDHSLR"
STARTS = tuple(range(-120, 300, 30))


def _integer(v, maximum=1000000):
    if not isinstance(v, str) or not v.isascii() or not v.isdigit() or len(v) > 9 or int(v) > maximum:
        raise ValueError(f"请检查数字 {str(v)[:32]}，应为 0 至 {maximum} 的整数")
    return int(v)


def _raw10(raw):
    if not isinstance(raw, list) or len(raw) != 3:
        raise ValueError("原表需包含三个 10 秒格")
    result = [0] * 8
    for cell in raw:
        if not isinstance(cell, list) or len(cell) != 5:
            raise ValueError("原始小格应有 5 列")
        c, b, w, l, r = [_integer(val, mx) for val, mx in zip(cell, (1, 1, 2, 1000000, 1000000))]
        d = w == 2 and l + r == 0
        u = c or b
        result = [a + b for a, b in zip(result, [c, b, u, d, d and u, w == 1, l, r])]
    return result


def _check(row):
    values = [_integer(row[k], 3 if k not in "LR" else 3000000) for k in FIELDS]
    c, b, u, d, h, s, l, r = values
    if not (max(c, b) <= u <= min(c + b, 3) and max(0, d + u - 3) <= h <= min(d, u)
            and d + s <= 3 and (d < 3 or not l + r)):
        raise ValueError(f"{row['start_s']} 秒行的占用、等候或人次矛盾")
    if row.get("raw"):
        raw = json.loads(row["raw"])
        if row["mode"] == "10s":
            expected = _raw10(raw)
        elif isinstance(raw, list) and len(raw) == 8:
            expected = [_integer(v, 3000000) for v in raw]
        else:
            raise ValueError("半分钟原始记录格式不正确")
        if values != expected:
            raise ValueError(f"{row['start_s']} 秒行的原表与汇总不一致")
    return dict(zip(FIELDS, values))


def _clock(value):
    if not re.fullmatch(r"\d{2}:\d{2}:\d{2}", value, flags=re.ASCII):
        raise ValueError("请按 HH:MM:SS 填写铃声和末班交接时间")
    t = time.fromisoformat(value)
    if t.tzinfo or t.microsecond:
        raise ValueError("请在同一天内使用本地时刻")
    return t.hour * 3600 + t.minute * 60 + t.second


def read_log(content):
    """Read one 14-row UTF-8 CSV. Preserve missingness, including performance side effects."""
    reader = csv.DictReader(StringIO(content.decode("utf-8-sig")))
    required = set("version source mode date point role arm pair route start_s stopped stop_reason".split()) | set(FIELDS)
    names = reader.fieldnames or []
    if not required <= set(names) or len(names) != len(set(names)):
        raise ValueError("请上传观察簿导出的 CSV，列名需完整且不重复")
    rows = list(reader)
    if len(rows) != len(STARTS) or any(None in r or None in r.values() for r in rows):
        raise ValueError("每份文件需有完整的 14 行，缺测请保留空格")
    m = rows[0]
    variables = set(FIELDS) | {"start_s", "raw"}
    if any(r[k] != m[k] for r in rows for k in names if k not in variables):
        raise ValueError("同一份观察簿中的日期、点位或其他登记信息不一致")
    # Undo the exact spreadsheet escaping used by Logbook.csv, once.
    for key in ("point", "route", "pair", "plan", "timetable", "stop_reason", "notes", "left_ref", "right_ref"):
        if re.match(r"^'\s*['=+\-@＝＋－＠]", m.get(key, "")):
            m[key] = m[key][1:]
    if m["version"] != "1" or m["mode"] not in ("10s", "30s") or m["source"] not in ("synthetic", "field"):
        raise ValueError("暂不支持此观察簿版本、模式或来源")
    if m["role"] not in ("main", "neighbor") or m["arm"] not in ("baseline", "trial"):
        raise ValueError("请指定主点或邻点、参照或试点，练习记录不进入配对")
    if not all(m[k].strip() for k in ("point", "route", "date")):
        raise ValueError("请先登记日期、路线和点位")
    try:
        day = date.fromisoformat(m["date"])
    except ValueError as exc:
        raise ValueError("请用 YYYY-MM-DD 填写有效日期") from exc
    if m["stopped"] not in ("0", "1") or m.get("end_blocked", "") not in ("0", "1", ""):
        raise ValueError("请复核停止标记和窗口末状态")
    bins = []
    for start, r in zip(STARTS, rows):
        if r["start_s"] not in (str(start), f"{start:+d}"):
            raise ValueError("半分钟行必须从 −120 秒起按顺序排列")
        filled = sum(r[k] not in ("", "?") for k in FIELDS)
        if filled not in (0, len(FIELDS)):
            raise ValueError(f"{start} 秒行只填写了部分汇总值，请回观察簿核对")
        bins.append(_check(r) if filled else None)
    stop = m["stopped"] == "1"
    complete = not stop and None not in bins
    counts = {k: sum(b[k] for b in bins) if complete else None for k in FIELDS}
    last = None
    if m.get("bell"):
        _clock(m["bell"])
    if m.get("last_handoff") and m.get("bell"):
        last = _clock(m["last_handoff"]) - _clock(m["bell"])
    return dict(source=m["source"], route=m["route"].strip(), date=day.isoformat(), point=m["point"].strip(),
                role=m["role"], arm=m["arm"], pair=m["pair"].strip(), plan=m.get("plan", "").strip(),
                view=(m.get("left_ref", "").strip(), m.get("right_ref", "").strip()),
                bell=m.get("bell", ""), timetable=m.get("timetable", ""), stopped=stop, notes=m.get("notes", ""),
                reason=(m["stop_reason"] or "中止原因未填") if stop else ("存在缺测" if not complete else ""),
                j=counts["D"] * 10 if complete else None, counts=counts, last=last, bins=bins,
                **{k: _integer(m[k]) if m.get(k) else None for k in ("late_classes", "rework", "extra_minutes", "end_blocked")})


def baseline_weights(days):
    """No station mapping is inferred. Return one profile per confirmed point."""
    profiles = defaultdict(list)
    for d in days:
        if d["arm"] == "baseline" and d["j"] is not None and d["bins"]:
            profiles[d["point"]].append([b["D"] + b["S"] for b in d["bins"]])
    return [{"点位": point, "基线天数": len(series),
             **{str(t): round(mean(vals), 4) for t, vals in zip(STARTS, zip(*series))}}
            for point, series in profiles.items()]


def _diff(before, after, key):
    if before is None or after is None or before.get(key) is None or after.get(key) is None:
        return None
    return after[key] - before[key]


def evaluate(days, limits=None):
    """Use explicit pair labels only. A failed or unmatched day remains in disclosures."""
    if not days:
        raise ValueError("请至少导入一份记录")
    if len({d["route"] for d in days}) != 1 or len({d["source"] for d in days}) != 1:
        raise ValueError("一次只分析一条路线，合成记录与现场记录须分开")
    if any(len({d["point"] for d in days if d["role"] == role}) > 1 for role in ("main", "neighbor")):
        raise ValueError("同一轮对照应使用固定的主点和邻点")
    if len({d["point"] for d in days}) != len({d["role"] for d in days}):
        raise ValueError("主点与邻点不能重名")
    risks, excluded, pairs, flags = [], [], [], []
    groups = defaultdict(dict)
    seen = {}
    for d in days:
        label = f"{d['date']} · {d['point']}"
        if d["stopped"]:
            risks.append(label + " · " + d["reason"])
        if d["date"] in seen and seen[d["date"]] != (d["arm"], d["pair"], d["plan"]):
            raise ValueError(f"{label} 同一路线同一天只能对应一个方案和配对编号")
        seen[d["date"]] = (d["arm"], d["pair"], d["plan"])
        key = (d["arm"], d["role"])
        group = groups[(d["pair"], "" if d["pair"] else d["date"])]
        if key in group:
            raise ValueError(f"{label} 同组同角色重复，请检查文件和配对编号")
        group[key] = d
    points = [dict(日期=d["date"], 点位=d["point"], 配对=d["pair"], 阶段="参照" if d["arm"] == "baseline" else "试点",
                   方案=d["plan"], 课表=d["timetable"], 主或邻="主" if d["role"] == "main" else "邻",
                   J秒=d["j"], 单侧格=d["counts"]["S"], 左向右=d["counts"]["L"], 右向左=d["counts"]["R"],
                   末格仍堵=d["end_blocked"], 末班相对秒=d["last"], 迟到班数=d["late_classes"], 返工=d["rework"],
                   新增分钟=d["extra_minutes"], 缺测或中止=d["reason"], 备注=d["notes"]) for d in days]
    for (code, unpaired), group in sorted(groups.items()):
        a, b = (group.get((arm, "main")) for arm in ("baseline", "trial"))
        if not code or not a or not b or a["j"] is None or b["j"] is None or any(d["stopped"] for d in group.values()):
            excluded.append((code or unpaired) + " · " + ("未配对" if not code else "主点不完整或当天中止"))
            continue
        if (date.fromisoformat(a["date"]).weekday() != date.fromisoformat(b["date"]).weekday()
                or a.get("view") != b.get("view")):
            excluded.append(code + " · 星期或左右参照不同")
            continue
        neighbors = [group.get((arm, "neighbor")) for arm in ("baseline", "trial")]
        adjacent = None
        if (all(n and n["date"] == main["date"] and main["bell"] and n["bell"]
                and _clock(n["bell"]) == _clock(main["bell"]) for n, main in zip(neighbors, [a, b]))
                and neighbors[0].get("view") == neighbors[1].get("view")):
            adjacent = _diff(*neighbors, "j")
        last = _diff(a, b, "last")
        workload = _diff(a, b, "extra_minutes")
        late = _diff(a, b, "late_classes")
        pairs.append(dict(配对=code, 参照J秒=a["j"], 试点J秒=b["j"], 差值秒=b["j"]-a["j"],
                          邻点变化秒=adjacent, 末班变化秒=last, 迟到班变化=late, 负担变化分钟=workload,
                          返工变化=_diff(a, b, "rework"), 单侧格变化=_diff(a["counts"], b["counts"], "S"),
                          左向右变化=_diff(a["counts"], b["counts"], "L"), 右向左变化=_diff(a["counts"], b["counts"], "R")))
        if any(v is None for v in (adjacent, last, late, workload)):
            flags.append(code + " · 邻点同步或交接信息不足，无法排除副作用")
        if not a["plan"] or not b["plan"] or a["plan"] == b["plan"]:
            flags.append(code + " · 请核实两日的不同方案编号")
        if limits:
            for value, field, label in [(adjacent, "neighbor", "邻点"), (last, "last", "末班"),
                                        (late, "late", "迟到班数"), (workload, "work", "工作量")]:
                if value is not None and value > limits[field]:
                    flags.append(code + " · " + label + "变化超过预设值")
    diffs = [p["差值秒"] for p in pairs]
    med = median(diffs) if diffs else None
    decision = "仅描述结果，等待预设判据与人工复核"
    if risks:
        decision = "存在中止日，先报告校方并核查"
    elif not pairs:
        decision = "没有完整配对，仅列出可用基线与缺口"
    elif all(p["参照J秒"] == p["试点J秒"] == 0 for p in pairs):
        decision = "对堵均为零，复核双向慢行等其他指标"
    elif limits:
        if flags or excluded or len(pairs) < limits["minimum_pairs"]:
            decision = "先查缺口与副作用，再决定是否调整"
        elif med > -limits["improvement"]:
            decision = "未达到预设改善量，复核方案"
        else:
            decision = "达到所填指标，交由负责人复核"
    return dict(pairs=pairs, median=med, improved=sum(x < 0 for x in diffs), limits=limits,
                low=min(diffs, default=None), high=max(diffs, default=None), warnings=flags, risks=risks,
                excluded=excluded, days=points, profiles=baseline_weights(days), decision=decision)


def example_days():
    days = []
    for idx, (before, after, adj, delay) in enumerate([(100, 60, 0, 0), (70, 50, 10, 0),
                                                      (60, 70, 0, 0), (90, 50, 30, 120), (80, 50, 0, 0)]):
        for trial in (False, True):
            for neighbor in (False, True):
                j = (20 + adj * trial) if neighbor else (after if trial else before)
                days.append(dict(date=f"2026-11-{2+idx+7*trial:02d}", role="neighbor" if neighbor else "main",
                                 source="synthetic", point="N" if neighbor else "M", arm="trial" if trial else "baseline",
                                 pair="ABCDE"[idx], plan="B" if trial else "A", timetable="示例", route="A",
                                 stopped=False, reason="", notes="合成配对，未提供的伴随指标留空", j=j, bins=None,
                                 counts=dict.fromkeys(FIELDS), last=(300+trial*delay) if not neighbor else None,
                                 late_classes=None, rework=None, end_blocked=None, extra_minutes=None, bell="12:00:00"))
    return days
