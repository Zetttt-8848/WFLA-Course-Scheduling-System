"""Installable 11-sheet equivalent, no JS runtime, values from the normalized rows."""
from collections import defaultdict
from datetime import date, time
from statistics import median
from university.reports import export_book


def report(data, path):
    from .replay import read
    schools, rows = data["schools"], data["detail"]
    paths = [(s,m) for s in schools for m in s["majors"]]
    blocks = [(s,b) for s in schools for b in s["blocks"]]
    groups = defaultdict(list)
    schools_by_id = {s["id"]:s for s in schools}
    for x in rows:
        groups[x["id"], x["subject"]].append(x)
    def day(x):
        return date.fromisoformat(x) if x else None
    def hm(x):
        return time.fromisoformat(x) if x else None
    def minutes(t):
        return hm(t).hour * 60 + hm(t).minute
    def links(m):
        return [m.get(k) for k in ("url", "extra_url", "third_url")]
    def stats(g):
        timed = [x for x in g if x["start"]]
        return [len({x["course"] for x in g}), len({x["ref"] for x in g}), len(g), len(timed),
                len(g)-len(timed), median(x["minutes"] for x in timed) if timed else None,
                hm(min((x["start"] for x in timed), default=None)),
                hm(max((x["end"] for x in timed), default=None))]
    a = ["课程号数","班次","行数","固定时段","待核时段","中位分钟","最早开始","最晚结束"]
    cross = [["来源组","学校","科目",*a,"时间齐全班","多行班","来源"]]
    freq = [["来源组","学校","科目","定时行数",*[f"{t} 分" for t in (50,75,80,110)],
             "其他分钟",*"一二三四五六日"]]
    level = [["来源组","学校","科目","课号首位（非年级）",*a]]
    detail = [["来源组","学校","科目","课程号","班号","班别","类型","行序","总行数","星期","开始",
               "结束","分钟","起日","止日","时间齐全","说明"]]
    for i, ((sid,subject),g) in enumerate(groups.items(),1):
        key = [f"S{i:02}", schools_by_id[sid]["cn"],subject]
        cross.append([*key,*stats(g),sum(x["index"]==1 and x["complete"] for x in g),
                      sum(x["index"]==2 for x in g),g[0]["url"]])
        fixed = [x for x in g if x["start"]]
        counts = [sum(x["minutes"] == t for x in fixed) for t in (50,75,80,110)]
        freq.append([*key,len(fixed),*counts,len(fixed)-sum(counts),
                     *(sum(d in x["days"] for x in fixed) for d in "MTWRFSU")])
        if schools_by_id[sid]["domain"] in ("cornell.edu", "illinois.edu"):
            for n in sorted({x["course"].split()[1][0] for x in g}):
                level.append([*key,n,*stats([x for x in g if x["course"].split()[1][0]==n])])
        for x in g:
            detail.append([*key, x["course"],x["ref"],x["section"],x["type"],x["index"],x["total"],
                           x["days"],hm(x["start"]),hm(x["end"]),x.get("minutes"),day(x["first"]),
                           day(x["last"]),x["complete"],x.get("note")])
    years = [["方向","学校数","路径数","大一","大二","大三","大四","四年均有记录"]]
    for field in sorted({m["field"] for s,m in paths}):
        ms = [(s,m) for s,m in paths if m["field"]==field]
        years.append([field,len({s["domain"] for s,m in ms}),len(ms),
                      *(sum(bool(m["years"][i]) for s,m in ms) for i in range(4)),
                      sum(all(m["years"]) for s,m in ms)])
    export_book(path, {
        "调研总览":[["本科快照","数值","范围"],
                   ["学校数",len(schools),"2027 National Universities 排名不高于 40，含并列"],
                   ["专业路径",len(paths),"包含历史版本和可选路径"],
                   ["四年均有记录",sum(all(m["years"]) for s,m in paths),"年级线索可能是申报或论文节点"],
                   ["班次",len({(x["id"],x["subject"],x["ref"]) for x in rows}),"逐班样本只涵盖四校"],
                   ["记录",len(rows),"多时段的班号可有多行"],
                   ["固定时间行",sum(bool(x["start"]) for x in rows),"无时间的班次不能视为空闲"],
                   ["假设组合",sum(x["cases"] for x in data["benchmark"]),"只测时间冲突，不计入整校验收"]],
        "逐校对照":[["排名","学校","学校英文名","标识","制度","学段","首日","末日","口径","来源","补充"],
                 *([s["rank"],s["cn"],s["en"],s["domain"],s["system"],c["term"],day(c["first"]),
                    day(c["last"]),c["note"],c["url"],c.get("extra_url")] for s in schools for c in [s["calendar"]])],
        "专业与年级":[["学校","路径","方向","大一","大二","大三","大四","版本","说明","来源","补充","附加"],
                    *([s["cn"],m["name"],m["field"],*m["years"],m["edition"],m["other"],*links(m)] for s,m in paths)],
        "分年统计":years,
        "周课时段":[["学校","记录类型","星期","上课","下课","单次分钟","适用条件","学期","来源"],
                  *([s["cn"],b["kind"],b["days"],hm(b["start"]),hm(b["end"]),minutes(b["end"])-minutes(b["start"]),
                     b["label"],b["term"],b["url"]] for s,b in blocks)],
        "学科统计":cross,"日常分布":freq,"按课号分层":level,"班次明细":detail,
        "组合检验":[["学校","科目","各科课程数","组合","首班可排","允许换班可排","仍冲突","时间可行率"],
                  *([schools_by_id[r["id"]]["cn"]," × ".join(r["fields"])," × ".join(map(str,r["pool"])),
                     r["cases"],r["baseline"],r["success"],r["cases"]-r["success"],r["success"]/r["cases"]]
                     for r in data["benchmark"])],
        "方法与口径":[["项目","说明","出处"],
                   ["证据","2026-12-19 摘录。星期 R 表示周四。模板与公布班次分列。",None],
                   ["课号","只表示课程层级。分年统计使用培养资料中的明确节点。",None],
                   ["课表","有固定时间的时段行用于计算中位时长。合课可能有多个课号。",None],
                   ["Cornell","1100–4999 本科","https://courses.cornell.edu/general-information/course-numbering/"],
                   ["UIUC","100–399 状态均 A","https://catalog.illinois.edu/general-information/"],
                   *([schools_by_id[x["id"]]["cn"],x["scope"],x["url"]] for x in read("sources.json")["other"]),
                   *([k,"排名范围、发布日期及二手资料核对",v] for k,v in read("ranking.json")["sources"].items())]
    })
