# Emory NBB 秋季分班与同课异号核对

2026-12-20 复核[神经科学与行为生物学本科项目 2026 秋课表](https://nbb.emory.edu/documents/current-courses/2026-fall-3.16.26.pdf)。第一页标 3 月 16 日，第二页标 3 月 13 日。只覆盖这两页的课程，开学后更改和实际注册情况未知。[机器可读摘录](emory-fall.json)逐行保留页、纵向位置、该页日期、班号、周时刻和异常标志。未收录人名或课程介绍。

| 口径 | 核验结果 |
|---|---|
| 57 行，34 个课号 | NBB 499R 两个班别均因选修学分认定条件不同而重列。两学期计两门 NBB 选修，一学期只计学院学分。相同班号与时刻各合并一次，剩 55 个课程内班号 |
| 47 个钟点可用的班号 | 另有 4 个 TBD。NBB 495A、495BW、499R 的 2 班没有明确星期，未继承上一行。NBB 190 的 1 班原文为 10–11:15pm，按字面记录并排除出自动比较，等待核对 |
| 4 组明确互注的异号课 | 317 的 NBB、PSYC 与 ANT 三个课号同一钟点，另有 NBB 与 WGS 318、BIOL 与 PSYC 320、PSYC 与 LING 309。保留各代码，不相加为独立席位 |
| 2 组缩写不一致 | NBB 370 第 2 和 3 班分别写 BIO 385、PSY 324。第二页 BIOL 385、PSYC 324 与之时间一致且回注 NBB 370。标明待核对，不强并班 |

[项目要求](https://nbb.emory.edu/academics/nbb-major-requirements.html)给出建议年级和课程季节。201 与 401W 秋季开设。201 与 302 在秋表都只有一个班，都在周二和周四 13:00–14:15。建议年级分别为二、三年级，不能把这处时间重叠直接当作学生受阻。[核心课程详情](https://nbb.emory.edu/academics/core-courses.html)另有 201 的 BIOL 141 同修、301 的 BIOL 141 和 142 及两学期化学前提、302 的推荐先修、401W 允许教师许可的例外。先修说明与建议年级分开处理。

班级页的 OPUS 为查询提示。无教室、逐班容量、可用报名人数、报名资格或共同席位池核验。周时刻不能替代逐日开课记录。提取时仅依据 PDF 表头坐标和课程代码列续行，同修、异号和学分认定经人工核对。若校方改版需重新核验这些关系。

```bash
python -m university.policies.emory
python -m pytest university/policies/test_emory.py -q
# 可选公开来源复采，需 requests 与 PyMuPDF，指定不存在的新文件
python -m university.policies.emory_source tmp/policies/emory-recheck.json
```

`meetings()` 返回 55 行。若只需可用钟点，筛选 `clock_usable`。另可调用 `core_rules()`、`core_overlaps()` 和 `progress_rows()`。
