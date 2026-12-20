"""Offline, source-linked class-level review. Numbers use the local source unit."""
import argparse
from collections import Counter
from pathlib import Path

from ..catalogs.model import write_rows
from ..reports import export_book
from . import evidence_union, level_audit


def build(out):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    original=evidence_union.load("campus")
    enriched=level_audit.enriched()
    baseline={r["school_id"]:r for r in evidence_union.select(original,role="anchor")}
    anchors=evidence_union.select(enriched,role="anchor")
    records=list(level_audit.records())
    details=list(level_audit.meetings())
    direct=Counter(r["school_id"] for r in details if r["level"]=="ug")
    guidance=Counter(r["school_id"] for r in details if r["level"]=="ug_guidance")
    result=[["学校","学校 ID","学期","主来源","范围","单位","总记录","有时刻","原本科参考","复核后本科参考",
             "本科参考且有日期","一般指引另列","层次补证","班次入口","已知限制","个人资格","可用名额"]]
    for r in anchors:
        k=r["school_id"]
        if not r["ug_timed"] or baseline[k]["timed"]!=r["timed"]:
            raise ValueError("No timed evidence or changed base")
        if k in direct and r["ug_timed"]!=direct[k]:
            raise ValueError("Guidance merged into review")
        result.append([r["name"],k,r["term"],r["dataset"],r["scope"],r["unit"],r["records"],r["timed"],
                       baseline[k]["ug_timed"],r["ug_timed"],r["ug_dated"],guidance[k] if k in direct else None,
                       k in direct,r["source_example"],r["limitations"],None,None])
    review=[["学校 ID","来源","已查时段","课号数","逐号或校方规则","一般指引","其他","说明"]]
    index=[["学校 ID","来源","依据入口"]]
    for r in records:
        k=r["school_id"]
        review.append([k,r["dataset"],r["timed"],r["courses"],direct[k],guidance[k],
                       r["timed"]-direct[k]-guidance[k],r["note"]])
        index.extend([k,r["dataset"],src] for src in r["sources"])
    headers="school_id term dataset extract_index course section source_key days start end timezone first last level level_basis level_checked level_edition level_locator source level_source additional_source individual_permission enrollment_capacity".split()
    ledger=[["学校 ID","学期","来源","行","课号","班别","原表键","周几","开始","结束","时区","首日","末日","层次",
             "依据类别","复核日","版本","定位","班次","层次依据","补充网址","个人许可","可用容量","纳入增补"]]
    for r in details:
        r=dict(r,direct=r["level"]=="ug")
        ledger.append([*[r[h] for h in headers],r["direct"]])
    summary=[["本科相关时段核查","口径"],
             ["主来源","每校只列一组主参考。单位、校区和学科不同。总记录及不同来源之间不能求和。"],
             ["本科参考","按各校局部来源口径，可能含本研合开。只说明有时刻及本科关联，不代表每人都有资格。"],
             ["本批复核","此前主参考无本科层次标记的学校，逐条复核学科课号、注册处、目录或院系号段。"],
             ["直接证据",sum(direct.values())],["一般指引另列",sum(guidance.values())],
             ["空值","缺少证据或不适用。0 表示已查范围内计数为零。"],
             ["日期","补查时段中只有核到实际日期依据的记录有日期。不会套用大校历补齐。"],
             ["边界","这里没有学生名册、完整请求或共享师资，不计算全校 K、N 和可行率。"]]
    export_book(out/"undergraduate-levels.xlsx",{"阅读说明":summary,"逐校参考":result,"九校复核":review,
                                                "逐条明细":ledger,"依据索引":index})
    write_rows(out/"undergraduate-levels.jsonl",(dict(r,direct=r["level"]=="ug") for r in details))
    write_rows(out/"offering-anchors.jsonl",anchors)
    return dict(anchors=len(anchors),review=len(records),rows=len(details),direct=sum(direct.values()),
                guidance=sum(guidance.values()))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=Path("output/research"))
    print(build(cli.parse_args().out))
