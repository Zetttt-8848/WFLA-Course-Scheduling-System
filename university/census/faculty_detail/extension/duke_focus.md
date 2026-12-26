# Duke 一年级 FOCUS，主题内两门研讨和共同讨论课

[2026–27 项目总览](https://focus.duke.edu/focus-glance)、[16 组目录](https://focus.duke.edu/clusters-courses)以及每组课程页面给出在校方排课时必须共同考虑的课程结构。[学生课程说明](https://focus.duke.edu/for-students/prospective-students/your-schedule)、[注册规则](https://focus.duke.edu/for-students/prospective-students/registration-process)、[FAQ](https://focus.duke.edu/for-students/prospective-students/faq)和[讨论课教师说明](https://focus.duke.edu/for-faculty/idc)未单独署年，分别记录。

|阶段|规定组合|可核对的安排|
|---|---|---|
|一年级秋季|同组 2 门研讨 + 共同 IDC + 2 门组外课|IDC 每周安排 30 分钟晚餐和 60 分钟讨论，S/U 计分|
|一年级春季|组内 WRITING 120 一门 + 3 门组外课|页面没有逐班时刻或完整课号对应关系|

上表的 IDC 总学分是 0.5，活动按周安排，不能按周累计学分。每组公布 3–5 名教师和至多 36 名学生，每门研讨上限 18 人。IDC 可由常规职级教师、访问教师或员工带领，研究生可和教师导师共同主持，本科生只能协助。教师数和每周 90 分钟的共同活动不能直接换算为个人教学负荷。

只限一年级首学期进入，FOCUS 自身没有先修要求，组外课程的先修和工程等专业要求另查。项目和注册处安排组内注册，学生不能自行更改，需要协调批准。首选研讨不保证分到。组内研讨和共同讨论也不能占用同一段时间。

## 逐组识别与去重

按每个组页面内的课程标题顺序标识候选。16 组共 56 个秋季研讨标题、30 个春季写作课标题。秋季有 9 组列 4 项、6 组列 3 项、1 组列 2 项。[Geopolitics & Culture](https://focus.duke.edu/clusters-courses/geopolitics-culture) 仅见两个带 FS 的标题，与通用说明的 3–4 项存在差异。保留差异，未补第三项。

- 同一标题列出的交叉课号仍为一项，共 84 个含完整数字的标签。3 个标题附带无完整编号的学科，保留于 `unresolved_subjects`，未借用邻近数字。
- [Global Energy](https://focus.duke.edu/clusters-courses/global-energy-past-present-and-future) 有两条 Engineering 95FS，标题不同。反过来，Psychology 197FS 的同一标题又在两个组出现。另有两个春季写作标题跨组重复。未获得共享开班及容量证据，不能把重复项直接合并，也不能重复计入资源。
- 仅按秋季标题位置两两组合得到 73 种待核查候选。授课时间、同号多修规则、个别课资格和真实交集人数未知。数量不能视作兼容课对数、选课人次或已满足请求数。

## 两个历史分母

[Duke Today，2017-09-28](https://www.today.duke.edu/2017/09/two-decades-later-focus-remains-staple-dukes-first-year-program)记录当秋 13 组共 360 名参加者。[2018-09-28](https://today.duke.edu/2018/09/interdisciplinary-units-find-focus-gateway-first-year-students)记录 15 组共收到超过 500 份申请，单个 Global Energy 组 30 名参加者，约半数来自 Pratt，精确分院人数未知。没有把申请量当注册量，也没有将旧组人数或当前上限回填到新课程。

## 接口

`templates()` 每组一行，附规则和该组网址。`candidate_rows()` 分列两个研讨候选、共同讨论要求，兼容性和人数留空。`progress_rows()` 返回两条历史记录和一条当前项目记录。`duke_focus.json` 按来源键对应网页地址、日期与哈希。`heading_hash` 只用于检查同标题，位置从 1 开始。未发布课程长文、个人名单和联系方式。

```
python -B -m university.census.faculty_detail.extension.duke_focus check
python -B -m university.census.faculty_detail.extension.duke_focus replay
python -B -m pytest university/census/faculty_detail/extension/test_duke_focus.py -q
```

重读使用 BeautifulSoup，从 24 个公开页面按至多两路并发取数。
