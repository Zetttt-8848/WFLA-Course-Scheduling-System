"""GitHub-readable evidence and a narrowly scoped queue for the next source review."""
from __future__ import annotations

import csv
import html
import io
from urllib.parse import urlsplit

from ...verify import require
from . import cohort, decisions as d

TABLE = cohort.ROOT / "evidence.md"
OPEN = cohort.ROOT / "remaining.csv"
PLANS = cohort.ROOT / "anchors.csv"
PERIOD = {"current": "当版", "historical": "历史", "future": "未来", "cohort": "旧届起", "undated": "未标年"}
STATE = {"linked": "已关联", "excluded": "范围外", "unresolved": "待核", "index_only": "仅索引"}
VIA = {"reader": "正文", "index": "索引", "page": "原件校验", "http_404": "404"}
METRIC = dict(zip(d.METRICS, ("资料", "课号", "样表", "年级", "四年"), strict=True))


def _safe(value):
    return html.escape(str(value), quote=False).replace("|", "&#124;").replace("*", "&#42;").replace(
        "[", "&#91;").replace("]", "&#93;").replace("\n", " ")


def _link(title, url):
    require(urlsplit(url).scheme == "https" and not any(c in url for c in "<>|()\r\n\t "),
            "unsupported Markdown link")
    return "[" + _safe(title) + "](" + url + ")"


def _csv(header, rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    for row in rows:
        require(not any(str(cell).lstrip().startswith(("=", "+", "-", "@")) for cell in row),
                "unsafe CSV cell")
        writer.writerow(row)
    return out.getvalue()


def remaining(rows):
    return _csv(("school_id", "program_id", "name", "status", "reason", "directory_url"),
                ((r["school_id"], pid, r["name"], r["status"], r["finding"], r["url"])
                 for pid, r in sorted(rows.items()) if not r["references"]))


def anchors(rows):
    return _csv(("school_id", "program_id", "name", "period", "edition", "year", "term", "course",
                 "url", "section"),
                ((r["school_id"], pid, r["name"], x["period"], x["edition"], year, term, course,
                  x["url"], x["section"]) for pid, r in sorted(rows.items()) for x in r["references"]
                 if d.SAMPLE in x["metrics"] for year, term, course in x["sample"]))


def _observation(ref):
    label = ("复核 · " if ref["phase"] == "recheck" else "") + VIA[ref["via"]]
    timing = PERIOD[ref["period"]] + (" " + ref["edition"] if ref["edition"] else "")
    if ref["metrics"]:
        use = "、".join(METRIC[m] for m in ref["metrics"])
    elif ref["use"] == "evidence":
        use = "初查线索"
    else:
        use = "排除" if ref["use"] == "excluded" else "背景"
    evidence = ref["observation"]
    if ref.get("codes") and d.NAMED in ref["metrics"]:
        evidence += " 课号示例 " + "、".join(ref["codes"]) + "。"
    return (use, _link(label, ref["url"]), timing, _safe(ref["section"]), _safe(evidence))


def table(rows):
    data = d.summary(rows)
    links = data["added"][d.EVIDENCE]
    lines = [
        "# 本科培养资料逐项复核",
        "",
        "[核对口径](README.md) · [原始缺口](cohort.csv) · [仍缺依据](remaining.csv) · "
        "[学期课号](anchors.csv) · [第二次核对](rechecks.jsonl)",
        "",
        f"按第十三版全部 {len(rows)} 个未关联招生 ID 查找。正文支持其中 {links} 个，"
        f"共 {data['credited_references']} 条入表观察。其余 {len(rows) - links} 个继续留在原分母。"
        "各个 ID 可以指向同一培养项目。仅凭课程材料不能判定实际开班、师生人数、排课效果或学校验收。",
        "",
        "专业名链接指向原始招生目录。下表按学校和名称排序，后续来源按校内编号对应。"
        "正文指校方公开页面或 PDF 的阅读结果，原件校验表示另有文件字节校验值。"
        "索引、失效页、背景及排除项均不增加指标。第二次核对保留第一次记录，逐项给出新依据。",
        "",
        "当版限明确标示 2026–27 或 2026 秋的来源。旧届起表示指定较早届别及以后，未标年不作当版处理。"
        "一条来源只按其自身证据计入相应列。未来提案只计资料。课号是证据样例，可能包含选项。",
        "",
        "|学校|原缺口|有正文|其中当版|仍缺依据|",
        "|---|---:|---:|---:|---:|",
    ]
    groups = {}
    for school in sorted(cohort.GAPS):
        group = sorted((r for r in rows.values() if r["school_id"] == school),
                       key=lambda r: (r["name"].casefold(), r["program_id"]))
        groups[school] = group
        n = sum(bool(r["references"]) for r in group)
        current = sum("current" in r["periods"] for r in group)
        lines.append(f"|[{school}](#{school.replace('.', '')})|{len(group)}|{n}|{current}|{len(group)-n}|")
    for school, group in groups.items():
        lines += ["", "## " + school, "",
                  "[初查记录](reviews/" + school.removesuffix(".edu") + ".jsonl)", "",
                  "|序|招生项目及稳定 ID 后缀|范围|结论|",
                  "|---:|---|---|---|"]
        for number, item in enumerate(group, 1):
            category = "、".join(PERIOD[p] for p in item["periods"]) or STATE[item["status"]]
            name = _link(item["name"], item["url"]) + " `" + item["program_id"].split("/")[-1] + "`"
            note = _safe(item["finding"])
            if item["overlap"]:
                note += " 相关编号组 `" + item["overlap"] + "`。"
            lines.append(f"|{number}|{name}|{category}|{note}|")
        lines += ["", "|序|计入项目或用途|来源|学年范围|页码或小节|核对事实或排除理由|",
                  "|---:|---|---|---|---|---|"]
        for number, item in enumerate(group, 1):
            for ref in item["observations"]:
                fields = [str(number), *_observation(ref)]
                lines.append("|" + "|".join(fields) + "|")
    return "\n".join(lines) + "\n"
