# Northwestern 秋季分院课表与实验联选

本版采集日为 2026-12-20。学校[Class Descriptions 学期索引](https://class-descriptions.northwestern.edu/)将 5040 标为 2026 Fall。采集[该学期](https://class-descriptions.northwestern.edu/5040)中 WCAS、MEAS、JOUR、SESP、SPCH 和 MUSIC 六个学院目录，共 134 个院内学科页面。未包含法律、卡塔尔、继续教育、研究生院及新生研讨专题分类。一个学院可有本科和研究生班次，学院代码也不足以证明具体上课地点或校区。

## 班次分母

133 个页面列出班号，WCAS 的 AFST 索引未列班号。总计 1,809 个不同的学科与课号组合、3,808 个不同的班号。2,258 个班号可读出时刻，合计 2,543 段。1,504 个班号末尾标为 TBA，另 46 项未读出有效时刻。144 个班号列多段，69 个有重复的周内时间。部分重复实际对应不同日期的考试，不能直接当作周课表或重复数据删除。

另查阅 [2026–27 本科课程 A–Z](https://catalogs.northwestern.edu/undergraduate/courses-az/) 117 个页面，仅按完整学科和课程码精确关联。2,346 个班号能匹配本科目录，其中 1,378 个有时刻、1,267 个仅列一段。此处的“仅列一段”不能证明不存在未列明的讨论或实验。各班首次、末次上课日期、实时余位和逐人授权均未核实。

## 两边都查的联选关系

选择 [CHEM](https://class-descriptions.northwestern.edu/5040/WCAS/CHEM)、[ECON](https://class-descriptions.northwestern.edu/5040/WCAS/ECON)、[BUS_INST](https://class-descriptions.northwestern.edu/5040/WCAS/BUS_INST) 共 26 个班号，逐一复核 Meeting Info、Registration Requirements、Class Notes、Enrollment Requirements。结构化事实与原响应摘要保存在 `details.json`。19 条可关联[校方教室目录](https://www.registrar.northwestern.edu/room-request/classroom-directory.html)的名义座位数。Lecture Room 编号对照[学院房间说明](https://www.graduate.mccormick.northwestern.edu/contact/tech-room-finder.html)。未强行匹配 AUD 或 Lutkin Hall 简称。

八组讲课与实验课由双方注册说明及[化学系秋季表](https://chemistry.northwestern.edu/courses/2026-2027/class-schedules/fall-2026-class-schedule/)共同支持。其中 151-0 与 161-0 有三个配对，215-1 与 235-1 有三个配对，171-0 与 181-0、215-2 与 235-2 各一个。院系还列出需另行分配的下午实验、讨论时段等。因此每组均标注 `complete_clock=False`。使用这些课程做情景演算时，须补齐所有实际组件或明确登记假设。

| 核对案例 | 观察 | 处理 |
|---|---|---|
| [13060](https://class-descriptions.northwestern.edu/5040/WCAS/CHEM/13060) 和 [13093](https://class-descriptions.northwestern.edu/5040/WCAS/CHEM/13093) | 双方同时指定 9 点班。讲课表列周一、二、三，系表还含周五 | 保留时间差异，不能默认周五无课 |
| [13103](https://class-descriptions.northwestern.edu/5040/WCAS/CHEM/13103) | 10 月 8 日、10 月 27 日、11 月 23 日各有晚间期中考试 | 只在对应日期保留占用。7 个讲课班共核对 18 条考试记录，未获地点 |
| [12912](https://class-descriptions.northwestern.edu/5040/WCAS/CHEM/12912) | 班级页将 217-1 指向 235-1-01。院系表和 [237-1](https://class-descriptions.northwestern.edu/5040/WCAS/CHEM/18636) 则指向另一种组合 | 两条单向关系都标记为矛盾待核，不加入已交叉确认的八组 |
| [12885](https://class-descriptions.northwestern.edu/5040/WCAS/BUS_INST/12885) | 先修分别检查宏观和微观两组认可学分，还需讨论课及首次出席 | 保留缺失学分组，讨论时段不明。不能仅凭先修满足判定正式入选 |

## 复核

```python
from university.policies.northwestern import sections, meetings, pairs, check_business
print(sum(1 for r in sections() if r["ug_catalog"] and r["status"] == "timed"))
print([(r["reference"], r["target"]) for r in pairs() if r["status"] == "necessary_pair"])
print([(m["date"], m["start"]) for m in meetings() if m["role"] == "midterm"])
print(check_business("12885", ["ECON 311"]))
```

每个学院文件保留采集时间、网页摘要、链接和最少量代码事实。核对当期信息时应同时查看 `source` 班级页和 `index_source` 时段来源。未收录教师、学生或课程描述。历史 STAT 院系限制样本是补充信息，与本批有重合，不能累加。

```bash
python -m university.policies.northwestern
python -m pytest university/policies/test_northwestern.py -q
# 可选重采，需 beautifulsoup4，网络请求之间有间隔
python -m university.policies.northwestern_extract --cache tmp/nu-new
python -m university.policies.northwestern_extract --cache tmp/nu-new --catalog
python -m university.policies.northwestern_extract --cache tmp/nu-new --pack tmp/nu-version
```

重采仅用于六院索引及本科目录。26 条人工核验班级详情应按新的课号、时刻与响应版本另行核实。无法核实的关系留缺，不能以旧版补齐。
