"""Conservative, reproducible counts of published undergraduate instructional meeting rows."""
from __future__ import annotations
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
import argparse
from ..policies import rosters,offerings,load_profiles,teaching_dates
from ..catalogs.requirements.mit import read_subjects
from ..inventory import data,as_table
from ..reports import export_book
from . import mit


def times(school):
    if school=="mit.edu":
        for course in mit.courses():
            if course["flags"].get("cancelled"):
                continue
            for s in course["sections"]:
                if s["status"]!="timed" or s["code"]=="QUIZ" or s["code"].startswith("Z"):
                    continue
                for t in s["slots"]:
                    yield dict(school_id=school,subject=course["course"].split(".")[0],course=course["course"],
                               ref=course["course"]+" "+s["code"],days=t["days"],start=t["class_begin"],
                               end=t["class_finish"],first=s["explicit_first"] or course["flags"].get("first"),
                               last=s["explicit_last"] or course["flags"].get("last"),
                               audience="U catalog match, institutional dates not imputed",room=t["room"],
                               term="2026-fall",source=mit.PDF+"#page="+str(s["page"]))
        return
    if school=="illinois.edu":
        stream=offerings.meetings(school)
    elif school in ("cornell.edu","columbia.edu"):
        stream=rosters.meetings(school)
    else:
        raise ValueError("No undergraduate meeting-level extract in this release")
    for e in stream:
        if e["clock_status"]!="fixed":
            continue
        if school=="illinois.edu":
            if not e["undergraduate_hours"] or set(e["section_flags"]) & {"graduate_restricted","not_for_ug"}:
                continue
            audience="course-level undergraduate credit, no explicit graduate-only flag"
        else:
            if e["ug_target"] is None:
                continue
            audience=e["ug_target"]
            if school=="cornell.edu" and (e["campus"]!="MAIN" or e["location"]!="ITH"):
                continue
        out={k:e[k] for k in ("school_id","term","subject","course","ref","days","start","end","first","last","source")}
        yield dict(**out,audience=audience,room=e.get("location_id"))


def minute(clock):
    return int(clock[:2])*60+int(clock[-2:])


def stats(rows):
    starts=Counter(r["start"] for r in rows)
    durations=Counter(minute(r["end"])-minute(r["start"]) for r in rows)
    patterns=Counter(r["days"] for r in rows)
    def top(counter):
        return min(counter,key=lambda k:(-counter[k],k)) if counter else None
    return dict(meeting_patterns=len(rows),distinct_codes=len(set(r["course"] for r in rows)),
                reference_ids=len({(r["course"],r["ref"]) for r in rows}),
                dated=sum(bool(r["first"] and r["last"]) for r in rows),
                with_location=sum(bool(r["room"]) for r in rows),
                starts_before_0900=sum(r["start"]<"09:00" for r in rows),
                finishes_after_1730=sum(r["end"]>"17:30" for r in rows),
                modal_duration=top(durations),modal_days=top(patterns),modal_start=top(starts),
                total_nominal_weekly_minutes=sum(len(r["days"])*(minute(r["end"])-minute(r["start"])) for r in rows))


@lru_cache(maxsize=1)
def reviews():
    return {s:stats(list(times(s))) for s in ("mit.edu","cornell.edu","columbia.edu","illinois.edu")}


