# Johns Hopkins · 2026 秋 Krieger 新生课程与写作保留班

2026-12-26 核查[本科学位要求 2026–27 年版](https://e-catalogue.jhu.edu/ksas-wse/undergraduate-policies/academic-policies/requirements-bachelors-degree/)、[写作项目目录](https://e-catalogue.jhu.edu/course-descriptions/as-university-writing-program/)和 [Krieger 新生基础课程说明](https://krieger.jhu.edu/academics/first-year-foundation/)。以下只讨论 KSAS。在 [Whiting 工程学院](https://engineering.jhu.edu/ug-academic/academic-affairs/academic-offerings/)另有设计型或讨论型研讨课。没有依据把两院一律并为同一个需求池。

- KSAS 新生第一年秋季要修研讨课 AS.001.xxx。第一年内还要修 AS.004.101 并以字母评分取得至少 C−。不把写作课程限定到每个新生的秋季。不达标时下一学年秋季重修，离校后复学的时间另算。
- 转入 KSAS 的学生首个秋季也需完成这门写作课，校方允许申请转入课程替代审核。不用写作课代替转学生的研讨要求。较旧版本曾使用建议措辞，当前以 2026–27 学年版本为准。
- 以[本科低阶第 1 页](https://courses.jhu.edu/?levels=Lower+Level+Undergraduate&terms=Fall+2026)起连续五页为检索分母。AS.001 共 87 个课号各一班，均为 3 学分、Homewood。86 项上限 12，另 1 项为 10，合计 1,042 个名义位置。没有把学院介绍里的典型规模套给每个班。
- 单独查看 [第 3 页](https://courses.jhu.edu/?page=3&levels=Lower+Level+Undergraduate&terms=Fall+2026)、[第 4 页](https://courses.jhu.edu/?page=4&levels=Lower+Level+Undergraduate&terms=Fall+2026)和[第 5 页](https://courses.jhu.edu/?page=5&levels=Lower+Level+Undergraduate&terms=Fall+2026)的 Special Notes 与 Enrollment Limit。AS.004.101 第 01–08、10 班面向升入二至四年级者及新转学生，9 班名义容量 108。第 09、11–36 班留给一年级，27 班名义容量 324。**第 09 和第 10 班不可按班号顺序划界。** 校内分组的具体配额、释放日期、谁能报名和实际余位均未确认。仅有 reserved 字样的其他课程不使用本分组。
- 可选的同秋学期情景把 87 个研讨班与 27 个一年级写作班逐对比较。用实际周时段和[校历投影](HOPKINS.md)的候选日期，全部组件均计入。共 2,349 对，其中 310 对时刻相交，2,039 对没有查出时间交集。每个班至少有一个时刻相容的另一类候选。没有计入实际人数、教学资格、走楼时间和其他课程，因此这些数量不能用作配班成功人数。

```python
from university.policies import hopkins, hopkins_foundation as h
cards = h.annotations()  # (course, section) 对应群体
rows = list(hopkins.sections("tmp/policies/jhu-review"))
assert h.audit(rows) == h.summary()
assert len(list(h.offerings(rows))) == 123
pairs = list(h.possible_pairs(rows))
```

`python -m university.policies.hopkins_foundation` 查看[冻结统计](hopkins-foundation.json)。按[本科检索说明](HOPKINS.md)设置 `WFLA_JHU_OBSERVATIONS` 后运行 `python -m pytest university/policies/test_hopkins_foundation.py -q` 追加本地数据核对。原始采集器只保存有无关键词，不留备注文字。若校方改版或改变班号，仍需按上述三页复核保留群体。
