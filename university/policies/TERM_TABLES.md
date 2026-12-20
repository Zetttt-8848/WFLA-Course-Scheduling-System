# 三校院系秋季表的报名键、时段与班额

采用 2026-12-20 公开检索的院系原表。通过 Exa 的学校页面索引核对，无法还原注册首日的状态或当日网页版本。保留[字段摘录](term-tables.json)和原页定位，不保存姓名、私人资料或课程描述。按表内报名键区分一个班的多个时段，取消记录明确排除。所有案例为局部观察。

| 公开来源 | 原班数 | 明示取消 | 有钟点班数 | 时段数 | 余下班中单值上限或分母 |
|---|---:|---:|---:|---:|---:|
| [UC Davis 数学本科表](https://www.math.ucdavis.edu/undergrad/courses/current-course-offerings) | 206 | 10 | 196 | 382 | 194 |
| [Johns Hopkins 数学本科表](https://mathematics.jhu.edu/undergraduate/courses/) | 122 | 8 | 71 | 136 | 114 |
| [UNC Chapel Hill 古典学 8/20 版](https://classics.unc.edu/wp-content/uploads/sites/577/2026/08/2269-Course-List-08202026.pdf) | 28 | 未列 | 28 | 29 | 24 |

## UC Davis

Fall 2026 标题下的 402 行按非空 CRN 栏切组，含 10 个 CANCELED 标题及对应续行。196 个数字 CRN 中 186 个各含两段。排课时同一 CRN 的各段须一起看。[48290 详情](https://www.math.ucdavis.edu/courses/course_detail?select_reg_id=18196)逐项确认 MAT-021A H01 讲课为周一、三、五 13:10–14:00，讨论为周二 15:10–16:00，另须核实数学准备要求。其他组按原表顺序保存，未确认第一行必为讲课。48962 和 48973 的 Cap 均空，48973 的数字 4 位于期末代码列，不用它补班额。

[注册处通用教室表](https://registrar.ucdavis.edu/faculty-staff/classroom/ga-cap-sorted)列出 148 间名义教室。只对统一大小写和移除 Hall 后相同的房间号作参考匹配，225 个时段有结果。按同地、同星期、相同起止时刻聚合不同班号，有三处表列上限之和高于名义室容。

| 地点 | 公开班号 | 时段 | 班限和 / 名义座位 |
|---|---|---|---:|
| Olson Hall 158 | 48299、48300 | 周一三五 11:00–11:50 | 90 / 74 |
| TLC 2010 | 48308 至 48312 | 周一三五 15:10–16:00 | 207 / 175 |
| TLC 3211 | 48312 | 周二 18:10–19:00 | 41 / 40 |

这些是需复核的差异。班号间可能共用限额，教室表未标适用学期，实际人数未知。没有由此判定超员或无解。[数学准备测评](https://www.math.ucdavis.edu/undergrad/math_readiness)列 MAT 12、17A、19A、21A 的总分与三角分项要求。已取得 MAT 12 的 C− 或更高成绩可直接满足后续三门的重测豁免，未将一般说明视为逐人资格。[候补规则](https://registrar.ucdavis.edu/registration/register-for-classes/wait-lists)说明任何课表时间冲突都可能阻止自动递补，须先解决或取得许可。

## Johns Hopkins

在同一公开多学期表中仅选 Term 精确为 Fall 2026 的 122 个课程和班别键。114 个未被标作取消的班全部显示 Closed。其中至少 83 个同时在 Available 数字列显示正数。未公开具体分子，分母小于 10 时连正数标志也不保留。该现象说明数字列不能单独作为可以报名的依据。未列时刻的 43 个班保留在班别层。地点多为建筑物标签，不当成教室。AS.110.201 (03) 的周四同一钟点在一行中重复两次，仅计一次，同时保存重复数。

[校方注册说明](https://studentaffairs.jhu.edu/registrar/students/registration/)将候补限制为同时最多三门，同一门只能候补一个班，跨学期也要合计。时间冲突需取得任课方同意并经相应部门办理。页面本科标题只说明课程被列出，不作为所有学生可选的结论。

## UNC Chapel Hill

古典学表的 26 个检索表行中，两行各包含两个独立课号和班号，按顺序分开。两对都在 MU0221 同时上课，未证明共用席位。LATN 101 的 001 班只用一个班号 2287，周一和周五 12:20 开课，周二和周四 12:30 开课。两段只计一次 22 人班限。四个以斜杠分隔的 Seats 栏保存原数字序列，不取和、不选最大项，也不按比例分配。课程层次混合，公告提示以学校注册系统为准。无学期末撤班核验。

## 重放

```bash
python -m university.policies.term_tables
python -m pytest university/policies/test_term_tables.py -q
```

```python
from university.policies.term_tables import sections, meetings, readiness, nominal_checks
print([r for r in nominal_checks() if r["review"]])
print(readiness("MAT-021A", total=35, trig=3))
print([r for r in meetings("unc.edu") if r["class_id"] == "2287"])
print(len(list(sections("jhu.edu", include_canceled=True))))
```

复采时先核对学期标题，再按各表 fields 顺序摘出对应字段。Davis 的 source_rows 是去掉表头的记录顺序。JHU 按原多学期 AS 和 EN 班表的顺序从 1 计。UNC 以公开检索表原行计。保留日期、版本和撤班标签。不可从其他学期替换来源，源站内容更新时另存版本。
