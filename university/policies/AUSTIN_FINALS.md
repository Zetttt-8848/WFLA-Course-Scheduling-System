# P92 · UT Austin 2026 秋期末时段

2026-12-26 核对[注册处当期总表](https://registrar.utexas.edu/schedules/269/finals)及 [P87](AUSTIN_HB.md) 链出的校方课程大纲。本模块将默认时段、院系统考可能窗口、具体考表和证据矛盾分开，均按奥斯汀当地日期。

## 直接可用的数据

- `templates()` 提供白天 17 个、晚间 5 个默认映射，另有无固定上课时间的两种选择和 12 个三小时统考窗口。常规考试为两小时。`default_window("TR","13:15",allow_nearest=True)` 在用户指定周二四系列时按学校等距取较晚规则选 14:00；不推断一门非标准课程所属系列，不越过最早或最晚起点外推。
- `finals()` 按当期大纲给出 14 组有完整日期及起止的考试，覆盖 48 个注册号。每条附公开链接、页码和名单。9 组 M 408C、1 组 M 408N、3 组 BIO 311C 的 38 个号与印刷首组件对应的默认表相符。10 个 [CS 312](AUSTIN_CS312.md) 号的课程考试统一写明为 12 月 10 日 09–11 时，均异于默认表。保留有据的时段，未确认学校是否按正式统考处理，不能自行推断三小时占用或补考权利。
- `unresolved()` 另保留 30 个局部例证。M 408N 的 4 个号在两份文件中将 12 月 12 日写成周五，当日实为周六。其余例证缺起止或只给暂定日期。CH 301 部分班只列期末自选重考，如 [52370 的文件](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17370633/)第 2 页。无固定考试记录不表示考期可任意另用。不能依默认表填满未核部分。
- 若类型已核实，`conflict_policy` 返回适用流程。常规与统考相撞时保留常规场，统考另用补考。两场统考冲突可用其中一场的指定补考。常规考试冲突须确认偏离默认表的一方，并由其授课方另行安排。单日超过三场可申请改日。任何处理都不能由代码径行批准。

## 复现

```python
from university.policies import austin, austin_hb, austin_finals as exams
result = list(exams.compare(austin.sections("ut82-fall.jsonl"), austin_hb.sections("ut87-hb.jsonl")))
check = exams.review(["58460", "51655", "58775"])
```

该例仅演示给定注册号中的 12 月 11 日 13–15 时交集及一个未核号。未断言平时课表可行。`review` 在同一考试组内去重，不将同一时刻自动解释成共享房间。若处于完整选课流程，必须另验平时授课、资格、组件、主课/讨论、组号和正式补考信息。`compare` 以印刷首组件为模板比对依据，不改写冻结快照。更新可能持续到考周。学校逐班查考页面此次未取得有效结果，未进入个人课表系统。

设置 `WFLA_AUSTIN_PRINT` 与 `WFLA_AUSTIN_HB` 后运行 `python -m pytest -q university/policies/test_austin_finals.py` 检查快照、边界、课程考表和未决记录。
