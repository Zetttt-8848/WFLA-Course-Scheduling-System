# 2026 秋季 · 九校授课层次复核

此前 [campus 索引](EVIDENCE_UNION.md)中，41 校各有一个主参考来源，32 校已有本科相关时刻证据。这次补查余下九校的 3,369 条已知时段，逐条核对原课号和学校自己的层次材料。**没有新增班号或席位。** 主参考有本科相关时刻证据的学校从 32 所增至 41 所，指标仅表示每校至少一条。各校样本范围、时段单位、日期证据和研究目的仍有差别。

| 学校 | 原有时段 | 课号或明确号段 | 另有一般指引 | 判定与保留项 |
|---|---:|---:|---:|---|
| Boston University | 86 | 76 | 0 | [注册处](https://www.bu.edu/reg/registration/abbreviations/)将 500–599 归为高阶本科及/或研究生，保留 10 条混合项 |
| Caltech | 481 | 88 | 0 | 只采用[数学](https://mathematics.caltech.edu/academics/undergraduate-studies/faqs-for-prospective-undergraduate-math-students)及[物理](https://physics.caltech.edu/academics/undergraduate-studies/faqs-for-prospective-undergraduate-students)两个单学科的 1–99 号段。其他学科和联名只保留[课程审批范围](https://registrar.caltech.edu/cataloger-and-catalog) |
| Princeton | 45 | 44 | 0 | [本科计算机科学](https://ua.princeton.edu/fields-study/departmental-majors-degree-bachelor-arts/computer-science)和[环境研究](https://ua.princeton.edu/fields-study/minors/environmental-studies)中逐号对照，COS 597C 未匹配 |
| Rice | 2,512 | 1,493 | 0 | [本科通告](https://ga.rice.edu/undergraduate-students/academic-policies-procedures/registration/)以 100–499 为本科常规层次，不扩展至 500 以上获例外许可者 |
| Stanford | 72 | 47 | 13 | 先对[数学系入门课](https://mathematics.stanford.edu/academics/introductory-math-courses)与[本科主修课号](https://mathematics.stanford.edu/academics/undergraduate-students/math-major)，[通用指引](https://explorecourses.stanford.edu/about)明确校内无统一编号制度 |
| Michigan Ann Arbor | 76 | 21 | 55 | [本科数学](https://lsa.umich.edu/math/undergraduates/undergraduate-math-courses/100-level-math-courses.html)和[2026 秋经济学专业](https://lsa.umich.edu/lsa/academics/majors-minors/economics-major.html)明示 5 个课号，其余只参考[学院说明](https://ii.umich.edu/ncks/students/courses.html) |
| UNC Chapel Hill | 29 | 23 | 0 | [校级编号](https://catalog.unc.edu/courses/course-numbering/)保留三条本研混合、一条需院系许可的研究生课和两条研究生专属 |
| Virginia | 7 | 6 | 0 | [注册处](https://registrar.virginia.edu/faculty-staff/course-numbering-scheme)以 1000–4999 为本科层次。KICH 1010/5101 为同一条跨层次记录 |
| Wake Forest | 61 | 61 | 0 | [数学本科公告](https://bulletin.wfu.edu/undergraduate/departments-programs/mathematics/)逐号匹配 24 个完整课号，保留 105L 的 L。原 60 个引用键均未补造日期 |
| 共计 | 3,369 | 1,859 | 68 | 这里相加只核查行数，不可作为共同学生池或班额总量 |

本科材料出现某门课程不说明所有本科生有权注册。通用编号指引、课堂教学层次、指定专业适用性、年级限制和学生个人资格各自独立。校级审批范围、本研共授、研究生课的本科特殊许可、未匹配课号均不纳入新增本科计数。九校中仅 Boston 的五条既有课纲讲课计划附起止日期。其余没有用全校日历补成逐班日期。原先 32 校各保留其原有判定标准，不能用这九校的细分规则统一解释。

## 离线使用

```python
from university.policies import evidence_union, level_audit
data = level_audit.enriched()
anchors = evidence_union.select(data, role="anchor", required=["ug_timed"])
assert len(anchors) == 41
views = list(level_audit.records("stanford.edu"))
slots = list(level_audit.meetings("unc.edu"))
```

`enriched()` 在内存中叠加九校的直接依据。选择 `include_guidance=True` 才额外计入 68 条一般指引。逐行的 `ug_evidence` 和逐校的 `ug_timed` 包含指引，若只用直接依据，逐行筛 `level == "ug"`，逐校取 `direct_timed`。所有原始分母、旧版及补充来源保持不变。没有现成可用的学校级真实注册分母。 `level-audit.json` 内列来源、适用范围、检索日及版次。对无法直接打开的索引页只记录校方公开检索结果明确显示的课号或号段。

```text
python -m university.policies.level_audit --summary
python -m university.policies.level_audit --school umich.edu --rows
python -m pytest university/policies/test_level_audit.py -q
```
