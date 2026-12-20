# 三个院系的选课条件核查

这些逐行记录来自 2026 年秋季公开页面，采集于 2026-12-20 UTC。相互独立的院系样本不能作全校分母。没有读取学生档案、教师身份或真实个人申请。每行可通过 `source` 和各文件的 `sources` 回查来源、时间及原始响应 SHA-256。

| 数据范围 | 原表行数 | 有时刻的行 | 可查专业名单 | 主要缺口 |
|---|---:|---:|---:|---|
| UC San Diego 本科 CSE | 46 | 0 | 20 | 公布的是目标容量，缺实际放位数量和时段 |
| Northwestern STAT | 25 | 25 | 11 | 另有 1 行讨论课时间须查 CAESAR，未查实时座位 |
| NYU 本科 CSCI-UA | 91 | 88 | 未查到 | 联选说明有矛盾，逐班日期不详 |

## UC San Diego

[CSE 秋季更新](https://cse.ucsd.edu/undergraduate/fall-2026-undergraduate-course-updates)标示 9 月 21 日更新。专业优先、专业限制和合开是三个不同条件。五行带优先标记，涉及 CSE-008A、011、029、100。面向 CSE 或 ECE-BS-001 的本科生，满班后须在当地 9 月 13 日 20:00 前加入候补，获优先选课许可后须在 9 月 16 日 23:59 前自行完成选课。页面部分扩容时点仍写 TBD。已到候补截止日或符合专业要求，不保证有名额。CSE-012、020、021、030、101 的当季例外明确不保留该类席位。优先期后需看实际候补顺序和学分限制。

20 行有专业限制。专业码取自[本科课程先修表](https://cse.ucsd.edu/undergraduate/courses/prerequisites-cse-undergraduate-classes)，与本季星号逐课关联。未列专业可能有 TEA 申请途径，应转人工复核。CSE-087 明列 first-year academic standing，不能仅用入校年份替代。10 行带合开标记，应选对应培养层次的版本，不能自动转入另一层次。五行有授权相关提示。原文的先修项只有形式清晰时才解析，外层各组均需满足，每组取任意一门。包含补充文字、特殊分数条件等的项保留未知，学分互斥提示也需回原页核实。

44 行有可作参考的限额数值。CSE-191 和 CSE-197 列示 9999，保留在 `term_limit` 并将 `section_max` 留空。此处采取保守处理，未证实 9999 的含义。首次放位说明即使引用了以后可能出现的全部开放提示，仍按首次放位处理。没有将计划数换算为实时可选容量。

## Northwestern

[Statistics and Data Science 年度课表](https://statistics.northwestern.edu/courses/2026-2027-course-schedule.html)仅抽取 Fall 2026 段。20 行明确含本科群体，4 行仅标 G，另有 1 行未标层次。RE-DSM 和 RE-DSM+ST 对应不同专业范围，RE-IP 涉及教师许可。六行 RE-RPSE 由院系预先安排到具体季度和年份，页面说明座位已分配。PRS 系列是预注册建议，不当成专业禁令。STAT 228-0 需保留一段主课与一段讨论课，STAT 210-0 只显示主课，讨论课时刻未知。

## NYU

[纽约大学计算机系本科课程表](https://cs.nyu.edu/dynamic/courses/schedule/?level=UA&semester=fall_2026)共 23 个课程代码，91 个注册号中 19 条带组件关联说明。8947 与 8948 的讲课与讨论课指向互相吻合。8927 与 8943 的说明指向本课程下未见的节号。8953 与 8954 都将对方写为讲课，角色相互矛盾。上述异常一律保留供核查。仅单向说明的班次不能由程序推定其完整联选方案。不得把该表与早期 NYU 样本累加。

## 调用及复现

```python
from university.policies.enrollment import sections, review
result = review("ucsd.edu", "CSE-103", "001-000-LE",
                programs=["MATH-BS-003"], completed=["MATH-020B"])
print(result["checks"], result["missing_clauses"])
print([r for r in sections("nyu.edu") if r.get("link_status") == "contradictory_role"])
```

仅使用匿名属性。未给出条件时返回待核提示，`checks` 为空也不代表可以选课。所有输出保留 `eligibility_verified=None` 和 `seat_available=None`。时间按当地时间解释，未标起始上午或下午时，只接受与结束时刻同日且持续不足 6 小时的唯一结果。这一解析约定不作为校方规则。所有行缺少逐班的实际日期区间。

```bash
python -m university.policies.enrollment
python -m pytest university/policies/test_enrollment.py -q
# 可选重采另需 beautifulsoup4，日期改为实际版本
python -m university.policies.enrollment_sources ucsd.edu --dest tmp/enrollment-new --version 2026-12-20
python -m university.policies.enrollment_sources northwestern.edu --dest tmp/enrollment-new --version 2026-12-20
python -m university.policies.enrollment_sources nyu.edu --dest tmp/enrollment-new --version 2026-12-20
```
