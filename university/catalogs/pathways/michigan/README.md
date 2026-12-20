# Michigan LSA | Ann Arbor 本科经济学的六条示例路径

[经济系说明](https://lsa.umich.edu/econ/undergraduates/requirements-for-the-major-and-minor.html)和[两页样表](https://lsa.umich.edu/content/dam/econ-assets/Econdocs/SAMPLE%20PATHS%20THROUGH%20THE%20MAJOR%201.pdf)给出多种完成专业的策略。未标适用入学年份。本表只描述经济学方向涉及的课和选修位置，未列通识、全学期负荷、实际选课人数或班次。

|样表位置|path_id|适用或选课特点|
|---|---|---|
|第 1 页左|basic|基础统计计量序列|
|第 1 页中|intermediate|中级序列，第二年 ECON 451 与 452|
|第 1 页右|advanced|高级序列，含 ECON 453、454，开设频率可能较低|
|第 2 页左|junior_semester_abroad|三年级冬学期交换，四年级秋季两门 4E|
|第 2 页中|junior_year_abroad|三年级全年交换，秋季 3E* 需出国前取得转学分批准|
|第 2 页右|late_start_or_junior_transfer|较晚开始或三年级转入，第一年两季留白|

只有首页三条有明确的 basic、intermediate、advanced 标签。原表提示基础和中级统计计量序列每年都有，不保证每门课每学期都开设。未用课程级别推断学生年级。六条路径均按印出的 1–4 年级和 Fall、Winter 两列保留，共 48 格。45 次具体课号引用涉及 14 门，另有 30 个选修位置，3E 为 300 级经济学选修，4E 特指强制先修 ECON 401 的 400 级选修。重复槽位保留。没有样表在四个年级都给出具体课号。

## 年版与学分

* [LSA 2025–26 Bulletin](https://lsa.umich.edu/content/dam/lsa-site-assets/documents/saa-documents/course-bulletin/LSA-Bulletin-2025-26.pdf)第 682、684–685、734–735、805 页可核 12 门的常规标称学分，覆盖 45 次中的 43 次。均为 4 学分，ECON 101 和 102 的半学期形式各 3 学分。ECON 453、454 未核实，值为 null。选修槽位没有推算学分。重修、先修、已修课程导致的学分减少或不授分须另核。
* 年刊第 285–288 页的 Winter 2026 规则与[学院 Winter 2027 规则](https://lsa.umich.edu/lsa/academics/majors-minors/economics-major.html)分开复核。共同部分要求专业至少 30 学分，选修至少 15，含 9 个要求 ECON 401 或 402 的 400 级学分，其中至少 4 个在 Ann Arbor 修读。样表的 4E 更窄。荣誉通道对 ECON 497 的计量和 ECON 495 的表述另列。规则未穷举替代与审批。学分与门槛分别连接到出处，不能将未标年样表当成任一版完整学位审计。
* [结构化资料](plans.json)逐项给出访问日、证据范围、学分页码和公开 URL。PDF 按原响应散列固定，两个 HTML 为人工核读，无本地响应散列。样表用原 PDF 坐标和列头、年级双重定位，按原页面逐格复核。未保留人员或原文资料。

## 用于同季组合对照

```python
from university.catalogs.pathways.michigan.records import load_paths, term_options
from university.policies import load_profiles

calendar = load_profiles()["umich.edu"]
assert calendar["term"] == "2026-fall"
source = load_paths()
# 用空集演示尚未提供班次时的返回值。接入实际资料时只传同校同季的完整课号集合。
for option in term_options(1, "fall", available_codes=set()):
    print(option["path_id"], option["items"], option["not_observed"])
```

同一 path_id 串联八格，不能把不同路径同一学期的课程相加。按年级和季节提取时，课程原序、重复槽位、空白或交换状态均保留。只匹配完整课号。未传 available_codes 时，available、not_observed 都为 null。传入后，未匹配仅表示该输入未观测到，匹配不保证组件齐备、可注册、时间无冲突或满足校区限制。与 2026 秋历连接只是对照情景。

```sh
python -B -m university.catalogs.pathways.michigan.records
python -B -m unittest university.catalogs.pathways.michigan.test_michigan
python -B -m university.catalogs.pathways.michigan.records --fetch --out tmp/catalogs/michigan-review.json
```

前两项只依赖标准库。第三项需 PyMuPDF，原版 PDF 可用时可重提坐标并复核学分。另两项人工来源若更新，须另发版本。默认输出只核验冻结快照，重提时使用新文件名。
