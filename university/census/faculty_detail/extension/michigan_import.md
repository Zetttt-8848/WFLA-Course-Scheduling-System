# 2026 秋季 Michigan 公开汇总导入

[校方数据与复核过程](umich_enrollment.md)涵盖三年。本模块仅读取[核定数据](umich_enrollment.json)的 FA 2026。四个字段依序是 level、academic_unit、study_field、count。每条是对应组合的注册人数。保留未申报、未分类等原始领域名，去掉所有 All 校验行，绝不把领域名称推定为年级。

~~~python
from university.census.faculty_detail.extension.michigan_import import rows, verify, audit

observed = rows()
assert verify(observed)
summary = audit(observed)
~~~

- rows() 返回不可变元组，按 Freshman、Sophomore、Junior、Senior 四个原表大写标签顺序，再按单位与领域原字符串排序。385 行、15 单位、133 领域名称、136 单位与领域组合。四级合计 36,606。
- audit(records) 重新独立读取原始汇总，逐格核对，返回四级人数和排除项。另有 NCFD 339、MASTER 8,920、DOCTORATE 5,578、GRAD-PROFESSIONAL 2,738，核对全校总量 54,181。没有把这些类别分摊到四级。
- verify(records) 可接收任意顺序的四元素元组或列表。通过返回 True，重复、缺失、添加、错置、改值或使用合计行均抛出 ValueError。按排序后的 JSON（UTF-8、紧凑分隔、非 ASCII 不转义）复核冻结摘要。校方源更新后应单独生成新版本。
- 命令 `python -B -m university.census.faculty_detail.extension.michigan_import` 只输出摘要，加 `--json` 同时输出字段与校验后的数组。源表重放仍使用 `python -B -m university.census.faculty_detail.extension.umich_enrollment replay`。

此接口可约束仿真的四级分类人数。未观测课程组合、学生身份、可用教室或教师。相同边际下产生的任何个人课程请求、年限、转学或联合专业分配均须作为合成假设单列。导入不会重复登记进度。
