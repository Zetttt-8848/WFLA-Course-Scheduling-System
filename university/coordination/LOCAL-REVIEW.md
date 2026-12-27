# 本地匿名名册核验与排课入口

这组命令适用于经授权、已在本地去标识化的 `campus-1` 数据。所有学生、教师和申请人都使用不含身份信息的随机代号。对照表单独保管，避免在仓库目录、公共附件或演示页面中保存学校原始文件、运行记录和逐人结果。自动检查会拒绝若干常见身份字段和联系方式，仍需数据提供方检查自由文本、极小群体及组合识别风险。

## 先在本机复现

在仓库根目录运行。示例使用两个目录课号共享 30 个实体讲堂座位的合成案例，共 34 人。为避免误覆盖，所有示例输出都需要新文件名。

~~~sh
python -m university.exchange template --sample linked --out output/private/anonymous.xlsx
python -m university.coordination.source_review --input output/private/anonymous.xlsx
python -m university.exchange convert output/private/anonymous.xlsx --out output/private/term.json
python -m university.coordination.local_routing new --input output/private/term.json --record output/private/first.json
python -m university.coordination.source_review --input output/private/anonymous.xlsx --record output/private/first.json
~~~

最后一条命令重新读取最初的工作簿，逐项校验文件、需求、预算与课程安排。常规控制台只打印汇总，不列出个人、专业、学校标识或私有路径。`--input` 同时支持交换工作簿和现成的匿名 JSON。校验工具自身没有上传或正式发布操作。

## 阅读分母和缺口

| 字段 | 可据此判断的内容 |
| --- | --- |
| `enrolled_count` | 提交方填报的在册人数，缺失时保持空值 |
| `covered_records` | 已去重的有需求记录与附原因的零需求记录之和 |
| `N` | 本次输入的需求人数，包含尚未提供完整请求的记录 |
| `unaccounted` | 在册人数减去已覆盖记录。缺失在册总数时无法计算 |
| `duplicates` | 逐项相同的重复记录，冲突的重复标识会被拒绝 |
| `zero_demand` | 明确给出无需求原因且符合条件的记录 |
| `incomplete` | 请求资料不完整或缺少请求且无合理零需求说明的记录 |
| `missing_group_fields` | 校区、学科、专业、年级中各自缺失的记录数，彼此可能重叠 |
| `missing_travel_pairs` | 未申报的有向楼宇转场，反方向数据无法填补 |
| `section_fields_not_stated` | 未说明占用、备课、批改、课外负担和未决班次的计数 |
| `without_availability_fields` | 未提供任一可用或不可用时段字段的教室和教师数 |
| `reviewed_schedule` | 传入结果后显示完整获配、硬违规、必需组件、首选、替代和群体缺口等汇总 |

资源字段缺失计数提醒人工复核。一个未申报的限制不能自动解释为零负担、零占用或任意可用。人员总数相符也不足以验证请求真实性、资格、教室库存、教师合同或覆盖范围。数据类别由来源申报。即使自报 `real_full`，本地工具始终返回 `formal_status="unverified"` 和 `pass_95=null`。正式验收另见[独立核验流程](../confirmation/README.md)。

## 已经分过班的学期

学期尚未开始且已有登记时，使用原始排课对象。其三个键是 `input_hash`、`open`、`assignments`。完整名册和全部需求须与原始输入一致。允许向原本没有任何安排的人分配剩余名额，原来已有的安排、时钟、教室、授课人和关班状态均保持不变。

~~~sh
python -m university.coordination.local_routing supplement --input output/private/term.json --before output/private/approved.json --record output/private/additions.json
python -m university.coordination.source_review --input output/private/anonymous.xlsx --before output/private/approved.json --record output/private/additions.json
~~~

`approved.json` 须由授权系统提供。缺少之前的分配记录时不得把该学期当作空白新学期重新发布。若已经开始授课，使用[应急重排](../campus/INCIDENTS.md)保留历史。需要检查授课资格和课时上限的必要条件时，可在同一目录运行下列本地工具。它仅给出上界，无法签发教师权限或产生排课结果。

~~~sh
python -m university.coordination.faculty_cut_cli --input output/private/term.json
~~~

更多说明见[交换表规范](../exchange/README.md)、[保护与差异命令](LOCAL-ROUTING.md)和[可迁移性边界](PORTABILITY.md)。合成回归实验只接受已登记的生成器案例，真实名册和这些结果文件不进入回归档案。
