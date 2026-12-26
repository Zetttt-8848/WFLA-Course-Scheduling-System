# Berkeley 经济学 101A 与 140 的历年 001 讲授

[取数与校验信息](berkeley_econ_history.json)新增 16 个公开 001 讲授页面、16 个所附讨论面板和 2 个多地点讨论详情。另从[冻结的 2026 秋数据](berkeley_econ_current.md)直接读取两门。样本只包括春秋常规学期的 001 班及其明确关联讨论。未把它视作当学期全部开课，也未获取个人名单。每期 CCN 仅在该期内识别。所有时间为本地周时段，R 表示星期四。下表把 SIS :29 和 :59 结束标记恢复到下一整半小时。

|期别|101A 预约时段|140 预约时段|两讲授通常每周相交分钟|
|---|---|---|---:|
|2023 春|TR 11:00–12:30|TR 15:30–17:00|0|
|2023 秋|M 15:00–18:00|TR 11:00–12:30|0|
|2024 春|TR 17:00–18:30|TR 15:30–17:00|0|
|2024 秋|F 14:00–17:00|TR 15:30–17:00|0|
|2025 春|TR 09:30–11:00|TR 09:30–11:00|160|
|2025 秋|TR 17:00–18:30|TR 17:00–18:30|160|
|2026 春|M 16:00–19:00|TR 14:00–15:30|0|
|2026 秋对照|W 17:00–20:00|MW 18:30–20:00|80|
|2027 春未来挂牌|TR 12:30–14:00|TR 14:00–15:30|0|

## 可作为调整参照的部分

- [2024 秋 140](https://classes.berkeley.edu/content/2024-fall-econ-140-001-lec-001)在 Wheeler 150 使用 TR 15:30–17:00，登记 510/510。这一时段也见于[2023 春](https://classes.berkeley.edu/content/2023-spring-econ-140-001-lec-001)和[2024 春](https://classes.berkeley.edu/content/2024-spring-econ-140-001-lec-001)。地点并非三次相同。
- 101A 的 TR 17:00–18:30 在[2024 春](https://classes.berkeley.edu/content/2024-spring-econ-101a-001-lec-001)和[2025 秋](https://classes.berkeley.edu/content/2025-fall-econ-101a-001-lec-001)重复。若要维持 2026 秋每周一次，共有 3 个历史单次三小时模板。每周一次与每周两次的预约总分钟均为 180，按[通常晚 10 分钟开始](https://www.registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/)则分别为 170 与 160。互换时应单列教学接触时间变化。
- 2027 春仍属未来挂牌，登记和候补随时可能变化。本期和将来期均未进入历史时段池。过去出现过的时段与场地，不推定 2026 秋可用或符合当前排课、考试和审批条件。

## 能量化的周教学量

18 个讲授共带 183 个讨论，每个讲授登记和所附讨论登记之和逐项相等。计算时对每个 CCN 仅计一次周时段。[2024 春 140 讨论 112](https://classes.berkeley.edu/content/2024-spring-econ-140-112-dis-112)与[113](https://classes.berkeley.edu/content/2024-spring-econ-140-113-dis-113)各列两处地点，第二处仅覆盖 4 月 18 日，不允许重复增加每周岗位、容量或人数。其余非当期讨论只查面板，未补独立起止日期。采用通常共同教学周作比较，不能推断实际周次、节假日和临时更改。

|2026 秋|讲授预约 / 通常教学分钟|讨论预约 / 通常教学分钟之和|讨论同时上课峰值|
|---|---:|---:|---:|
|101A|180 / 170|480 / 400|1|
|140|180 / 160|1,530 / 1,360|3|

讨论峰值只在所有周课同周发生且一节需要至少一个独立岗位的假设下，给出并发岗位的下界。未获知实际授课人数、助教分配、备课批改时间、个人周负荷或可用性。未推定重合等于实际同修人数。2026 秋的上课日逐班验证见[日期补表](berkeley_econ_dates.md)。

`historical_patterns()` 用 2023 春至 2026 春的 14 个讲授去重，保留 11 组课程与周时段，逐例列出来源、场地和学期。`lecture_rows()` 另按 `phase` 区分 14 个历史、2 个当期、2 个未来讲授。预约与通常教学均以分钟计。`progress_rows()` 只加入原对照以外的八期，避免重复报告当期。

```powershell
python -B -m university.census.faculty_detail.extension.berkeley_econ_history check
python -B -m university.census.faculty_detail.extension.berkeley_econ_history replay --slug 2024-spring-econ-140-001-lec-001
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_berkeley_econ_history.py
```

去掉 `--slug` 可串行复查新增网页。变动只报告差异，冻结选值不被覆盖。
