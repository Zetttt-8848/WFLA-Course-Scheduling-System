# Berkeley 秋季先修与并修核对

2026-12-26 UTC，仅使用公开规则和假设的课程代码，不含学生资料。按 [P63](BERKELEY_CATALOG.md) 课号整理 90 个有资格、基础、并修或学分限制的课程。87 个在 [P62](BERKELEY_STAFF.md) 中有时段，覆盖 716 个 CCN。74 门含可直接列举的前课号，共 33 组多选项，14 门另有修后不授学分的单向规则。未收录的课不等于没有条件。

```python
from university.policies import berkeley_requirements as req

rules = {r["course"]: r for r in req.rules()}
example = req.screen("ELENG 66", prior=["PHYSICS 89"], grades={"PHYSICS 89": "C-"})
print(example["prior_code_gaps"], example["term_prior_code_gaps"])
print(example["grade_signal"], example["eligibility_verified"])
```

这里采用假设的本科修课背景。场景中课程页只列 MATH 54，而当期指引接受 PHYSICS 89。示例的成绩满足该项门槛，整体资格仍为空。`prior` 表示假设已修，`same_term` 表示同学期计划，`grades` 只接受已修标签的字母成绩。不要传入姓名、学号或个人档案。`rules()` 中 `references` 为逐课核对来源，`term_source` 和 `term_conditions` 复用 [P54 当期规则](BERKELEY_ENROLLMENT.md)。

| 返回字段 | 用法 |
|---|---|
| `prior_all` 与 `prior_code_gaps` | 外层各组都检查，组内命中一个字面课号即可。未命中列在结果中，等效基础、正式审批和经验替代仍要看 `review`。空组结果只表示未发现字面缺口。 |
| `term_prior_code_gaps` | 当期另有明确前课号时独立比对。空列表表示已覆盖，`None` 表示本项无独立比较。 |
| `suggested_concurrent`、`recommended` | 建议或参考背景，不能直接写成必要条件。`term_concurrent_gaps` 另核当期明示的并修组。 |
| `concurrent_instead`、`residual_code_gaps` | 只放行明文的同修例外。例如 COMPSCI 186 的 COMPSCI 47C 只对转学生有该项标注。 |
| `prior_credit_flags` | 完成既往课程后可能无法再获学分，按方向计算，不反推双向禁选。 |
| `companion` | EECS 151 等课程的配套课号候选。意向选课、登记候补和已确认实验名额不同。 |

[EECS 院系选课说明](https://eecs.berkeley.edu/resources/undergrads/faqs/getting-into-ee-classes/) 明确区分通常建议、教师核查和系统强制。正式先修的一般字母成绩门槛为 C−，ELENG 64 和 66 对校内本科生有明确的 MATH 54 或 PHYSICS 89 登记条件。代码只在这两门应用这个成绩门槛。对于 EECS 183 则检查独立列出的 A−，并保留 CS 182 与 COMPSCI C182 的异名。COMPSCI 180 有教师核查的并修选项，COMPSCI 186 则有 2026 秋季不再强制先修的单独说明。ELENG 113 的普通说明列 108，当期另列 105 或 108。EECS 149 的目录重复 66，院系页列 64、66，保留差异。

`program_context()` 只记录两个专业的局部要求。[经济学专业](https://econ.berkeley.edu/undergraduate/program/major-requirements) 的统计类可选课与 ECON 140 课程目录列出的先修并不完全相同。ECON C181 和 UGBA 118 不可重复计学分。[EECS 低年级要求](https://eecs.berkeley.edu/resources/undergrads/eecs-2/degree-reqs-lowerdiv-2/) 中的考试替代与旧课程名仅作专业背景。未将其自动推广到其他专业、逐班登记或免修资格。COMPSCI 61A 列旧号 MATH 1A，MATH 55 目录将它说明为现 51 的旧号，默认保留字面差异供复核。

离线可执行 `python -B -m university.policies.berkeley_requirements` 与 `python -B -m pytest -q university/policies/test_berkeley_requirements.py`。成绩转换、学期阶段、注册保留名额、课程冲突和审批都需要独立处理。