def progress_rows():
    for school in ("columbia.edu","cornell.edu"):
        summary=rosters.summarize(school)
        yield dict(school_id=school,term=summary["term"],scenario_id="public_roster",
                   run_id="roster-v1",evidence_type="real_partial",status="reference_only",
                   coverage={k:v for k,v in summary.items() if k not in ("school_id","term")},
                   blocker="registration_rules_and_shared_seats_incomplete",
                   artifact_path="university/policies/ROSTERS.md")
    yield dict(school_id="mit.edu",term="2026-fall",scenario_id="public_roster",run_id="mit-timing-v1",
               evidence_type="real_partial",status="reference_only",coverage=mit.summary(),
               blocker="catalog_level_crosscheck_not_individual_eligibility",
               artifact_path="university/observations/mit-fall/subjects.jsonl")
    info=data("catalogs/requirements/mit-data/coverage.json")
    yield dict(school_id="mit.edu",term="undated",scenario_id="published_requirements",run_id=info["schema"],
               evidence_type="real_partial",status="reference_only",coverage=info["metrics"],
               blocker="term_specific_degree_rules_and_approvals_not_certified",
               artifact_path="university/catalogs/requirements/mit-data/coverage.json")
    for s,r in reviews().items():
        yield dict(school_id=s,term="2026-fall",scenario_id="undergraduate_meeting_patterns",
                   run_id="scoped-v1",evidence_type="real_partial",status="reference_only",coverage=r,
                   blocker="published_patterns_only",artifact_path="university/observations/review.py")


def tables():
    overview=[]
    units=[]
    frequency=[]
    for s,r in reviews().items():
        overview.append(dict(school_id=s,**r))
        by=defaultdict(list)
        freq=Counter()
        for x in times(s):
            by[x["subject"]].append(x)
            freq[x["days"],x["start"],x["end"]]+=1
        for subject,rows in sorted(by.items()):
            units.append(dict(school_id=s,subject=subject,**stats(rows),
                              example=rows[0]["course"],source_example=rows[0]["source"]))
        for (days,a,b),n in sorted(freq.items()):
            frequency.append(dict(school_id=s,days=days,begin=a,end=b,minutes=minute(b)-minute(a),observations=n))
    courses=[]
    labels={r["id"]:r for r in read_subjects()}
    for x in mit.courses():
        code=x["course"]
        fields=labels[code]
        courses.append(dict(id=code,room_schedule_page=x["pdf_page"],level=fields["level"],
                    lecture_recitation=(x["units"] or [None]*3)[0],lab=(x["units"] or [None]*3)[1],
                    preparation=(x["units"] or [None]*3)[2],catalog_units=fields.get("unit_parts"),
                    unit_match=(fields["unit_parts"]==x["units"] if x["units"] and fields.get("unit_parts") else None),
                    time_rows=sum(t["status"]=="timed" for t in x["sections"]),
                    same_as=x["same_as"],meets_with=x["meets_with"],flags=x["flags"],source=mit.PDF+"#page="+str(x["pdf_page"]),
                    catalog=mit.INDEX+x["undergrad_source"][0][0]+"/"))
    notes=[["对象","范围和解释"],
           ["共同口径","2026 秋发布的周内时段。按原始来源行和分段时刻计数。一个时段可在一周出现多次。"],
           ["限制","不同课号可能共用同一教室或合班。未按学生人数加权，不推断实际就读人数、教学负荷或空闲教室。"],
           ["Illinois","仅保留有本科课时字段且未见明确研究生专属标志的固定时刻。不能据此确认该班向每位本科生开放。"],
           ["Columbia","College Bulletin 的 UN 和 GU。后者本科研究生共用，具体报名权限另核。"],
           ["Cornell","MAIN 校区 ITH 地点和 UG 职业码。入学限制、组合班与等候名单不按开放处理。"],
           ["MIT","独立目录 U 标签匹配 9 月 29 日课表。采用学校前后各 5 分钟的上课时刻。未补逐班日期。"],
           ["MIT 学时","依次为每周讲授或习题、实验、课外准备单位。目录版本未确证一致。避免把同一课程多个组件重复相加。"],
           ["不在本表","Caltech 尚未核实逐班初始日期与明确本科层次，保留在原始时段核查。缺失不代表未开课。"]]
    return {"读表说明":notes,"时段来源样本":as_table(overview),"科目时段":as_table(units),
            "星期与时间":as_table(frequency),"MIT 学时交叉核查":as_table(courses)}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",default="output/research/meeting-patterns.xlsx")
    export_book(Path(cli.parse_args().out),tables())
    for key,v in reviews().items():print(key,v)
