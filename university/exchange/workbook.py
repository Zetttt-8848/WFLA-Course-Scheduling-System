"""Portable anonymous intake. Never upload raw administrative exports to a hosted service."""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime, date, time
from io import BytesIO
from pathlib import Path
import json
import re
import zipfile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, PatternFill, Font
from openpyxl.utils import get_column_letter
from openpyxl.comments import Comment

from ..campus.protocol import freeze, digest
from ..campus.schema import Invalid, validate

VERSION="exchange-1"
MAX_BYTES=48*1024**2
MAX_EXPANDED=192*1024**2
MAX_CELLS=4500000
MAX_ROWS=350000
ANON=re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.:/-]{0,90}$")
PII_KEYS={"email","e-mail","name","fullname","full_name","first_name","last_name","real_name",
          "student_number","student_name","teacher_name","netid","mobile","phone","ssn",
          "date_of_birth","birthday","address","dob","姓名","证件号","学号","邮箱","手机号","电话","住址"}
PRIVATE=re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|^\d{3}-\d\d-\d{4}$|^\+?[0-9 ]{10,15}$")
FORBIDDEN={"history","history_finished","continued_sections","incident","prior_plan","event_hash"}
TITLES={
    "setup":"01 学校与学期", "patterns":"02 教学时段", "travel":"03 通勤",
    "courses":"04 课程", "teachers":"05 教师", "rooms":"06 教室",
    "sections":"07 班次", "options":"08 许可组合", "seat_pools":"09 共享容量",
    "students":"10 学生", "requests":"11 选课请求", "published":"12 已有安排",
    "metadata":"13 来源附录"
}
# A suffix declares the storage type. JSON is for genuinely structured fields.
FIELDS={
"setup":"version school_id term scenario_id evidence_type enrolled_count:i first last breaks:j overrides:j windows:j",
"patterns":"pattern days start end date first last omit:j",
"travel":"from_building to_building minutes:i",
"courses":"id credits:i components:j aliases:j prerequisites:j prerequisite_groups:j corequisites:j corequisite_groups:j excludes:j requires_tags:j contact_minutes:j min_sections:i max_sections:i extra:j",
"teachers":"id qualified:j max_minutes:i max_daily:i max_weekly:i min_minutes:i max_sections:i min_sections:i available:j unavailable:j preferences:j extra:j",
"rooms":"id building campus capacity:i features:j available:j unavailable:j extra:j",
"sections":"id course component intensity:i intensity_source status link required:b locked occupied:i reserves:j features:j requires_tags:j excludes_tags:j allowed_courses:j min_size:i prep_minutes:i grading_minutes:i homework_minutes:i workload_source dated_work:j extra:j",
"options":"section_id id pattern room teachers:j capacity:i extra:j",
"seat_pools":"id sections:j capacity:i outside:i source extra:j",
"students":"row_key id campus year:j majors:j disciplines:j min_credits:i max_credits:i completed:j tags:j features:j unavailable:j available:j preferences:j graduating:b protected:b incomplete:b locked_sections:j no_demand_reason extra:j",
"requests":"row_key student_id id courses:j count:i primary:j mandatory:b",
"published":"section_id option_id",
"metadata":"part:i json_chunk"
}
HEADERS={k:[x.split(":")[0] for x in cols.split()] for k,cols in FIELDS.items()}
TYPES={k:[(x.split(":")+["s"])[1] for x in cols.split()] for k,cols in FIELDS.items()}
TOP={"schema","school_id","term","scenario_id","evidence_type","population","calendar","patterns",
     "travel","courses","teachers","rooms","sections","seat_pools","students","published"}
