# Berkeley 经济系 2026 秋季班次与登记条件

2026-12-26 核对[经济系公开课表](https://econ.berkeley.edu/courses/courses)。按页面给出的学期筛选和分页链接读取 [1](https://econ.berkeley.edu/courses/courses?term_reference=29&page=0)、[2](https://econ.berkeley.edu/courses/courses?term_reference=29&page=1)、[3](https://econ.berkeley.edu/courses/courses?term_reference=29&page=2)、[4](https://econ.berkeley.edu/courses/courses?term_reference=29&page=3) 页，行数依次 100、100、100、44。`berkeley-econ.json` 保留页级地址、UTC 提取时间、完整响应摘要和非个人教学字段。`detail` 由已核对的逐行课程链接还原。课程简介、教师姓名和登记人数未收录。本批仅覆盖该系这四页。

| 核对范围 | 数量 |
|---|---:|
| 课号 / 独立 CCN | 61 / 344 |
| Level 明标本科 / 研究生 | 206 / 138 |
| 明标本科的课号 | 29 |
| 本科讲授 / 讨论 / 小组 / 独立学习 | 27 / 173 / 5 / 1 |
| 有钟点和实体地点 / 有钟点的线上课 | 239 / 1 |
| 仅有钟点 / 缺时段 | 2 / 102 |
| 实体房间 / 有名义上限 | 100 / 91 |
| 有名义室容的 CCN / 其中本科 | 204 / 194 |

未从课号推算人员年级。保留 ECON C3 的线上钟点，不能将其当作异步。缺时段的 102 条不作为零负荷。原表明确列出星期和开始、结束时刻，保留 :29、:59。一行只有一组常规钟点，未确认逐次上课、异步工作、换课或短周安排。`concurrent()` 在系表内部未检出同室、共同星期、时钟相交的不同班号对，不能推断其他院系不占用。

## 历史限额与物理座位

[历史索引对照](berkeley-econ-index.json)只用公开检索页显示的校方 Class Search 早期信息。`indexed()` 各行附来源网址和搜索引擎标示的约 5 或 6 个月索引年龄。教育层次来自系表，历史记录核对 CCN、完整课号、班别、组件、星期、起止、地点和学分，均吻合的有 41 条。其中本科 8 讲授、30 讨论，研究生 3 讲授。其 8 月 26 日至 12 月 11 日区间含阅读周，`regular_dates` 仅投影至 12 月 4 日，剔除校历假日。其他班次日期未知。`other_display_codes` 只记录同页另列课号，例如 [C181](https://classes.berkeley.edu/content/2026-fall-econ-c181-001-lec-001) 对应 ENVECON C181，不推断共享名额或实际合班。未用实时开放位、候补人数或受限系统。

[教学资源政策](https://econ.berkeley.edu/resources/teaching/enrollment-management)说明经济系本科登记上限不能超过教室容量。唯一可见矛盾是 [ECON 119 的 CCN 21900](https://classes.berkeley.edu/node/518202) 早期上限 225，和 [Hearst Field Annex A1](https://odac.berkeley.edu/navigating-berkeley/classrooms/hearst-field-annex-a1) 的 222。相差 3，来源和时间不同，单独警示，不能说实际超员，也不自动改写任一侧。

`rooms()` 先复用 [EECS 教室证据](BERKELEY_SPACE.md)，再按 [ODAC](https://odac.berkeley.edu/wayfinding/campus-buildings) 同楼同室核对。新核 10 间 UAB 教室逐个核对明确席位，均标 2026 年 6 月刷新，各 32 席。例如 [111](https://classrooms.berkeley.edu/uab-111)、[217](https://classrooms.berkeley.edu/uab-217)、[329](https://classrooms.berkeley.edu/uab-329)。[241 Giannini Hall](https://are.berkeley.edu/are-room-reservations/421-giannini) 标 41 席。缺失或冲突的数值不代填，名义上限不提供预约权。

## 本科联选如何使用

[经济系登记政策](https://econ.berkeley.edu/courses/course-enrollment-policies)混列当季与次季消息。只引用一般规则，不将次季特批表套用到秋季。带配套小班的课程须讲授与所选小班均有位。候补在讲授层面排序，按所选小班余位办理。换至已满小班可丢失现有登记，原候补换班可能重新排队。相同教学助理同意可在到场层面调整，不说明注册关系自动更改。经济系不批准时间冲突豁免。高阶课第一阶段通常面向已申报本专业学生，100A、100B、101A、101B、140、141 从这项限制中列为例外，仍须核先修和个人资格。

`options()` 对 21 个有讨论的本科课号，按本期同课号仅一讲授关联到 173 个讨论 CCN，均未发现讲授与自身讨论的周时刻冲突。仅 8 对能同时追到双方早期限额。`historical_pair_bound` 是两项较小值，多个组合共用同一讲课上限，不能逐组累加。另 6 个讲授课号没有对应讨论记录，不能据此排除其他要求。每课只计一次学分。候选未核到正式登记包、相应保留席、个人许可、教师可用时间或地点转场。`section_max` 始终保留当期未知。

```python
from university.policies import berkeley_econ as econ
rows = {r["ccn"]:r for r in econ.sections()}
pairs = [p for p in econ.options() if p["discussion_ccn"]]
assert len(rows) == 344 and len(pairs) == 173
```

```powershell
python -B -m university.policies.berkeley_econ
python -B -m pytest -q university/policies/test_berkeley_econ.py
# 可选，按页序给出获准保存的四份本地 HTML，需 Beautiful Soup 4
python -B -m university.policies.berkeley_econ_source tmp/p1.html tmp/p2.html tmp/p3.html tmp/p4.html
```
