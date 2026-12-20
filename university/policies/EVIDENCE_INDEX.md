# 秋季公开课表证据索引

本页对应 2026-12-20 的首版索引，覆盖截至 Northwestern 六学院快照的材料。可离线重建 [evidence_index.json](evidence_index.json)。41 校各有一组经核实的局部时段示例，共 104 段。14 校另有 21 组院系或批量资料。其他 27 校在此版本仅保留局部样例。1,884 条时段模板、教室名册、注册冲突规定和通勤建议另行计数，不能转成额外开课记录。

## 快速筛选

```bash
python -m university.policies.evidence_index --check
python -m university.policies.evidence_index --xlsx output/research/offering-index.xlsx
python -m university.policies.evidence_index --has ug_dated --csv output/research/dated.csv
python -m university.policies.evidence_index --school rice.edu --extent case
python -m university.policies.evidence_index --has dated_limit --has room_reference
python -m pytest university/policies/test_evidence_index.py -q
```

第一条命令重新读取本地证据并与首版对照，不联网或运行优化器。`--snapshot` 后接新路径可另存重建版本。工作簿“条件筛选”页按来源列出范围、样本单位、指标、来源链接与局限。“本校资料”和“局部示例”另列入选学校的背景。仅对有对应登记的学校导出“局部仿真”。CSV 只导出来源分表。

`--extent` 可取 `example` 单项或局部示例、`legacy` 旧版时段子样本、`department` 院系表、`division` 学院表、`broad` 跨学科公开表、`case` 有额外证据的案例。范围标记不能证明全覆盖。跨版本或跨来源存在重合，禁止跨表相加。每组提供一个核查入口，逐班原始出处请按 `guide` 访问收录模块。

## 可用字段与缺口

下面是满足条件的学校数。部分学校仅有很小的样本，不能把这些比例理解为学校整体达标率。空值表示尚未核验或本来源不提供此指标。零表示该组查询未发现对应证据。

| 筛选键 | 校数 | 适用边界 |
|---|---:|---|
| timed | 41 | 至少一条有星期及起止钟点的公开记录，含示例 |
| dated | 4 | 同一时间行有首末日期，不借用校历补齐 |
| ug_timed | 11 | 批量或院系资料具备明确本科关联依据。各校分别采用课程目录、课程编号规则、受众或学时字段 |
| ug_dated | 4 | 有本科关联、钟点和首末日期，涉及 Berkeley、Cornell、Illinois、Rice |
| room_reference | 7 | 时间行可匹配名义室容。没有核实当季开放或实际占用 |
| class_limit | 4 | 按班号统计公开分母、历史上限或当季计划值，含 UCSD 未公布钟点的计划值 |
| dated_limit | 2 | 同一时间行有日期与班次限额 |
| joint_clock_room_limit | 1 | 二者再匹配教室容量，仅 Berkeley 的五条早期索引能在当前资料中这样交叉查验 |
| links | 7 | 有联选、跨列、共享、分班或连续修读的明文证据。具体类型看对应字段，不能直接转成同一类约束 |
| reservations | 4 | 有预留群体、优先或预先分配说明，不能代表席位可用 |

`records` 按 `unit` 计原表行、班号或示例。时间字段按解析出来的周内时段记录计，可能一班多段。Northwestern 明确的 18 条期中考试已剔除，未确定性质的多段仍需核实。历史材料的本科归属未按本版筛选方法重判。MIT 有省略时长的推定，UCLA CS 31 有昼间解释，Dartmouth 使用课时码表，具体说明见各组 `limitations`。

重复 `--has` 表示各项字段在**同一来源组内**均有证据。跨列组合不一定落在同一条课堂记录。若需要同一行同时具备日期、时刻、室容和班限，请使用专门的 `joint_clock_room_limit`。这一字段仍不判断数值兼容性。[Berkeley](BERKELEY.md) 的五条里有一条公开限额为零，另有一条限额高于教室最大值。

## 与仿真的关系

真实局部记录存放在 `schools[].datasets`，假设性请求只作为独立登记引用存放在 `simulations`。Georgia Tech 与 Rice 见[局部联选实验](../hybrid/README.md)，Illinois 见[第三学期示例](../illinois/README.md)。仿真登记只说明选用的子集及假设，未把模拟人数、席位、教师、补全日期或求解结果回填为公开观察。全校本科班次分母和实际可用席位均保留为空。Cornell 只核对公开事实，不运行迁移调参。

```python
from university.policies.evidence_index import load, select, progress_rows
data = load()
print(select(data, school="northwestern.edu", required=["ug_timed"]))
print(len(list(progress_rows())))
```
