# 2026 年秋季伯克利工程课程登记与教学

截至 2026 年 12 月 26 日，按公开登记页核对 ENGIN 7 和 ELENG 64 各 15 个班号。两个主班各有 14 个关联班，每个关联班另取直页复核。30 个班号中有 28 个提供授课时段，2 个只供登记。公开样表从前版的 30 个扩展到 31 个匹配课号，共 32 个目标课号，余下 PHYSICS 12 未查实。选项中的开放课程槽继续单列。

## 先登记，后分组

[EE 64 秋季课程说明](https://www2.eecs.berkeley.edu/Courses/EE64/) 要求先修 MATH 54 或 PHYSICS 89。课程简介只列 MATH 54，秋季登记说明更具体。保留组在调整阶段释放，内部项目的许可名额不能作一般名额。登记须选主班 29725 和占位讨论 33400（999）、占位实验 33401（999L），三个登记上限各为 288，不能相加。之后由教学团队分配实际小班。[当期登记页](https://classes.berkeley.edu/content/2026-fall-eleng-64-001-lec-001) 关联的其他 8 个讨论、4 个实验才有公开教学时段。7 个讨论直页标有可带时间冲突登记，面板仅列面授。保留直页标记，不据此豁免出勤或认定其他班不得冲突。

[ENGIN 7 主班](https://classes.berkeley.edu/content/2026-fall-engin-7-001-lec-001) 上限 450，8 个讨论、6 个实验各与主班关联。没有查得逐个讨论与实验的唯一定向配套。按 [课程目录](https://undergraduate.catalog.berkeley.edu/courses/1066961)，MATH 52 可并修，已修 ENGIN 77 或 ENGIN W7 不能重复获学分。秋季目录标明每周讲授 2、讨论 1、实验 4、课外 5 小时。登记讲授时段为周二与周四各 90 分钟，保留与目录的差异。[EE 64 目录](https://undergraduate.catalog.berkeley.edu/courses/1063282/overview-aoYks) 标明相应学时为 3、1、3、5，关联的讨论时段为周一和周三各一小时。没有依据推定只上其中一天。

两门课各有一场期末，另有 ENGIN 7 的两场课外期中，分别在 9 月 29 日和 11 月 3 日 19:00–21:00。期中房间未知，期末 RSF Fieldhouse 未获考试座次或可用容量。只检查所列课程的公开安排。

## 表 45 选项 1 的条件比较

沿用[共同三门课](BERKELEY_JOINT_COURSES.md)的 3 个组合。假设每人固定参加一次所选讨论班和实验班的全部公示时段，按 3 × 8 × 4 枚举 96 组。将普通登记上限正数和课堂无重叠作为必要条件，剩 12 组。这里排除零限额仅是保守假设。真实教学分组可能不遵循登记上限。没有用期末、先修、转场及可用设备作可行性承诺。

| 局部条件 | 剩余 EE 64 实验班 | 同一实验班跨方案只计一次的限额和 |
| --- | --- | ---: |
| 允许沿用旧工位分区 | 29764、29766 | 48 |
| 假设 EE 105 同时段独占房间 | 29764 | 24 |

周五实验 29768 与 PHYSICS 137A、ENGIN 40 冲突，29769 与 ENGIN 40 讨论冲突。周三实验 29766 与 [EE 105 的 29197](https://www2.eecs.berkeley.edu/Scheduling/EE/schedule-f.html) 同列 Cory 125 的 11:30–14:30。另有 29768 和 30090 的周五 08:00–11:00 相同。当前层仅确认每周标签，尚未核定 EE 105 逐日安排。

[2026 年秋季实验分配表](https://esg.eecs.berkeley.edu/lab-assignment-fall-2026/) 将 EE 64、EE 105 同列于 125 Cory，并确认 EE 64 的早期编号 16B。[16B 设备说明](https://esg.eecs.berkeley.edu/wiki/ee-16b/) 列 33 至 53 号工位，包括 20 个学生工位和助教工位。[105 设备说明](https://esg.eecs.berkeley.edu/wiki/ee-105/) 列 1 至 12 号工位及教学人数 34。设备说明未标对应学期，人数也不能当作 2026 年班额。旧编号不交叠只支持研究“若仍分区”的情景。实际并用许可、每站可容人数、当期分组和占室许可仍未知。48 与 24 只约束给定情景中的已观察实验班，不能据此否定 288 人登记班。

28 个教学班次中 14 个有公开名义座数。Wheeler 300 取[教室库](https://classrooms.berkeley.edu/wheeler-300)的 49 座。29776、29790、29791 三个讨论的登记限额超过已匹配教室的名义座数，各自保留两个值。室内人数和豁免未知。

## 离线复核

```sh
python -B -m university.policies.berkeley_engineering
python -B -m pytest -q university/policies/test_berkeley_engineering.py
```

- `registration()` 返回全部登记班，`meetings()` 排除两个占位班。`enhanced()` 与前一批逐项核对 13 个 EE 64 班号的科目、时刻、房间和学分并补入登记信息，再加入 15 个 ENGIN 7 教学班，共 1,286 条会议记录。保留原先的院系资料和匿名教师键。
- `plans()` 延续 70 个样例选项。`attendance_candidates()` 穷举给定假设下的教学组合，`table45_candidates()` 保留发生冲突或零上限的候选供核查。`lab_sensitivity()` 只比较上述两个工位使用假设，`cory()` 和 `cory_overlaps()` 返回来源与同室证据。
- `finals()`、`midterms()` 仅输出本批次增量，`fixed_exams()` 合并前次已知考试。`berkeley-engineering.json` 只收录最小登记事实、原始公开链接、采集时刻和校验摘要，不保存人员姓名、名单、课堂材料或私人日历。
