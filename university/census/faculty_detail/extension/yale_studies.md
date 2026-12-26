# Yale College · Directed Studies 组合、研讨容量与写作截止日

[2024–25 学年规定](https://catalog.yale.edu/archive/2024-2025/ycps/subjects-of-instruction/directed-studies/)和[2026–27 学年规定](https://catalog.yale.edu/ycps/subjects-of-instruction/directed-studies/)逐项读取。本科一年级学生须获项目录取。同一学期必须同时修 Literature、Philosophy、Historical and Political Thought 三门，第二学期要求完成第一学期三门。项目无起始先修课。常规周每门上一讲、两次同组研讨，共 9 次。每个研讨组最多 15 人。

[2024 秋](https://catalog.yale.edu/archive/2024-2025/ycps/courses/drst/)列 DRST 001a、003a、005a，[2026 秋](https://catalog.yale.edu/ycps/courses/drst/)列 DRST 0001a、0003a、0005a。两版均标 HTBA。不得把早期课纲时刻回填进新课表，也不得对春季自行生成课号。未署年[旧介绍页](https://directedstudies.yale.edu/about-us)提到 125 名录取者和 18 人讨论组，与带年份目录口径不同。录取人数和名义容量均不能当作已选三课的学生人数。

## 一门课的教学量和日程例外

[2024 秋 H&P 原课纲](https://directedstudies.yale.edu/sites/default/files/files/hp%20syllabus%20fall%202024.pdf)第 1 页列出 8 个研讨班，周一三 3 个、周二四 5 个。相同时刻有时并列两个组，按两个组保留。按当年上限，8 个组共至多 120 个研讨位置。这里没有个人执教能力、实际空余座位或其他两门的班数。按各组通常每周两次，常规周为 16 次研讨。第 1–2 页明确首周周五按周一上课，次周周一放假。首周和次周的组次分别为 3×2 + 5×1 = 11，3×1 + 5×2 = 13。原课纲还单列 8 月 30 日和 9 月 5 日两次讲课的调整。

同时参见[文学秋季](https://directedstudies.yale.edu/sites/default/files/files/DS%20Fall%202024%20Literature%20syllabus.pdf)、[哲学秋季](https://directedstudies.yale.edu/sites/default/files/files/Directed%20Studies%20Philosophy%20syllabus%20fall%202024.pdf)课纲。入学首周均有额外说明。未将只给日期的例外机械套用常规时刻来判定冲突。[2025 春哲学课纲](https://directedstudies.yale.edu/sites/default/files/files/DS%20Philosophy%20Spring%2025%20Syllabus.pdf)规定除第二周外通常逢周五，第二周改为 1 月 23 日周四下午 4 点。第 11 周所列 4 月 10 日为周四，与通则不符，保留原日期并标记，不补成周五。课纲中没有明确午别的时钟保留原文字段。

## 按学期核对学生负荷

两版目录均列每门课每学期 3 篇论文和 1 次期末考试。三门合计 9 篇、3 次考试，各门协调后每周最多交一篇。用[项目日历](https://directedstudies.yale.edu/syllabi/schedule-papers-colloquia-and-gallery-talks-0)链接的 2022 秋、2023 春和 2024 春原 PDF 复查，三期各有 9 个不同的论文截止周。2024 春 2 月 9 日 Literature 一项未在提取行给出编号，保持 null。另有 2024 秋文学 3 项和 2025 春[文学](https://directedstudies.yale.edu/sites/default/files/files/DS%20Spring%202025%20Literature%20syllabus%20new.pdf)、[H&P](https://directedstudies.yale.edu/sites/default/files/files/DS%20HP%20Shared%20Syllabus%20Spring%202025%20with%20reading%20assignments.pdf)各 3 项。后两期缺其他学科，不能判断是否全期遵守限制。共 36 个可定位截止日。日期不表示写作开始日、作业时数、实际提交或成绩。未采集个人资料。

## 模型接口

- `bundles()` 按学年返回有明文依据的秋季三课组合及规则。给 `seminar_bounds(headcount, rules)` 传入外部人数和对应规则，可得到名义上限推得的最低组数与常规周研讨组次。一个班一周开两次仍只占一组席位。下界未考虑时段、教室及教师可用性。
- `paper_rows()` 按原表页码返回截止日。对同一项目学期，`paper_conflicts(deadlines, weekly_limit)` 按周一至周日的 ISO 周汇总并返回超限周，不用总学时推测日负荷。
- `yale_studies.json` 的 `facts`、`sources` 逐键对应，含原网址、读取日、文件和选取字段摘要。时刻列表依次为星期、起、止、教室。日期例外另列，R 表示周四。`controls` 存核算及矛盾。`progress_rows()` 产出六期参考记录，不表示排课试验通过。
- 联网复核用 BeautifulSoup 和 PyMuPDF，至多两条 HTTP 传输同时进行，文件依序解析。离线校验无需这两个包。

```
python -B -m university.census.faculty_detail.extension.yale_studies check
python -B -m university.census.faculty_detail.extension.yale_studies replay
python -B -m pytest university/census/faculty_detail/extension/test_yale_studies.py -q
```