GUIDE=[
    ("WFLA  ·  本科排课数据交换", "初始数据模板   /   exchange-1"),
    ("填写范围","仅在授权的本机环境使用。先用随机稳定代号替换学生与教师标识，删除姓名、学号、邮箱、证件号和联络方式。"),
    ("01  学期","一行代表一所学校、一个学期和一个场景。填本地日期和教学边界。无资料的 enrolled_count 留空。"),
    ("02  授课","同一 pattern 可跨多行。星期按 MTWRFSU，R 为周四。时间使用 24 小时制 HH:MM，日期使用 YYYY-MM-DD。"),
    ("03  通勤","每行是一个有向楼间下界，单位分钟。两个方向都要记录。跨校区使用不同的楼宇 ID。"),
    ("04  课程","每门课的 components 是必选组件集合。学分用同一整数单位。允许半学分时请将所有学分量统一乘 2。"),
    ("整组许可","04 表 extra 支持 registration_sets 和 additional_components。10 表 extra 的 atomic_requests 表示同一学生必须一起登记的请求组。"),
    ("总班额","09 表 extra 可给出 max_offered，约束实际开班名额总和及池外占用。与已分配席位和开班数量上限分别检查。"),
    ("05 / 06  资源","教师的 max_minutes 是整学期授课分钟上限。教室容量是物理上限。只填获准可用资源，外部占用另记。"),
    ("07 / 08  班次","同班的不同许可组合逐行列出。课程、组件、教师、地点和时段 ID 需可追踪。未给定许可的组合不会被自动补全。"),
    ("09  合班","同一个物理班可用 aliases 跨列。跨不同班另设共享上限，outside 为各班 occupied 之外的其他占用。"),
    ("10  学生","保留未获配或资料不全的每一位学生。row_key 是表内唯一行号，id 是匿名个人代码。年级可填 1、5 或 JSON 字符串。"),
    ("11  请求","以 row_key 和 student_id 双重关联。courses 只含事先认可的选项，primary 为原首选，count 是须完成数量。"),
    ("12  对照","可选的原班安排，用于固定教学安排再分配。硬性锁班应在 sections 的 locked 列填写许可组合 ID。"),
    ("13  来源","机器生成的可选来源、原始口径和空值记录。新建输入可使用空白模板。未核实的证据不得填入正式验收栏。"),
    ("列表与对象",'绿色标题列填写 JSON，例如 ["BIO","CHEM"] 或 {"Honors":5}。空单元格为未提供，[] 才是已知空列表。'),
    ("数字与标志","浅蓝色标题列要求整数。橙色列填 TRUE 或 FALSE。拒绝公式、外部链接、宏和隐含重复表头。"),
    ("证据类别","synthetic 为合成。public_simulation 为公开数据结合推算。real_partial 为真实局部。自报 real_full 仍须独立核准。"),
    ("导入核查","执行 python -m university.exchange check 文件名.xlsx，核对 N、在册差额、零需求理由、重复项和证据缺口。")
]


def need(condition,msg):
    if not condition:
        raise Invalid(msg)


def canon(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(",",":"),allow_nan=False)


def read_json(data):
    def unique(items):
        obj=dict(items)
        need(len(obj)==len(items),"JSON 中出现重复字段")
        return obj
    def bad(_):
        raise Invalid("需要有限数值")
    try:
        s=data.decode("utf-8-sig") if isinstance(data,bytes) else data
        need(isinstance(s,str) and len(s)<=MAX_BYTES,"文件过大或编码不支持")
        obj=json.loads(s,object_pairs_hook=unique,parse_constant=bad)
        canon(obj).encode("utf-8")
        return obj
    except (UnicodeError,ValueError,TypeError,OverflowError,RecursionError) as exc:
        if isinstance(exc,Invalid):
            raise
        raise Invalid("请输入有效的 UTF-8 JSON") from exc


def inspect_person(p,role):
    need(isinstance(p,dict) and ANON.fullmatch(str(p.get("id",""))),"学生或教师请用匿名 ASCII 代号")
    def visit(value,level):
        need(level<24,"记录嵌套层级过多")
        if isinstance(value,dict):
            for k,v in value.items():
                need(k.strip().lower() not in PII_KEYS,"个人字段须在本地删除")
                visit(v,level+1)
        elif isinstance(value,list):
            for v in value:
                visit(v,level+1)
        elif isinstance(value,str):
            need(not PRIVATE.search(value),"请删除疑似联系方式或敏感标识")
    visit(p,0)
    allowed=set(HEADERS[role])-{"extra","row_key"}
    if role=="students":
        allowed.update(("requests","atomic_requests"))
    if role=="teachers" and p.get("basis")=="assumed_single_section_post":
        allowed.add("basis")
    need(set(p)<=allowed,"人员表存在未支持字段，请按模板核对")


