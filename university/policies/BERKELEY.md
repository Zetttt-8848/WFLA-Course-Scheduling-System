# Berkeley 秋季 EECS 院系课表与注册核查

版本 2026-12-20。院系课表来自 [COMPSCI](https://www2.eecs.berkeley.edu/Scheduling/CS/schedule-f.html) 和 [EECS、ELENG](https://www2.eecs.berkeley.edu/Scheduling/EE/schedule-f.html) 两张 Fall 2026 公开表。分别读取 523 和 252 行，共 96 个课程代码、775 个不同的班号 CCN。每个讨论课或实验课也可能有独立 CCN。未包含其他院系的交叉列课总表，不能据此声称覆盖 Berkeley 全校。抽取文件保留来源网址、原响应摘要和采集时间，只提取上课事实，排除教师、课程说明、个人资料和逐班在读人数。

## 先识别占位，再看实际时段

724 个 CCN 含可用时刻，共 732 段。另有 5 个普通条目缺时刻，46 个 999 系列需确认。其中 29604、29605、29606 列周日凌晨各一分钟，教室缺失。这里将 999 系列全部隔离为 `review_999`，`meetings()` 保留 `reported` 原值并清空可用时刻。只有查到明文时才称为确认占位。例如 [ELENG 66](https://classes.berkeley.edu/node/518839) 要求先选讲课、999 讨论和 999L 实验，再由教学团队分配到实际班次。[EECS 183](https://classes.berkeley.edu/content/2026-fall-eecs-183-001-lec-001) 对 999 讨论课有相同程序。两者都不能仅凭占位通过时间检查。

一行可列多个时段。COMPSCI 198 的 30272 首段教室缺失，第二段才是 Physics Building 3。抽取按页面中的换行配对，不将第二段地点向前填充。保留原始 :29 和 :59 结束时刻。依[注册处规定](https://www.registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/)，教室分配按标示开始时刻，教学通常晚十分钟开始。前十分钟供转场和布置，上一班不能据此延长用房。

## 班级容量、教室与日期分别核对

九个讲课 CCN 有第二来源。公开检索引擎在本次查询时标明约五个月前索引的 Class Search 页面，可以核对班号、课程、节号、类型、上课时间和地点。它们是早期信息，未验证当前版本。`berkeley-fall/cases.json` 保存历史班级上限、可见的候补上限和注册说明。预留类别只列部分示例。细分人数、当前剩余席位和候补人数均未保存。各班给出的 8 月 26 日至 12 月 11 日区间包含[12 月 7 至 11 日阅读复习周](https://evcp.berkeley.edu/news/academic-accommodations-and-resources-fall-2026-semester)。`regular_dates` 只将九班的区间与常规授课日历求交，剔除教学休假后得到 258 个候选课次。其他班的起止日期和候选日期一律留空。

[校园楼宇目录](https://odac.berkeley.edu/wayfinding/campus-buildings)按院系课表中的楼名选取。楼名对照在 `berkeley_rooms.py` 中，数字房号去除前导零，仅按同楼同号提供参考。本次核对 27 栋楼的目录，提取到 176 间的最大容量。732 段可用时刻中，721 段有具体教室名，416 段可匹配 ODAC 上限。 另据 [Cory 521 的 bCal 场地记录](https://esg.eecs.berkeley.edu/av-facilities-and-services-by-room/cory521/)标注上限 52，单独保留来源类型。官网未给出当季开放状态。设备标签只有正向证据，缺标记不能判定不可用。不能与其他版本的同室容量累加。

* [COMPSCI 61A 讲课](https://classes.berkeley.edu/content/2026-fall-compsci-61a-001-lec-001)早期索引上限 1400，而 [Wheeler 150](https://odac.berkeley.edu/navigating-berkeley/classrooms/wheeler-150-auditorium) 的最大值 744、标准值 741。该课另列录像、冲突许可和备用期末考试。无法据此推算实际到场人数或判定超员。
* [COMPSCI 189](https://classes.berkeley.edu/node/517557) 与 [289A](https://classes.berkeley.edu/content/2026-fall-compsci-289a-001-lec-001) 同时占用 [Dwinelle 155](https://odac.berkeley.edu/navigating-berkeley/classrooms/155-dwinelle)，早期上限分别为 481 和 0，教室最大 481。两个版本均说明禁止时间冲突。院系确认这是一组本研对应课程。没有将同址班次一律合并，也没有抹去明确的零值。
* `review_spaces()` 按相同教室、周内日型及起止时间列出 135 组待查记录。该检查无法发现全部部分交叠，也不能证明合班。同一官方楼宇目录内 3 条标准容量高于最大容量，矛盾值均原样返回。

## 按专业与学期核查

[CS 院系指南](https://eecs.berkeley.edu/resources/undergrads/cs/enrollment-policy/) 和 [EE 院系指南](https://eecs.berkeley.edu/resources/undergrads/faqs/getting-into-ee-classes/) 未标适用学期，逐课核查时应与当季说明并读。[官方课程编号表](https://graduate.catalog.berkeley.edu/policies/units-courses)只用于标注目录编号区间，不能由此直接确定学生的学年或其选课资格。`review` 仅辅助审查本科假设情景，院系规则可能有例外。

```python
from university.policies.berkeley import review, review_spaces
for term in (2, 3, 4, 5):
    print(term, review("29086", program="lns_undeclared",
                       phase="phase1", terms=term)["checks"])
print(review("30616", program="CS", phase="phase2",
             completed=["COMPSCI 188"], grades={"COMPSCI 188": "B+"})["checks"])
print(review_spaces()["indexed_limit_above_maximum"])
```

CS 70 在早期阶段区分文理学院未定专业学生的在校学期。第 3、4 学期归入可申请直接选课的组，其余学期通常只能候补。`terms` 按校方 terms in attendance 指标提供，不可用自然年替代。第二例中 EECS 183 的先修要求包括指定课至少一门达 A−。不做课程等价、转学分和成绩特批推断。

完整输入代码见 `PROGRAMS`、`PHASES`。一次只评估一种身份。双专业或交叉身份需分别查阅学校规定。仅当证据明确时才核查先修、学分排斥、课程版本、教师分班或特定阶段的专业限制。课程注明允许时间冲突，也不自动消除到课或考试冲突。返回的可用席位和正式资格均为未知。

```bash
python -m university.policies.berkeley
python -m pytest university/policies/test_berkeley.py -q
# 可选重采两张滚动课表和楼宇卡，需 beautifulsoup4
python -m university.policies.berkeley_extract --dest tmp/berkeley-new
python -m university.policies.berkeley_rooms --dest tmp/berkeley-rooms
python -m university.policies.berkeley_rooms --dest tmp/berkeley-rooms --pack tmp/berkeley-new/odac.json
```

滚动课表脚本会拒绝非 2026 秋季页面。楼宇抓取间隔超过十秒，获取失败的楼宇在打包时单列。九条 Class Search 与院系条款应手工复核，不由脚本重采。不同来源的班号、时段或教室有冲突时，当前版本停止联结并要求核查。
