# 五校局部课表和访问清单

2026-12-20 检查 2026 秋季公开页面。下表各行有不同分母。没有读取学生名单或注册系统，没有把教室席位当成班额。按本地钟点表示，R 代表周四。缺少上下午的按昼间解释。原星期和时刻可在 [departments-fall.json](departments-fall.json) 复核。

| 来源 | 原表 | 有效时段 | 本科与班次范围 |
|---|---:|---:|---|
| [Florida Hamilton School](https://hamilton.ufl.edu/courses/fall-2026-courses/) | 74 个独立班号 | 100 | 71 个班可读，部分周二和周四不等长。54 个班的课号可在[本科目录](https://catalog.ufl.edu/UGRD/courses/hamilton/)中查到。其他按[号段说明](https://approval.ufl.edu/help/definitions/)区分 |
| [UC Irvine 交通相关课程](https://sites.its.uci.edu/~mmcnally/its-tp26.html) | 21 行 | 19 | 可读时段含 7 个本科号段、1 个双层次合授和 11 个研究生或专业号段。没有班号 |
| [Georgetown 社会学](https://sociology.georgetown.edu/course/) | 18 行 | 18 | [本科号段](https://registrar.georgetown.edu/course-renumbering-project/course-numbering-system/)，6 行有班别 |
| [WashU 人类学](https://anthropology.washu.edu/undergraduate-course-offerings) | 28 行 | 28 | 本科开课表，不含春季或其他目录列表。保留原 GH/E 标签 |
| [Vanderbilt 访课清单](https://admissions.vanderbilt.edu/visit/class-visits/) | 272 个访课选项 | 271 个访课时段 | 仅访问观察，默认查询授课时段时排除。34 行工程表明确标明本季，其余按整页学期背景记录 |

## 具体核查

- Florida [23999](https://hamilton.ufl.edu/course/23999-liberty-and-order-ppel-perspectives/) 的星期栏写周一三五，时段栏写周二四，详情页也保留矛盾。隔离该班。两班没有公开时刻。[27509](https://hamilton.ufl.edu/course/27507-special-topics-in-ppel-cold-war/) 网址出现 27507，详情页班号与课表一致，保留核查提示。部分课程按专业、高年级或已取得的指定学科学分核对。qualifying_credits 只能传已核实符合列出学科范围的学分，不能直接用总学分。
- UC Irvine 页将部分星期写作 TT。按周二和周四解释并单独标记，不作正式 WebSoc 注册依据。[2026–27 目录释义](https://catalogue.uci.edu/about/)说明 Concurrent 是本科和研究生两个级别共同教学。[ENGRCEE 114 与 214](https://catalogue.uci.edu/allcourses/engrcee/)互相注明这种关系，不能当作学生应同时选择两门课。ENGRCEE 121、125、[ECON 145E](https://catalogue.uci.edu/allcourses/econ/) 和 [STATS 67](https://catalogue.uci.edu/allcourses/stats/)各有优先群体。仅标注非优先的学生仍可能有资格。STATS 67 和 STATS 120B 另有计分限制。统计课页面仅示四种选项，没有补时间。
- [Georgetown 专业要求](https://sociology.georgetown.edu/undergrad/majoring-in-sociology/)规定 3901、3902、3903 必须在高年级研讨课之前修完。SOCI 3901 在第三学年迁往 Capitol Campus 或全年海外学习的特定情形下可申请第二学年修读。2027–28 才开始的仅春季开课规则不适用于本季。[WashU 荣誉论文路径](https://anthropology.washu.edu/honors-thesis)有 4960 秋和 4961 春的连续要求。两课最多 3 学分计入本专业。Latin Honors 成绩线另列，不直接判定选课资格。
- Vanderbilt 按四张访课表保留原行，合并单元格只继承原表的课程代码。无学科的数字不补学科，ES 1401/2/3 不自动拆开。ENED 2430 把结束时间写在开始之前，予以隔离。Alumni 201 按同校既有名册的 ALUM 201 暂作名义容量旁证，不能证明当季场地实际开放。

## 离线复核

```bash
python -m university.policies.departments
python -m pytest university/policies/test_departments.py -q
```

```python
from university.policies.departments import GU, UF, VU, records, meetings, review, progress_rows
print([x for x in records(UF) if x["clock_anomaly"]])
print(review(GU, "SOCI 4961", prior=["SOCI 3901", "SOCI 3902"], concurrent=["SOCI 3903"]))
print(len(list(meetings(VU, include_visit_options=True))))
print(list(progress_rows()))
```

[条件规则](department-rules.json)只覆盖人工核对过的课号，review 返回已知检查结果与来源，实际准入和可用席位均留空。用 `python -m university.policies.department_source 新文件.json` 另采五校表和 Florida 本科目录，需 requests 和 beautifulsoup4。保留当季来源，不覆盖旧快照。复采后须另查正则匹配、院系教学规则和异常字段。