def admission(doc):
    need(isinstance(doc,dict),"输入必须为 campus-1 对象")
    need(not FORBIDDEN.intersection(doc),"初次导入不得自报事件或授课历史")
    need(not (set(doc)-TOP-{"provenance","evidence","assumptions","counterfactual","seat_expansion","fig","scope_notes"}),
         "学校配置存在不支持的字段")
    if "scope_notes" in doc:
        # Keep the public simulation caveats through both JSON and workbook round trips.
        # Never accept a free-form appendix claiming different eligibility or permissions.
        from ..viterbi.grid import DESIGN as ise,cases as originals
        from ..viterbi.data import build as original
        from ..viterbi.room_grid import panels
        from ..viterbi.room_run import build as reassigned
        scenario=doc.get("scenario_id")
        source=next((x for x in originals() if x["scenario_id"]==scenario),None)
        panel=next((x for x in panels() if x["scenario_id"]==scenario),None)
        need(doc.get("school_id")==ise["school_id"] and doc.get("term")==ise["term"]
             and doc.get("evidence_type")==ise["evidence_type"] and (source or panel),
             "USC 附录不适用于这个情景")
        reference=original(source) if source else reassigned(panel)
        need(digest(doc["scope_notes"])==digest(reference["scope_notes"]),"USC 仿真假设与登记附录不符")
    if "fig" in doc:
        from ..madison.registration import SCHOOL,cases,DESIGN
        from ..madison.instance import build
        facts=doc["fig"]
        need(isinstance(facts,dict) and facts.get("case") in cases() and doc.get("school_id")==SCHOOL
             and doc.get("evidence_type")=="public_simulation" and doc.get("term")==DESIGN["term"]
             and facts==build(facts["case"])["fig"],"FIG 附录只接受可复核的原始公开样例")
    need(isinstance(doc.get("population"),dict) and
         set(doc["population"])<={"enrolled_count","confirmed","synthetic_count"},
         "请提供 population 和在册口径")
    for key in ("students","teachers","sections","rooms","courses"):
        entries=doc.get(key)
        need(isinstance(entries,list) and len(entries)<=MAX_ROWS,"请提供有界的资源与名册行")
        for p in entries:
            need(isinstance(p,dict) and not FORBIDDEN.intersection(p),"禁止导入自报授课历史")
            if key in ("students","teachers"):
                inspect_person(p,key)
    validate(doc)
    return doc


def summary(doc):
    admission(doc)
    m=freeze(doc,variant="interactive")
    census=m["enrolled_count"]
    unknown=census-m["covered_records"] if census is not None else None
    unready=sum(bool(p.get("incomplete") or not p.get("requests")) and not p.get("no_demand_reason")
                for p in {x["id"]:x for x in doc["students"]}.values())
    buildings={r["building"] for r in doc["rooms"]}
    gaps=sum(y not in doc["travel"].get(x,{}) for x in buildings for y in buildings if x!=y)
    return dict(version=VERSION,school_id=m["school_id"],term=m["term"],scenario_id=m["scenario_id"],
                evidence_type=m["evidence_type"],input_hash=m["input_hash"],demand_hash=m["demand_hash"],
                enrolled_count=census,covered_records=m["covered_records"],unaccounted=unknown,
                duplicates=len(m["duplicates"]),zero_demand=len(m["zero_demand"]),incomplete=unready,N=m["N"],
                teachers=len(doc["teachers"]),courses=len(doc["courses"]),rooms=len(doc["rooms"]),
                candidate_sections=len(doc["sections"]),missing_travel_pairs=gaps,
                pass_95=None,formal_status="unverified")


