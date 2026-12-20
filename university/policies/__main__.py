"""Inspect profiles, expand weekdays to local dates, or export the evidence index."""
from argparse import ArgumentParser
from datetime import date, time
import json
import sys

from . import coverage, load_profiles, review_pattern, teaching_dates


def tables(profiles):
    summaries = [["学校域名", "学期", "制式", "开课", "末次常规授课", "适用范围",
                  "整日停课区间", "换日", "部分日", "短学段", "模板去重", "观察条目",
                  "精确命中模板", "全校班次总数", "实际参测班次", "开课来源", "结束来源"]]
    exceptions = [["学校域名", "类型", "名称或所用课表", "首日", "末日", "开始界限",
                   "结束界限", "证据状态", "来源编号", "链接"]]
    patterns = [["学校域名", "证据状态", "星期组合", "开始", "结束", "范围与标识",
                 "版本", "来源编号", "链接", "解释", "地点", "是否有条件启用"]]
    rules = [["学校域名", "领域", "规则或提醒", "证据状态", "版本", "来源编号", "链接"]]
    sources = [["学校域名", "来源编号", "网址", "版本", "字段或表", "提取日期", "转换方式"]]
    gaps = [["学校域名", "未决事项"]]
    for key, p in profiles.items():
        c, refs, obs = p["calendar"], p["sources"], coverage(p)
        summaries.append([key, p["term"], p["system"], date.fromisoformat(c["first"]),
                          date.fromisoformat(c["last"]) if c["last"] else None,
                          p["scope"], obs["break_ranges"], obs["substitutions"], obs["partial_days"],
                          obs["short_sessions"], obs["template_slots"], obs["observed_rows"],
                          obs["observed_template_matches"], obs["official_all_sections"],
                          obs["sections_evaluated"], refs[c["source"]]["url"],
                          refs[c.get("last_source", c["source"])]["url"] if c["last"] else None])
        for field, desc in (("breaks", "停课"), ("overrides", "换日"), ("windows", "部分日可排区间"),
                            ("subterms", "短学段")):
            for r in c[field]:
                start = (">" if r.get("start_exclusive") else "") + r["start"] if "start" in r else None
                exceptions.append([key, desc + (" / " + r["kind"] if field == "subterms" else ""),
                                   r.get("name", r.get("follows")),
                                   date.fromisoformat(r.get("first", r.get("date"))),
                                   date.fromisoformat(r.get("last", r.get("date"))),
                                   start, r.get("end"), r["status"], r["source"], refs[r["source"]]["url"]])
        for r in p["templates"] + p["observed"]:
            src = refs[r["source"]]
            patterns.append([key, r["status"], r["days"], time.fromisoformat(r["start"]),
                             time.fromisoformat(r["end"]), r["label"], src["edition"],
                             r["source"], src["url"], r.get("basis"),
                             r.get("room") or r.get("campus"), "是" if r.get("conditional") else None])
        for r in p["rules"]:
            src = refs[r["source"]]
            rules.append([key, r["kind"], r["detail"], r["status"], src["edition"],
                          r["source"], src["url"]])
        for source_id, s in refs.items():
            sources.append([key, source_id, s["url"], s["edition"], s["locator"],
                            date.fromisoformat(s["extracted"]), s["method"]])
        gaps.extend([key, note] for note in p["gaps"])
    notes = [
        ["项目", "解释"],
        ["范围", "2026 秋季本科公开资料。课程实际注册、教师可用性与房间可用性未测。"],
        ["日历", "时间按校区当地时钟，日期含首尾。换日替代该日原课表。部分日区间为证据允许的外界限。"],
        ["短学段", "instruction 为授课边界，session 可能含考试。approximate 仅是约略日期。"],
        ["时段", "MTWRFSU 对应星期一至日。template 为模板样例，observed 为公开班次时段。"],
        ["解释", "daily 为逐日时段，combination 为组合示例，maximum 为时长上限，historical 为旧表，instruction 仅含教学时间。"],
        ["时间口径", "部分学校公布名义占用时间，部分公布教学时间。换课、退场和课中休息不能统一当作步行时长。"],
        ["模板对照", "同校样本与提取的模板精确比对星期、开始和结束。未命中可能源于模板不全或版本、院系差异。"],
        ["规则", "confirmed 为所列范围内的明文信息，guidance 为建议，historical 是历史文件，uncertain 为待确认。"],
        ["空值", "空白表示未知或没有可用比较。零条已提取不代表学校没有相应制度。"],
        ["来源", "学校域名与来源编号共同定位一项来源。点击查看来源需要联网。"],
    ]
    return {"逐校覆盖": summaries, "口径": notes, "日历例外": exceptions,
            "每周时段": patterns, "排课规则": rules, "来源": sources, "缺口": gaps}


def main():
    profiles = load_profiles()
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--school", choices=tuple(profiles))
    parser.add_argument("--days")
    parser.add_argument("--first")
    parser.add_argument("--last")
    parser.add_argument("--session")
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--xlsx")
    parser.add_argument("--review", action="store_true",
                        help="Check weekly clock evidence only; requires school, days, start and end")
    args = parser.parse_args()
    if args.school:
        profiles = {args.school: profiles[args.school]}
    if args.xlsx:
        from university.reports import export_book
        export_book(args.xlsx, tables(profiles))
    if args.review:
        if not all((args.school, args.days, args.start, args.end)) or any(
                (args.first, args.last, args.session)):
            parser.error("--review needs --school, --days, --start and --end without date filters")
        try:
            result = review_pattern(profiles[args.school], args.days, args.start, args.end)
            result["sources"] = profiles[args.school]["sources"]
            print(json.dumps(result, ensure_ascii=(sys.stdout.encoding or "").lower() != "utf-8",
                             indent=2))
        except ValueError as exc:
            parser.error(str(exc))
    elif args.days:
        if not args.school:
            parser.error("Specify --school with --days")
        try:
            print(json.dumps(teaching_dates(profiles[args.school], args.days, args.first, args.last,
                                            start=args.start, end=args.end, session=args.session)))
        except ValueError as exc:
            parser.error(str(exc))
    else:
        if any([args.first, args.last, args.start, args.end, args.session]):
            parser.error("Specify --days and --school for a calendar query")
        print(json.dumps({k: coverage(v) for k, v in profiles.items()}, indent=2))


if __name__ == "__main__":
    main()
