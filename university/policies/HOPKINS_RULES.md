# Johns Hopkins · KSAS 时段与高峰分布

2026-12-26 按 [KSAS 系主任手册 2026 年 3 月版第 54–55 页](https://sites.krieger.jhu.edu/faculty-affairs/files/2026/04/KSAS-Chairs-Handbook-March-2026_REM.pdf#page=54)复核。[注册处排课时间线](https://studentaffairs.jhu.edu/registrar/faculty-staff/classroom-reservation-2/)也在院系复核阶段检查 60% 高峰额度，并要求及时安排席位保留。教学空间和开课日期应另核。以下规则不直接套用于其他学院。

## 可执行核查

1. `slot` 比较现有 22 个常见模板。早课每周四至五次时，周二、四的晨间安排要从 09:00 或 10:30 开始且不跨格。拆成日别后可交给 `nested_morning` 检查。每周一次 150 分钟的研讨课、实验、小班另核下午时段，实验和小班还可用 08:00–09:00。部分大型课的小班有例外。手册对 13:30 后及 18:00 后另有说明，恰在边界不预设许可。普通教室 08:00–23:00 的管理时段与允许的教学起点分开检查。
2. `prime_membership` 处理[第 55 页分布要求](https://sites.krieger.jhu.edu/faculty-affairs/files/2026/04/KSAS-Chairs-Handbook-March-2026_REM.pdf#page=55)。系级高峰期为 10:00–14:30，占比至多 60%。本科课使用院系自管教室也受约束。研究生课一般另有排课例外，但白天用通用教室仍须符合起点要求。计算 60% 时剔除使用院系自管空间的研究生课程，以及有证据确认与指导办公室合作安排的大型课。不能只凭大班额或科目名称免除。晚 6 点后的例外由调用方明确传入。
3. `department_bounds` 接受同系、同季、经核定的课程计数键，各有“是否纳入”“是否高峰”两个可未知的判断。分别取所有独立解释下非空分母的最低和最高分数。用整数不等式 `5 × 高峰数 ≤ 3 × 计入数` 比较。缺少完整分母时保留 `insufficient_scope`。若不同键的未知项其实关联，独立变动给出的范围可能偏宽。该方法不会把同一门课的组件、不同学科标签或多个时刻当成多个计数键。
4. 对每周两讲加另一天小班，手册建议按周一三五组织。同一讲课的关联小班在同一小时不得多于 10 个。`associated_sections` 输入一个明确讲课键、实际关联小班键、日期、起止时间和关联证据标志。在同一天按精确开始时刻与整点小时两种方式分别去重。只在后者超 10 时请求复核。没有核实联选关系时不判违规；实际教学日期未给时列入缺口。例外、调课和正式判定还应由校方确认。

## 本科观察的边界

[两层公开检索](HOPKINS.md)中，取已排除明确取消的 KSAS / Homewood Campus 周时刻完整键 1,112 个，636 个课号，1,398 个时段。612 个时段与现有 22 个模板完全匹配。其他记录含晚课、研讨课、实验、小班、不同周期及不在示例中的模式。不能由未匹配推出违规。

| 仅对时刻做敏感性核对 | 时段行数 |
|---|---:|
| 全时段在 10:00–14:30 内 | 565 |
| 起点在该半开区间内 | 840 |
| 与该区间有正长度的交叠 | 912 |

347 行随边界解释而归类不同。正式规则中的分母为院系课程口径。本次未取得足以核定分母的研究生课程、院系控制教室、共同安排的大型课或全部豁免，不能用上表计算正式合规比例。

```python
from university.policies import hopkins_rules as h
# 假设 5 个独立课程计数键，3 个属于高峰
units = [(str(i), True, i < 3) for i in range(5)]
assert h.department_bounds(units,scope_complete=True)["status"] == "at_or_below_for_all_variants"
assert h.slot("TR","13:30","14:45","Lecture")["prime_consensus"] is None
```

`python -m university.policies.hopkins_rules` 可读取[离线汇总](hopkins-rule-audit.json)。按原流程在本地复建两层检索后，附加 `--folder 本地目录` 可复算。`--output 新文件.json` 保存不同版本。`python -m pytest university/policies/test_hopkins_rules.py -q` 将三键各类未知取值的分数上下界与穷举逐项比较，并测试十班上限、不同日期与边界。
