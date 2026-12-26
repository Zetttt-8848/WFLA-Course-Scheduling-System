# 弗吉尼亚大学讨论班及批改负荷

本表只收集能说明本科教学工作量的系级规定和例子。三个系的适用对象、时期和工作类别各异，不能拼成一个全校人力标准。未获聘任人数、任课资格、个人时段、剩余工时或真实选课需求。

|来源与定位|计量方法和适用范围|
|---|---|
|[社会学系 2026–27 手册](https://sociology.as.virginia.edu/sites/uva-as-sociology/files/2026-10/Sociology_Graduate_Handbook_2026-27_10.05.2026_0.pdf)，PDF 页 21、23–24|明确涉及本科教学。普通三班和四班助教一学期分别约 200、266 小时，含备课和批改等。所列每周 10、13.3 小时按聘期 20 周求平均，大部分工作集中在约 15.5 周。通常每周至少 2 小时答疑。全时学生全部校内工作合计每周超过 20 小时须书面批准。实验辅导另属每周约 3–5 小时岗位，不叠加。|
|[MESALC 手册附录 D](https://mesalc.as.virginia.edu/appendix-d-teaching-assistants)，无日期|纯批改岗位周均 7–10 小时，教学助理周均 10–12 小时内已含 3 小时教学接触。讨论班总计不超过 60 人属该系指引，未限定仅本科。|
|[人类学系手册](https://anthropology.as.virginia.edu/sites/anthropology.as.virginia.edu/files/inline-files/Grad%20Handbook%2C%202024-25.pdf)，PDF 页 30–32|保留印刷更新日 2022-04-11，文件名年款另为 2024–25。讨论型 DITA 通常三班，每班一般至多 20 人。讨论型、写作型 WITA、学生中心型 SCLTA 分项合计 200、200、210 小时，原表总计均写 200。末项差 10 小时照录。示例未证实为当期本科安排。|

## 读取与复查

执行 `python -m university.census.faculty_detail.extension.virginia_assistance check` 离线校验。换为 `replay` 可用 PyMuPDF、Beautiful Soup 重读三份校方资料，比较选定字段与原始文件指纹。单测位于 `test_virginia_assistance.py`。每来源一条 `progress_rows()`。

`facts.anthropology.examples[role].tasks` 每个数组顺序为数量、单件分钟数、公布分项小时、是否随批改量变化。两场考试的单件时间已含两次批阅。调用 `workload("DITA")` 等返回按任务计算的整分钟数和印刷总数。可选 `papers_per_assignment` 假设每轮批阅相同的收件数，按单件分钟数线性重算，保持讨论、答疑等非批改时间不动，返回 `hypothetical_grading_volume`。此参数未承诺新增学生仍满足分班人数指引。所有情形的实际可用余量均保持为空。
