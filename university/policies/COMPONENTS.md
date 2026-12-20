# 讲课、小班与预留席位核查

2026-12-20 复核三校的 2026 秋季局部资料。原始事实、解释和候选组合分层存放。每一条来源带有采集日期。日期不代表校方最后更新时间。所有时间为校区当地时间，R 指周四。各校都缺少完整的逐班教学首末日和学生级授权。本批不推算实际录取、教室开放或独立人数。

| 学校 | 授课范围 | 可读时段 | 不重叠的候选配对 |
|---|---|---:|---:|
| Princeton | 九门课。40 个官方班号含 9 个取消，另有 COS 126 的 14 个课程表组件 | 45，含 1 个关闭班 | 36 |
| Stanford | 数学系秋季 57 行与 MATH 51 专页 23 行，五个讲课行一致并去重 | 72，另 3 行无时间 | 90 |
| Notre Dame | MATH 10350 八个讲课班与 MATH 12350 十八个辅导班 | 26 | 144 |

“候选配对”只把同门或明确同修的两类组件中，时段完整且互不重叠的组合列出来。不能把笛卡尔积当作可注册组合。亦不按组合数、别名数或重复授课次数计算容量。

## 事实与限制

- Princeton 使用 [COS 226 注册处](https://registrar.princeton.edu/course-offerings/course-details?courseid=002054&term=1272) 等八份 1272 学期详情的**公开检索索引**。网页依赖 JavaScript，索引缓存年龄不同。逐门链接和原检索年龄标签保存在 [conditions.json](components-fall/conditions.json)。“Seats Open”有 22 条正值，COS 597C 一条原值为负且显示 Closed，COS 217 的八条为 Error。取消记录另存。没有计算或发布逐班已选人数，也不从空位推导班额。COS 429 的 20 个研究生预留席位和 ENV 304 的三组年级预留分别记录。预留总数与开放数的包含关系没有确证。
- COS 302 另列 SML 305、ECE 305，ENV 304 另列 ECO 328、EEB 304、SPI 455，均按一个注册处页面下的班号处理。别名不证明在其他专业可抵学分。资格核查保留同修 COS 324 的例外、COS 217 的研究生申请路径和新生限制等条件。COS 597C 含本科高年级与研究生受众。其余课程不按号段推断学历层次。
- [COS 226 秋季课程表](https://www.cs.princeton.edu/courses/archive/fall26/cos226/) 七项与注册处的未取消项逐一核对星期和时间，补录场地。[COS 126 时间表](https://www.cs.princeton.edu/courses/archive/fall26/cos126/schedule/) 和[课程要求](https://www.cs.princeton.edu/courses/archive/fall26/cos126/syllabus/)说明课内小班制度。其他课程的联选提示参照[较早一版教务 FAQ 第 2 页](https://registrar.princeton.edu/sites/g/files/toruqf136/files/2020-08/Course%20Enrollment%20FAQs.pdf#page=2)，不把旧学年注册方式视为本季强约束。Friend 101 容量来自独立教室页。Andlinger 017 和 Stanford STLC115 按缩写和房号与已有名册核对，只提供名义容量。
- Stanford [数学系课程表](https://mathematics.stanford.edu/academics/courses)为混合层次。仅 [MATH 51 的课程页](https://web.stanford.edu/class/math51/moj.html)直接给出 5 个讲课号、18 个讨论号和选讨论课的义务。MATH 51ACE 为另行申请的附加课，仍须参加讨论课。[首次选数学课的诊断](https://mathematics.stanford.edu/academics/math-placement)与 [MATH 21 认可学分](https://mathematics.stanford.edu/academics/introductory-math-courses/choosing-right-math-course/why-must-math-21-be-taken-math-51)分别核对。
- Notre Dame [本科数学目录第 2–3 页](https://catalog.nd.edu/undergraduate/courses/math/math.pdf#page=2)列出 MATH 10350 和 12350 相互同修。用[一年级选课说明](https://advising.nd.edu/first-year-and-incoming-students/requirements-and-credits/calculus-requirements-by-major/)与[课程表](https://academicweb.nd.edu/~m10350/instructors.html)核对讲课与辅导类别。目录的 10150 先修字样需结合安置和先修学分判断。[考试页](https://academicweb.nd.edu/~m10350/handout/10350_Course_Pac_F26.pdf#page=2)的四个单次考试不并入周课表。课程表未写上下午，按昼间解释，原楼名缩写不合并。COS 126 亦有省略上下午的记录，见 `clock_basis`。

## 复核方式

```bash
python -m university.policies.components
python -m pytest university/policies/test_components.py -q
```

```python
from university.policies.components import (PR, ST, ND, meetings, links, candidates,
    review_princeton, review_math51, progress_rows)
print(list(links(ND)))
print(review_princeton("ECO 328", qualifications=["calculus"], standing="first_year"))
print(review_math51(first_math=True, math21_credit=False, diagnostic=True))
print([r for r in meetings(PR, include_canceled=True) if r["number"] == "22471"])
print(len(list(candidates(ST))))
print(list(progress_rows()))
```

`requirements` 外层全部满足，内层任选一项。资格标签只用于匿名的条件测试，包含等价证明和许可占位符。无警示也不会返回“允许选课”。默认过滤取消，保留关闭、未知、负值。课程代码加班别识别同一课程的组件，不把校方缺少班号的行补成班号。

另行复采五份公开课程表可运行 `python -m university.policies.component_sources 新文件.json`。需 requests 和 beautifulsoup4，按各站点限制控制频率。程序每页仅请求一次，校验学期、表结构、数量和时间，拒绝覆盖已有文件。注册处公开索引和教学规则为人工核对，须另查原链接后存新版本。离线复核不需要联网。
