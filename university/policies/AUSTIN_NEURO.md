# UT Austin · Neuroscience + CS 首秋条件核验 P86

[2026–28 样表](https://cns.utexas.edu/sites/default/files/uploads/degree-plans/ut-bs-computer-science-neuro-4-yr-plan-26-28-catalog.pdf)列出第一年秋 6 个推荐项、17 学分。[P84](AUSTIN_CNS.md)保留各项的可选代码。本批独立核对 [P82](AUSTIN_PRINT.md) 同一 [2 月打印版](https://registrar.utexas.edu/schedules/269/print) 703 个班号的备注、1,158 个同时应参加的时段。2026-12-26 核对官方规则。仅供这个首学年的条件分析，不能套到在读生、其他校区或实时登记。

| 项目 | 印刷号数 | 先共修及额外限制 |
|---|---:|---|
| C S 312 | 12 | 已修 M 408C/K/N 至少 C-，或同期正式注册其中之一 |
| M 408C / M 408N | 33 / 6 | M 408N 限 CNS。两者均有分班要求 |
| CH 301 | 25 | 16 个号另列 Texas Interdisciplinary Plan 和 Discovery Scholars，按单独的获准资格标志处理 |
| CH 104M | 150 | 已修 CH 301/301C/301H 至少 C-，或同期注册其中之一。另核[逐周交替教室](AUSTIN_ROTATION.md) |
| BIO 311C | 90 | 已获 CH 301/301C/301H 学分或同期注册其中之一。8 个号另限 Texas Interdisciplinary Plan |
| UGS 302 / 303 | 76 / 311 | 两门只能计一门学分。印刷版均限在 UT 的第一年，10 个号另有限制 |

- [学院数学评估](https://cns.utexas.edu/info-admitted-students/college-readiness/math-assessment)要求 CNS 新生参加 UTMA，微积分分班线 70，每年 5 月 1 日重置，最多两次且至少相隔 24 小时。暂能登记不代表可保留。[当季院系说明](https://registrar.utexas.edu/schedules/269/regrulesbydept)另列 M 305G 至少 B- 的替代依据，仅无等级学分不够。两条依据不完全一致，满足 M 305G 但无有效达线 UTMA 的新生保留人工判断。
- [化学准备要求](https://cns.utexas.edu/info-admitted-students/college-readiness/chemistry-assessment)规定所有 CH 301 拟选者须完成评估，依结果直接通过或完成全部 10 个指定模块。未发布的合格分数不臆造。院系另提示 CH 301/104M 可能有待通知测验和期中考。BIO 311C 的先修在首周核验，未能证明者有退课风险。
- [计算机系说明](https://www.cs.utexas.edu/undergraduate/degrees-and-programs/courses)不允许已修 C S 314/314H 后再获 C S 312 学分，院系规则另限制重复修读。申请先修和已获学分重复属于不同检查。`DEPENDENCIES` 中的课程是先修可满足项，不能据此把 CH 301C 或 M 408K 等当成样表同等选项。
- [Signature Course 登记条件](https://undergraduates.utexas.edu/academics/signature-courses/register-signature-course)依据来校后的长学期数，不可从已获学分直接推算。一般第一年转学生也可按开放状态选课，67380 另限第一年转学生，67850 限 UTNY Pathways，67955/67960 限 TIP Scholars，68365 至 68390 每隔 5 的 6 个号限 CNS 特定荣誉项目。对无特殊授权的在读生，院系另有 UGS 303 开放席位安排，不适用本批首年模型。关闭班号不追加、不设候补，保留席还需获准。另有按指示参加大学讲座或表演的可能，未提供每号的逐日指派。

## 可以复核的结果

12 个号至少一个时段缺房间。51725 在打印版 p.268 的 BIO 311C 两个周三时段自冲突，须隔离核查。另有 34 个号要求专项资格。若只给出 CNS 普通大一、UTMA 70、化学已达标、未给专项资格、无已得学分且按样表共同选课，668 个号通过这部分筛查，34 个待查、1 个有印刷自冲突。此数字不检查教室、实时开放、同学竞争或考试可行性，不能当成可选人数或 K/N。后续大纲修订应建立独立版本，不覆盖本基线。

```python
from university.policies import austin, austin_neuro as study

rows = study.sections(austin.sections("local-austin.jsonl"))
taking = ["C S 312", "M 408C", "CH 301", "CH 104M", "BIO 311C", "UGS 303"]
example = next(r for r in rows if r["course"] == "C S 312")
verdict = study.screen(example, taking=taking, flags=dict(cns=True, ut_first_year=True),
                       current_utma=70, chemistry="passed")
assert verdict["status"] == "conditional_clear" and verdict["eligibility"] is None
```

`screen` 接受一个假设方案中已选择的课号集合，不能把所有备选同时传入。未传 `prior` 表示这个情景无已获学分。资格布尔标志省略为未知，显式为假则不满足。`missing_locations`、`internal_overlap` 都保留原信息，不额外假定替代时间或资源。

```sh
python -m university.policies.austin_neuro --pdf fall2026.pdf --projection local-austin.jsonl
python -m pytest -q university/policies/test_austin_neuro.py
```

按 [P82](AUSTIN_PRINT.md) 的方式原地核验，未传参数只显示冻结统计。设置 `WFLA_AUSTIN_PRINT` 后测试再跑全量首秋核对。
