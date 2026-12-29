"""Readable publication and machine tables. No campus acceptance values are populated."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path

from .audit import verify
from .extension import assemble
from .pilot import pilot_data
from .review import HERE, require


def lines(rows):
    return "".join(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n" for r in rows)


def tabs(d):
    base = d["base"]
    x = base["sources"]
    sections=[]
    for r,s in zip(d["sections"], d["timing_variants"]["by_section"], strict=True):
        require(r["section"]==s["section"],"Sensitivity join")
        sections.append({**r, "conditional":{k:v for k,v in s.items() if k!="section"}})
    links = [dict(key=k,url=url,reviewed_utc=d["extra"]["reviewed_utc"],
                  method="public_html" if k not in ("syllabus","code") else "public_pdf")
             for k,url in x["sources"].items()]
    for k,url in d["extra"]["sources"].items():
        links.append(dict(key=k,url=url,reviewed_utc=d["extra"]["reviewed_utc"],
                          method="indexed_only" if k=="theatre_listing" else "public_html"))
    for e in x["options"]:
        links.append(dict(key=f'E{e["number"]:02d}',url=e["source"],reviewed_utc=d["extra"]["reviewed_utc"],
                          method="public_html"))
    pilot = pilot_data()
    for name,key in (("pilot","source"),("capstone","about")):
        links.append(dict(key=name,url=pilot[key],reviewed_utc=pilot["retrieved_utc"],method="public_html"))
    require(len({r["key"] for r in links})==len(links)==len({r["url"] for r in links}),"Source key")
    event_rows=[]
    for event in x["options"]:
        number=event["number"]
        for k,(day,start,end) in enumerate(event["clock_rows"],1):
            event_rows.append(dict(topic=number,choice=k,day=day,start=start,end=end,
                status=("flexible" if "flex" in event else "unknown_end" if end is None else "fixed"),
                after_heading=("heading_end" in event and day>event["heading_end"]),
                source=f"E{number:02d}"))
    fields=("schema","term","retrieved_utc","campus","course","credits")
    report=dict(**{k:x[k] for k in fields}, reviewed_utc=d["extra"]["reviewed_utc"],digest=base["digest"],
                extra_digest=d["extra_digest"],status=base["status"],evidence_type=base["evidence_type"],
                validation=verify(d),
                sections={k:v for k,v in base["sections"].items() if k!="due_by_section"},
                events=base["events"],timing={k:v for k,v in base["timing"].items() if k!="section_screens"},
                by_topic=dict(sorted(Counter(r["topic"] for r in d["conflicts"]).items())),
                by_session={i:sum(r["session"]==i for r in d["conflicts"]) for i in range(1,12)},
                teaching=d["extra"]["teaching"],
                separate_spring_pilot={k:v for k,v in d["pilot"].items() if k!="rows"},
                variants={k:v for k,v in d["timing_variants"].items() if k!="by_section"},
                example_routes=d["routes"],writing_requirements=d["writing"],
                credit_examples=base["conditional_examples"],admissions=base["admissions"],
                available_seats=None,validated_assignments=None,holdout_eligible=False,
                N=None,K=None,pass_95=None,hard_violations=None)
    return {"sections.jsonl":lines(sections),"activities.jsonl":lines(event_rows),
            "clashes.jsonl":lines(d["conflicts"]),"sources.jsonl":lines(links),
            "pilot_rows.jsonl":lines(d["pilot"]["rows"]),
            "checks.json":json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+"\n"}


def compose(d,report):
    x=d["base"]["sources"]
    m,e,t=report["sections"],report["events"],report["timing"]
    v=report["variants"]
    staff=report["teaching"]
    limits=staff["exclusive_title_bins"]
    pilot=pilot_data()
    spring=report["separate_spring_pilot"]
    u={**x["sources"],**d["extra"]["sources"]}
    def event(n):
        return x["options"][n-1]["source"]
    def count(k):
        return f'{t[k]:,}'
    def link(k,txt):
        return f"[{txt}]({u[k]})"

    output = [
        "# Notre Dame · How a neighborhood changes the schedule",
        "",
        "**MOR 10101, Fall 2026 · University of Notre Dame, Indiana**",
        "",
        "Use [the neighborhood list]("+u["advising"]+") to compare two nearby sections. "
        "Friday section 20 appears under God Quad, yet its heading starts at 23. "
        "Monday section 23 appears both in that heading and in the list. Both times are known. "
        "The registration status of section 20 needs confirmation.",
        "",
        "**圣母大学本科一年级研讨课**。学生应选择与住宿区相符的班级。"
        "周五的 20 班列在 God Quad 明细内，标题却从 23 班开始。"
        "下面保留标题、明细和两者一致的范围，五个有歧义的班不自动视为可选或取消。"
        "本研究没有全校原始请求、学生资格、可用席位、教室和已获配名单，正式验收仍无法判断。",
        "",
        f"[{m['details']} sections](sections.jsonl) · [{e['listed_clocks']} event rows](activities.jsonl) · "
        f"[{t['overlaps']} class–event clashes](clashes.jsonl) · [Checks](checks.json) · "
        "[Sources](sources.jsonl) · [Methods and reproduction](METHOD.md)",
        "",
        "## Which sections belong to each group? · 住宿区与班次",
        "",
        "MOR 10000 is a preassigned NOVO registration marker. Only MOR 10101 takes a seat and "
        "carries one academic credit. PATH may warn about the preassigned marker. A NOVO eligibility "
        "error still needs investigation. The advising page describes additional seat releases during "
        "registration. No exact release, occupancy or vacancy series is supplied.",
        "",
        "| Neighborhood | Tag | Member labels | Detail rows | Heading range | Agreed rows | Weekly times, detail | Weekly times, agreed |",
        "| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |",
    ]
    for row,src in zip(m["neighborhoods"],x["groups"],strict=True):
        a,b = src["heading"]
        output.append(f'| {row["quad"]} | {row["tag"]} | {row["members"]} | {row["detail"]["sections"]} | '
                      f'{a}–{b} | {row["unambiguous"]["sections"]} | {row["detail"]["distinct_clocks"]} | '
                      f'{row["unambiguous"]["distinct_clocks"]} |')
    output.extend([
        "",
        "The headings omit 20–22 and claim 69–70 in both East and South. The detail lists put 69–70 "
        "only in South. All 122 remain in the timetable. A heading-only count would give 121 claims "
        "on 119 unique IDs. There are 117 agreements. Member labels include Holy Cross Gateway and "
        "a temporary housing location. They are not a census of occupied buildings.",
        "",
        f"The {link('calendar','Registrar calendar')} and [syllabus, pp. 1–2]({u['syllabus']}#page=1) "
        f"give 11 weekly sessions of 75 minutes per section, {m['minutes']:,} planned section-minutes "
        f"over {m['meetings']:,} meetings. They occupy {m['unique_clocks']} distinct weekday/time combinations. "
        f"The maximum is {m['peak_concurrent']} simultaneous sections on Mondays, 15:30–16:45. "
        "September 7 remains a class day. The week of October 19 is excluded.",
        "",
        "MOR 10000 只标识住宿区，不能重复计成一门课。20–22 班没有标题覆盖，"
        "69–70 班同时落在 East 和 South 的标题范围内。五个班都保留在时段核算中。"
        "校历明确 9 月 7 日照常上课，10 月 17 至 25 日放假。实际教室、班额和增开席位需要另行核实。",
        "",
        "## Who needs the course? · 新生、转学与联合项目",
        "",
        f"- {link('core','Notre Dame first-years')} take the seminar in the fall. The University Seminar "
        "(USEM) and Writing and Rhetoric are separate first-year obligations in either order. A USEM can "
        "cover a second core area without a second seat. With confirmed advanced writing credit, the "
        "WRIT replacement may come later. WR 13200 also includes 10–12 off-campus hours without dated times.",
        f"- [Academic Code §2.2.1.4, p. 4]({u['code']}#page=4) exempts degree-seeking transfer students "
        "from the first-year seminar. The senior capstone still applies. For a transfer under a formal "
        f"[cooperative agreement, §2.2.6]({u['code']}#page=5), the contract governs graduation requirements. "
        "Check it separately before applying either Moreau rule.",
        f"- {link('gateway','Holy Cross Gateway')} appears in South. Its partner page still describes two "
        f"first-year Moreau terms. {link('history','Notre Dame describes a change in Fall 2025')} with the "
        "second course deferred. Confirm the relevant cohort and actual tag before any cross-institution "
        "registration. No spring obligation or transfer status is assigned here.",
        "",
        "一般攻读学位的转学生豁免一年级研讨课，仍须修读毕业阶段课程。"
        "依正式校际合作协议转入者的毕业要求按协议另核。"
        "Holy Cross Gateway 的合作方简介与 Notre Dame 改制后的表述不一致，不能据此推定第二学期安排。"
        "大学研讨课 USEM 可以同时满足写作和另一门核心要求，每次选班只占一个位置。",
        "",
        "### A different year, a different gate · 高年级试点另计",
        "",
        f"The [Spring 2027 pilot]({pilot['source']}) of MOR 40101 is voluntary. Its introduction "
        f"announces {spring['sections_announced']} sections. The [published list](pilot_rows.jsonl) contains "
        f"{spring['displayed']} rows with {spring['unique_sections']} distinct section labels and "
        f"{spring['unique_crns']} distinct course reference numbers (CRNs). Two rows use section 18 "
        "and another two share CRN 39489. None was relabeled or merged. "
        f"{spring['restricted']} rows have an explicit cohort condition. The two Engineering rows "
        "identify a preferred audience while remaining open. The pilot list supplies no meeting times.",
        "",
        f"The [planned rollout]({pilot['about']}) addresses graduating seniors in spring 2029. "
        f"The [Fall 2026 syllabus, p. 3]({u['syllabus']}#page=3) also refers to spring 2029, while "
        f"[the September event]({event(1)}) refers to a 2030 commencement. A student’s senior term "
        "depends on the actual cohort and graduation plan.",
        "",
        "2027 年春试点为自愿参加的高年级课程。简介称 20 班，逐行只见 17 条。"
        "18 班和编号 39489 分别重复，保留四行冲突。工程学院两个班面向全校，"
        "另有专业、学院、住宿年限和审批条件，详见[规则表](pilot.json)。"
        "2029 年计划推广不等于每名 2026 年秋季新生都在该年修读，两个学期的班次和规模分别核算。",
        "",
        "## Counts of people and work · 师资与授课任务",
        "",
        f"The {link('program','program introduction')} reports a cohort of {x['section_faculty_staff_stated']} "
        f"faculty and staff. The {link('staff_list','Fall 2026 directory')} shows "
        f"{staff['directory_cards']['faculty']} faculty cards and {staff['directory_cards']['peer_leaders']} "
        "peer leader cards. The roster categories differ from the section list. Neither difference "
        "identifies a reserve instructor or extra capacity.",
        "",
        f"Among faculty card titles, {staff['overlapping_terms']['professor']} contain the word professor. "
        f"Disjoint text groups include {limits['associate']} associate, {limits['assistant']} assistant, "
        f"{limits['emeritus_wording']} emeritus forms and {limits['other_professor_wording']} other professor "
        f"wordings. Another {limits['other_title']} lack that word. Formal rank, FTE and teaching "
        "hours cannot be recovered from title wording.",
        "",
        f"The {link('faculty','instructor')} and {link('leadership','peer leader')} role descriptions each "
        "mention one section. Peer leaders are also upper-class students with their own timetable, "
        "meetings and outside duties. If each class requires both roles, Monday’s peak needs at least "
        "14 simultaneous positions in each role. Neither the advising estimate of about 19 students "
        "per class nor the program’s approximate cap of 20 creates an exact capacity.",
        "",
        "项目简介写 129 名教师与职员，目录列有 127 个教师条目、123 个同伴助教条目。"
        "职称关键词只用于统计公开文本，不能推定正式职级或合同。助教本人也有课程，"
        "不能因两个数字相减就增加可替补人手。",
        "",
        "## A date can change which activities count · 截止时间与活动",
        "",
        f"The {link('events','program')} requires attendance and reflection covering three event units. "
        f"The [signature event]({event(1)}) "
        "on September 24 is expected unless an unavoidable conflict prevents attendance. It has its own "
        "no-registration exception. An extra event before September 30 is recommended. The "
        f"{link('labs','Beloved and Called Life Labs')} are due in sessions 5 and 10 respectively. "
        "The final letter falls one week after session 11. Its deadline does not automatically extend to other work.",
        "",
        f"The 28 topic pages list {e['listed_clocks']} time rows. {e['bounded_fixed']} have a dated, fixed "
        f"interval on the program’s own terms. Across {count('section_event_pairs')} section–event pairs, "
        f"{count('overlaps')} overlap. Each section encounters {t['ranges']['overlaps'][0]}–"
        f"{t['ranges']['overlaps'][1]} such clashes. One student would select only some activities. "
        "These are conflicts between options, with no implied count of people affected.",
        "",
        f"[Volunteering]({event(18)}) counts toward both an event and the Called lab. "
        "Its 53 time options have no fixed public capacity. The following is a timing sensitivity using "
        "the start of each section’s tenth session as the cutoff. The source describes the due class "
        "without specifying an exact submission minute.",
        "",
        "| Event 18 compared with each of 122 sections | Section–time pairs |",
        "| --- | ---: |",
        f"| All listed alternatives | {count('section_volunteer_pairs')} |",
        f"| Ends after session 10 starts | {count('end_after_class_starts')} |",
        f"| Ends in time but overlaps class | {count('predeadline_with_overlap')} |",
        f"| Ends in time with no overlap | {count('predeadline_no_overlap')} |",
        f"| Of those, ends on an earlier calendar day | {v['volunteer_earlier_day']:,} |",
        f"| Of those, ends on the same day | {v['volunteer_same_day']:,} |",
        f"| Fits with a 20-minute travel allowance on both sides | {count('predeadline_walk_sensitivity')} |",
        "",
        "The last row applies the approximate walk from Main Circle as a symmetric sensitivity. "
        "Actual origins, accessibility needs and time for writing are unknown. The last three rows "
        "are subsets of the no-overlap row.",
        "",
        f"课外活动须完成三项并反思。志愿服务还可计入 Called 作业。若按各班第 10 节开始前结束，"
        f"{count('predeadline_no_overlap')} 个班与服务时段组合符合且无撞课，其中 "
        f"{v['volunteer_same_day']} 个当天才结束。另按双向各留 20 分钟步行测试，剩 "
        f"{count('predeadline_walk_sensitivity')} 个。这只是时间筛选，未核实具体教室、交通、反思时间或可用名额。",
        "",
        "### Exceptions worth preserving · 保留例外",
        "",
        f"- The [signature event]({event(1)}) has a public calendar template showing "
        f"{v['signature_if_local'][0]}–{v['signature_if_local'][1]} without a timezone. "
        f"If interpreted locally, {v['signature_sameday']} sections meet that day. The shortest gap is "
        f"{v['signature_shortest_gap']} minutes. The required section meetup time is unknown.",
        f"- [Event 3]({event(3)}) lists {t['after_heading_slots']} starts in October after its September "
        "heading. We retain the times and also count pairs without them. "
        f"[Event 13]({event(13)}) offers a separate assignment option. Its stated 200-student limit "
        "does not specify whether it applies per date.",
        f"- [The retreat]({event(14)}) spans October 2–3 and counts as two events. "
        f"The {link('retreat_listing','campus listing')} gives a shorter, same-day display. "
        f"{v['retreat_sameday_sections']} sections meet on October 2. Any overlap or travel remains unknown.",
        f"- [Event 20]({event(20)}) lists 19:30 on October 29. The indexed "
        f"{link('theatre_listing','venue listing')} gives a 90-minute duration, yielding "
        f"{v['theatre_venue_finish']} as a conditional finish. Direct venue retrieval failed. The "
        f"{link('theatre_follow_up','sold-out report')} does not identify Moreau attendance.",
        f"- [Event 21]({event(21)}) gives general hours. [Event 25]({event(25)}) allows three "
        "20-minute rotations. Assuming consecutive rotations, sections 5, 44 and 100 can fit three "
        "of the four start options. The earliest retained start for those sections touches the "
        "end of class. Travel remains unknown. Four start options do not multiply one registration cap.",
        "",
        "重点活动的公开日历链接没有时区。退修活动一次计两项，实际出发和返回时间未核实。"
        "校方不同页面的日期或时长不一致时分别保留，未把一次报名上限按可选开始时间重复放大。",
        "",
        "## Reproduce · 复算",
        "",
        "~~~sh",
        "python -m university.provenance.notre_dame_moreau",
        "python -m university.provenance.notre_dame_moreau --out output/moreau-review",
        "python -m pytest -q university/provenance/notre_dame_moreau",
        "~~~",
        "",
        "The first command independently rebuilds occupied minutes, examines the event pairs and "
        "compares each published table. See [METHOD.md](METHOD.md) for source dates, units, material "
        "limitations and the optional online replay. 中文数据说明和复算方法见同一文件。",
    ])
    return "\n".join(output)+"\n"


def publication():
    result=assemble()
    out=tabs(result)
    out["README.md"]=compose(result,json.loads(out["checks.json"]))
    return out


def compare(out, directory=HERE):
    for label,content in out.items():
        target = Path(directory)/label
        require(target.read_text("utf8")==content,f"Reviewed file changed: {label}")


def write(out, directory):
    path=Path(directory)
    path.mkdir(parents=True,exist_ok=False)
    for label,content in out.items():
        with (path/label).open("x",encoding="utf8",newline="\n") as stream:
            stream.write(content)
    compare(out,path)
