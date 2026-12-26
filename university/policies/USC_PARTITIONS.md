# USC · 2026 秋季分区课表证据

2026-12-26 依[面板方法](USC_DIALOGS.md)逐一核对 67 个独立班号。[生物科学](https://classes.usc.edu/term/20263/catalogue/program/BISC/school/DRNS)、[人体生物](https://classes.usc.edu/term/20263/catalogue/program/HBIO/school/DRNS)、[生医工程](https://classes.usc.edu/term/20263/catalogue/program/BME/school/ENGV)、[电子工程](https://classes.usc.edu/term/20263/catalogue/program/EE/school/ENGV)、[物理](https://classes.usc.edu/term/20263/catalogue/program/PHYS/school/DRNS)和[计算机](https://classes.usc.edu/term/20263/catalogue/program/CSCI/school/ENGV)的以下各课均有周时刻。各面板 9 个日期字段与[注册处 session 表](https://arr.usc.edu/wp-content/uploads/schedule-of-classes-session-codes_fall.pdf#page=1)匹配。均于 8 月 24 日至 12 月 4 日授课，面板 syllabus 栏均显示获取失败。原班号、时刻和分母取自 12 月 20 日的[学期结束后快照](USC_CAMPUS.md)。

## 先分 session，再查组件

001 对应 General UPC，014 对应 Viterbi DEN。即使有相同教学日期和周时刻，不能把 014 的数值直接并入 001。[当期 EE 课表](https://classes.usc.edu/term/20263/catalogue/program/EE/school/ENGV)要求校外课程另有 DEN 登记。[现有申请说明](https://viterbigrad.usc.edu/den-petition/)已切换到 2027 春，不能回推秋季申请资格或截止日。下表各数字均为同种组件表列分母的和，不能横向相加。授课空位、授权、本人条件、教室和教学资源共享均未知。

| 批次 | 课号 | session | 班号 | 讲课 | 讨论 | 实验 | Quiz |
|---|---|---|---:|---:|---:|---:|---:|
| biomedical | BISC 320 | 001 | 14 | 528 | | 240 | |
| | HBIO 301 | 001 | 8 | 112 | | 112 | |
| | EE 348 | 001 | 1 | Lecture/Lab 45 | | | |
| | EE 354 | 001 | 5 | 40 | | 54 | 72 |
| | BME 413 | 001 | 3 | 70 | 65 | | |
| | BME 445A | 001 | 4 | 70 | | 64 | |
| extras | PHYS 152 | 001 | 18 | 383 | 379 | 359 | |
| | CSCI 467 | 001 | 2 | 70 | 70 | | |
| | EE 451 | 001 | 2 | 62 | | 62 | |
| | EE 457 | 001 | 5 | 145 | 187 | | 200 |
| | EE 457 | 014 | 3 | 20 | 20 | | 20 |
| | EE 460 | 001 | 2 | 30 | 30 | | |

- EE 457 同号另列 CSCI 457，EE 451 同号另列 CSCI 452，10 个重复编号只计一次。EE 457 的 31305、31285、31336 均为 014。若按同一 session、每种组件择一做敏感性对照，001 有 4 个组合，014 有 1 个，另有 13 个跨 session 的形式组合未加入。未证明任何组合注册获准，亦未证明学校禁止所有跨 session 选择。
- EE 354 的 31111 仅确认周五 17:00–19:50 的预留。EE 457 的 31337 和 31336 仅确认周四 18:00–21:00 预留。未取得具体测验日。不能作为每周必参加的专注负荷。[期末特例](https://arr.usc.edu/final-exam-schedule/)另列 PHYS 152 于 12 月 11 日 08:00–10:00、EE 457 于 12 月 12 日 16:30–18:30、BISC 320 于 12 月 14 日 16:30–18:30。此为课号级时间提醒，未核 DEN 的单独考试规则。
- PHYS 152 的讲课、讨论、实验任意搭配共有 42 种，其中 7 种本身即撞课。按[逐日冲突核对](USC_PRESSURE.md)相同假设，BME 413 与 EE 348 的两个组合都撞课，BME 445A 与 HBIO 301 的 21 个组合也都撞课。如同时需要 BISC 320 和 EE 354，再选 BME 413 或 EE 348，即使不计 Quiz，分别 144 和 72 个组合都交叠。三课中 BISC 320 的 11 点讲课撞 EE 354，12 点讲课撞另外一门。此处仅论公开组件和时刻，不暗示课程必修或有真实学生请求。

## 使用

```python
from university.policies import usc_dialogs, usc_partitions as p, usc_witnesses as w
panels = list(p.observations("extras"))
rows = list(usc_dialogs.meetings("biomedical"))
choices = list(p.within_session("extras", "EE 457"))
checks = list(w.inspect(["PHYS 152"], batches=("extras",)))
```

`usc_partitions.groups` 的 `label_ceiling` 在每种标签选一的假设下取分母和的最小值，尚未扣除冲突与准入限制。`usc_dialogs.meetings` 仅为 001 投影教学日，014 留空。`usc_partitions.progress_rows()` 使用本次实际日期，沿用旧版进度模板的接口仍显示首版日期。可分别用 `biomedical`、`extras` 两个批次名复采，须遵守[原操作限制](USC_DIALOGS.md)。

```text
python -m university.policies.usc_partitions
python -m pytest university/policies/test_usc_partitions.py -q
```
