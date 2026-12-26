# Berkeley 经济系 2026 秋期末时间与场地

[校方课页选值和注册处证据](berkeley_econ_finals.json)重读 [27 个原讲授主页](berkeley_econ_current.md)。27 个新取页面与此前原始摘要逐项相符。从独立的 Final Exam 区块提取考试日、时间、场地。共 26 个讲授有明确挂牌，涉及 39 个场地指派，其中 11 个考试多场地。ECON 191 未见该区块，考试未知。所列时间是页面公布的安排，无法证实具体执行、个人补考或考试座位数。

[校方考试分组说明](https://www.registrar.berkeley.edu/calendars/final-exam-groups/)把[秋季分组表](https://docs.google.com/spreadsheets/d/e/2PACX-1vTTlRUM8zSeNEoM5QRNgyADEwPe6CCPRFjFxRNAyu_T4KR9gLRVq2P5TfX-Evp4RYk3ei_vGTRYTpFs/pubhtml?gid=442186080&single=true&widget=true&headers=false)列为指引。程序核实 HTML 内嵌公开表标识后，用同一发布版本的 CSV 重新读取全部 20 组，核验周几、日期、时刻、分组条件。另核对[注册处有关共同考试组的说明](https://www.registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/final-exam-scheduling/)。本系 26 个可核对的挂牌时段全部与指引相符。ECON 191 虽可按指引推到组 9，仍保留挂牌未知。考试用网页实际钟点，不加课程的晚开始或 SIS 结束修正。

## 冲突与换时段边界

- 27 门的 351 对课中，325 对有双方挂牌，18 对考试时段相交。未发现这些相交对使用同一考试场地。其余 26 对因涉及 ECON 191 保留未知。没有学生选课联表，不能推断任何实际冲突人数。
- 在[4×2 的核心课程组合](berkeley_econ_pairs.md)中，八对都没有挂牌期末相交。只有 141 和 100B 同日，12 月 15 日分别 08:00–11:00 和 11:30–14:30，间隔 30 分钟。这个比较没有检查其他考试、交通或个人特殊安排。
- [ECON 140](https://classes.berkeley.edu/content/2026-fall-econ-140-001-lec-001) 明列共同组 3，12 月 14 日 15:00–18:00，Pimentel 1。ECON 1 和 100B 同属组 6。共同组优先于周课起始时刻。
- [ECON 101A](https://classes.berkeley.edu/content/2026-fall-econ-101a-001-lec-001) 本期为组 19，12 月 18 日 15:00–18:00，Hearst Field Annex A1。若将其换成[历史单次三小时模板](berkeley_econ_history.md)，按当前指引 M 15:00、F 14:00、M 16:00 分别对应组 8、15、13。140 的历史模板均仍按组 3 计算。任何换时段后的真实考试安排与场地授权均未知。

`course_rows()` 按 CCN 分开提供 `posted` 与 `guide`。`conflicts()` 列出全部 351 对，`pair_rows()` 仅列八对。时间均为当地午夜后分钟。`historical_slot_guidelines()` 仅把本期校方指导规则应用到 11 个过去模板，结果不是过去学期的考试记录，亦不构成改期批准。

```powershell
python -B -m university.census.faculty_detail.extension.berkeley_econ_finals check
python -B -m university.census.faculty_detail.extension.berkeley_econ_finals replay --ccn 21852 --ccn 21868
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_berkeley_econ_finals.py
```

移除筛选参数可串行重读全部 27 页。离线核验只需标准库。重读另需 BeautifulSoup。