def record(table,data,**labels):
    fields=HEADERS[table]
    rest={k:v for k,v in data.items() if k not in fields or k=="extra"}
    need(not rest or "extra" in fields,"该工作表无法无损表示输入字段 "+table)
    values={**data,**labels}
    if rest:
        values["extra"]=rest
    row=[]
    for k,kind in zip(fields,TYPES[table]):
        if k not in values:
            row.append(None)
        else:
            v=values[k]
            if kind=="j":
                v=canon(v)
            elif v is None:
                v=None
            elif isinstance(v,(list,dict)):
                raise Invalid("应在 JSON 列填写集合")
            need(not isinstance(v,str) or len(v.encode("utf-16-le"))//2<=32500,"单元格过长，请使用 JSON 入口")
            row.append(v)
    return row


def decompose(doc):
    admission(doc)
    tables={k:[] for k in FIELDS}
    cal=doc["calendar"]
    common={k:doc[k] for k in ("school_id","term","scenario_id","evidence_type")}
    if doc["population"].get("enrolled_count") is not None:
        common["enrolled_count"]=doc["population"]["enrolled_count"]
    common.update({k:cal[k] for k in ("first","last","breaks","overrides","windows") if k in cal})
    tables["setup"].append(record("setup",common,version=VERSION))
    aux={"extra":{k:v for k,v in doc.items() if k not in TOP},
         "calendar":{k:v for k,v in cal.items() if k not in common},
         "population":{k:v for k,v in doc["population"].items() if k!="enrolled_count"},
         "empty_routes":[k for k,v in doc["travel"].items() if not v],
         "optional":[k for k in ("seat_pools","published") if k in doc],
         "unknown_enrollment":"enrolled_count" in doc["population"] and doc["population"]["enrolled_count"] is None,
         "no_request_key":[]}
    for name,slots in doc["patterns"].items():
        for slot in slots:
            tables["patterns"].append(record("patterns",slot,pattern=name))
    for origin,ends in doc["travel"].items():
        for target,n in ends.items():
            tables["travel"].append(record("travel",{},from_building=origin,to_building=target,minutes=n))
    for k in ("courses","teachers","rooms","seat_pools"):
        for r in doc.get(k,[]):
            tables[k].append(record(k,r))
    for r in doc["sections"]:
        tables["sections"].append(record("sections",{k:v for k,v in r.items() if k!="options"}))
        for v in r["options"]:
            tables["options"].append(record("options",v,section_id=r["id"]))
    for i,r in enumerate(doc["students"],1):
        key="row-"+str(i)
        tables["students"].append(record("students",{k:v for k,v in r.items() if k!="requests"},row_key=key))
        if "requests" not in r:
            aux["no_request_key"].append(key)
        for v in r.get("requests",[]):
            tables["requests"].append(record("requests",v,row_key=key,student_id=r["id"]))
    for name,o in doc.get("published",{}).items():
        tables["published"].append(record("published",{},section_id=name,option_id=o))
    meta=canon(aux)
    tables["metadata"]=[record("metadata",{},part=j+1,json_chunk="J"+meta[i:i+12000])
                        for j,i in enumerate(range(0,len(meta),12000))]
    return tables


def export_xlsx(doc=None):
    tables=decompose(doc) if doc is not None else {k:[] for k in FIELDS}
    if doc is None:
        tables["setup"].append(record("setup",{},version=VERSION))
    wb=Workbook()
    ws=wb.active
    ws.title="填写说明"
    ws.sheet_view.showGridLines=False
    ws.column_dimensions["A"].width=34
    ws.column_dimensions["B"].width=100
    for i,pair in enumerate(GUIDE,1):
        ws.append(pair)
        ws.row_dimensions[i].height=48 if i>1 else 55
        for c in ws[i]:
            c.fill=PatternFill("solid",fgColor="123747" if i==1 else "E8F6F2" if i%2==0 else "F4F8FB")
            c.font=Font(name="Microsoft YaHei",size=14 if i==1 else 11,
                        bold=i==1 or c.column==1,color="FFFFFF" if i==1 else "123747")
            c.alignment=Alignment(horizontal="left",wrap_text=True,vertical="center",indent=1)
    ws.freeze_panes="B2"
    colors={"j":"15765E","i":"366898","s":"143B50","b":"995027"}
    helptext={"j":"JSON 数组、对象或值","i":"整数","s":"文本，ID 保留前导零","b":"TRUE 或 FALSE"}
    for table,header in HEADERS.items():
        ws=wb.create_sheet(TITLES[table])
        ws.sheet_view.showGridLines=True
        ws.sheet_properties.pageSetUpPr.fitToPage=True
        ws.sheet_properties.tabColor="167462" if table in ("students","requests") else "245972"
        ws.append(header)
        ws.freeze_panes="B2"
        ws.row_dimensions[1].height=33
        for c,kind in zip(ws[1],TYPES[table]):
            c.font=Font(name="Aptos",bold=True,color="FFFFFF")
            c.fill=PatternFill("solid",fgColor=colors[kind])
            c.alignment=Alignment(horizontal="center",vertical="center")
            c.comment=Comment(helptext[kind],"WFLA")
            dim=ws.column_dimensions[c.column_letter]
            dim.width=max(len(c.value)*1.3+5,30 if kind=="j" else 20 if kind=="s" else 15)
            if kind=="s":
                dim.number_format="@"
        for i,row in enumerate(tables[table],2):
            ws.append(row)
            for j,(kind,v) in enumerate(zip(TYPES[table],row),1):
                if v is None:
                    continue
                c=ws.cell(i,j)
                if isinstance(v,str):
                    c.data_type="s"
                    c.number_format="@"
                if i%2==0:
                    c.fill=PatternFill("solid",fgColor="ECF5F7")
        ws.auto_filter.ref=f"A1:{get_column_letter(len(header))}{ws.max_row}"
    f=BytesIO()
    wb.save(f)
    return f.getvalue()


def _convert(cell,kind,key):
    v=cell.value
    need(cell.data_type not in ("f","e"),"禁止公式或 Excel 错误值")
    if v is None:
        return None
    if isinstance(v,(date,datetime)) and key in ("date","first","last"):
        need(not isinstance(v,datetime) or v.time()==time(),"必须按整日填写日期")
        return v.isoformat()[:10]
    if isinstance(v,time) and key in ("start","end"):
        need(not v.second and not v.microsecond,"请按整分钟填写时间")
        return v.isoformat(timespec="minutes")
    if kind=="s":
        need(isinstance(v,str) and v.strip()==v and v,"文本列请使用纯文本，ID 保留前导零")
        return v
    if kind=="i":
        need(type(v) is int,"本列只允许整数")
        return v
    if kind=="b":
        if type(v) is bool:
            return v
        need(isinstance(v,str) and v.upper() in ("TRUE","FALSE"),"必须填 TRUE 或 FALSE")
        return v.upper()=="TRUE"
    if type(v) is int and key=="year":
        return v
    need(isinstance(v,str),"本列需要 JSON")
    return read_json(v)


def _read_tables(data):
    need(isinstance(data,bytes) and len(data)<=MAX_BYTES,"工作簿过大")
    with zipfile.ZipFile(BytesIO(data)) as z:
        info=z.infolist()
        need(len(info)<=450 and len(info)==len(set(z.namelist())) and
             sum(p.file_size for p in info)<=MAX_EXPANDED,"不支持的压缩规模或重复文件")
        for f in info:
            name=f.filename.lower()
            need(".." not in name and not name.startswith("/") and not f.flag_bits&1 and
                 not name.endswith((".bin",".exe",".js",".vba")) and
                 not any(x in name for x in ("/externallinks/","/embeddings/","/activex/","/macrosheets/")),
                 "工作簿包含不支持的链接或嵌入内容")
            if name.endswith((".xml",".rels")):
                raw=z.read(f)
                need(b"<!doctype" not in raw.lower() and b"<!entity" not in raw.lower()
                     and b"\x00" not in raw,"不支持自定义 XML 声明或编码")
                if name.endswith(".rels"):
                    need(not re.search(br"""targetmode\s*=\s*['"]external""",raw,re.I),"禁止外部链接")
    wb=load_workbook(BytesIO(data),read_only=True,data_only=False,keep_links=False)
    try:
        need(set(wb.sheetnames)==set(TITLES.values())|{"填写说明"},"请保留原模板工作表，勿加入其他表")
        seen=0
        result={}
        for key,title in TITLES.items():
            ws=wb[title]
            need(ws.sheet_state=="visible","请勿隐藏数据表")
            cols=HEADERS[key]
            need((ws.max_row or 0)<=MAX_ROWS+1 and (ws.max_column or 0)<=len(cols),
                 title+" 超过表格范围")
            ws.reset_dimensions()
            rows=ws.iter_rows()
            head=next(rows,None)
            need(head and [c.value for c in head]==cols,title+" 列名或列顺序发生变化")
            result[key]=[]
            for i,row in enumerate(rows,2):
                seen+=len(row)
                need(i<=MAX_ROWS+1 and seen<=MAX_CELLS and len(row)<=len(cols),"工作簿超出范围")
                if not any(c.value is not None for c in row):
                    continue
                entry={}
                for col,typ,cell in zip(cols,TYPES[key],row):
                    if cell.value is None:
                        continue
                    try:
                        entry[col]=_convert(cell,typ,col)
                    except Invalid as exc:
                        raise Invalid(f"{title} 第 {i} 行 {col} · {exc}") from exc
                extra=entry.pop("extra",{})
                need(isinstance(extra,dict) and not extra.keys()&set(cols),
                     title+" 额外字段不应覆盖原字段")
                result[key].append({**entry,**extra})
        return result
    finally:
        wb.close()


def compose(tables):
    need(len(tables["setup"])==1,"01 表应有且仅有一项学校配置")
    st=tables["setup"][0]
    need(st["version"]==VERSION,"模板版本不匹配")
    chunks=tables["metadata"]
    need([x["part"] for x in chunks]==list(range(1,len(chunks)+1)) and
         all(x["json_chunk"].startswith("J") for x in chunks),"来源附录缺失或损坏")
    aux=read_json("".join(x["json_chunk"][1:] for x in chunks)) if chunks else {}
    need(isinstance(aux,dict) and set(aux)<={"extra","calendar","population","empty_routes",
         "optional","unknown_enrollment","no_request_key"},"无法识别附录")
    extra=aux.get("extra",{})
    need(isinstance(extra,dict) and not set(extra)&TOP,"禁止通过附录覆盖主表")
    doc=dict(extra,schema="campus-1",**{k:st[k] for k in ("school_id","term","scenario_id","evidence_type")})
    cal=aux.get("calendar",{})
    pop=aux.get("population",{})
    need(not set(cal)&{"first","last","breaks","overrides","windows"} and
         "enrolled_count" not in pop,"禁止覆盖日历或在册数")
    doc["population"]=pop
    if "enrolled_count" in st or aux.get("unknown_enrollment"):
        pop["enrolled_count"]=st.get("enrolled_count")
    doc["calendar"]={**cal,**{k:st[k] for k in ("first","last","breaks","overrides","windows") if k in st}}
    pat={}
    for r in tables["patterns"]:
        pat.setdefault(r["pattern"],[]).append({k:v for k,v in r.items() if k!="pattern"})
    doc["patterns"]=pat
    travel={k:{} for k in aux.get("empty_routes",[])}
    for r in tables["travel"]:
        edge=travel.setdefault(r["from_building"],{})
        need(r["to_building"] not in edge,"03 表有重复的定向通勤记录")
        edge[r["to_building"]]=r["minutes"]
    doc["travel"]=travel
    for k in ("courses","teachers","rooms","seat_pools"):
        if k!="seat_pools" or tables[k] or k in aux.get("optional",[]):
            doc[k]=tables[k]
    opts=defaultdict(list)
    for r in tables["options"]:
        opts[r["section_id"]].append({k:v for k,v in r.items() if k!="section_id"})
    doc["sections"]=[dict(p,options=opts.pop(p["id"],[])) for p in tables["sections"]]
    need(not opts,"08 表包含未定义班次")
    links=defaultdict(list)
    for r in tables["requests"]:
        links[(r["row_key"],r["student_id"])].append({k:v for k,v in r.items() if k not in ("row_key","student_id")})
    users=[]
    seen=set()
    absent=set(aux.get("no_request_key",[]))
    for r in tables["students"]:
        key=r["row_key"]
        need(key not in seen,"10 表中 row_key 重复")
        seen.add(key)
        req=links.pop((key,r["id"]),[])
        rec={k:v for k,v in r.items() if k!="row_key"}
        if req or key not in absent:
            rec["requests"]=req
        users.append(rec)
    need(not links,"11 表的 row_key 和 student_id 必须同时匹配 10 表")
    doc["students"]=users
    if tables["published"] or "published" in aux.get("optional",[]):
        recorded={r["section_id"]:r["option_id"] for r in tables["published"]}
        need(len(recorded)==len(tables["published"]),"12 表有重复的班次记录")
        doc["published"]=recorded
    return admission(doc)


def import_xlsx(data):
    try:
        return compose(_read_tables(data))
    except Invalid:
        raise
    except KeyError as exc:
        raise Invalid("模板缺少必填字段 "+str(exc)) from exc
    except Exception as exc:
        raise Invalid("无法读取填写内容，请使用未加密的原版 XLSX 模板") from exc


def load_input(data):
    if isinstance(data,(str,Path)):
        p=Path(data)
        need(p.stat().st_size<=MAX_BYTES,"文件过大")
        data=p.read_bytes()
    need(len(data)<=MAX_BYTES,"文件过大")
    return import_xlsx(data) if data.startswith(b"PK") else admission(read_json(data))
