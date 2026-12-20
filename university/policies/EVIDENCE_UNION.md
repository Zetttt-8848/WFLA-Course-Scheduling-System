# 41 校开课证据合并索引

本索引覆盖 2026 秋季，日期为 2026-12-20。保留[原始 62 组资料](evidence_index.json)和所有计数，另存 [engineering 合并版](evidence_union.json)。学校、学期、原始分母、标识键、教学时段与授权范围分开处理。每个来源在 guide 栏给出复核说明，source_example 提供一个校方链接。详细链接与采集日期以相应数据文件为准。真实局部课程资料与原索引中的三校公开仿真仍分开保存。

## 先选择比较范围

工程版共 92 个来源组。每校取一个 anchor 作为该校的主要参考范围，避免把课号、班、时段、参观和重复版本直接相加。anchor 并不代表全校或统一抽样。选择优先保留较广的同季课表、同口径较晚版本和明确教学资料。课程案例、早期版本和访客清单有不同用途。六校有至少两份能按同种标识键交叉核对的资料。

| 筛选范围 | 来源组 | 适用问题 |
|---|---:|---|
| anchor | 41 | 每校一个参照范围。40 校有可读时段，31 校有与时段相连的本科依据，32 校有可去重的参考键 |
| supplement | 5 | Rice 三系、Northwestern 统计及 USC 四门课，补充条件或日期。不能重复加到主参考 |
| earlier | 4 | Cornell、Illinois、NYU 的旧时段和 Michigan 的早期 CSP |
| example | 41 | 初版校历配置的 104 个局部时段示例 |
| context | 1 | Vanderbilt 的 272 个访客选项。授课时段计零 |

全部 41 校都有原有示例以外的证据。唯一缺主参考时间的 UC San Diego 收录院系限额与规则。其周内时间示例不能与限额表拼为有时有额的记录。Wake Forest 的主参考仍为原班表子样本。Yale 的键是目录别名组，Harvard 是单次讲课日期。不同学校的键含义不同。不能合计为全美本科班数。

## 标识键和分母

- records、unit 是来源内部的原始分母。timed 按该来源已核实的时间单位计，可能是一条时段、一个有完整钟点的班号或单次日期。Berkeley 的 724 个有时刻 CCN 拆成 732 条时间行。UT Austin 的 4 个报名号对应 8 条时间行。具体计量方法见该来源的说明。
- 有完整标识时按 key_basis 去重。id_count 是该来源唯一键数，ids_with_clock 表示有至少一条可读时段的键。USC 要求全组时间齐全且同号字段一致。没有完整标识时相关字段为 null，避免把页面序号补成班号。记录中 0 表示本次核查未找到，空值表示未核实或不适用。
- 只对同校、同季、同一标识体系的资料计算集合。common_with_anchor 是与主参考的交集。outside_anchor 是当前来源相对于主参考的差集。学校层 historical_ids 为可比来源的并集，historical_ids_with_clock 为至少一版有可用时段的键并集。comparable_sources 包含主参考本身，incomparable_sources 排除原始示例和访客背景。可比键数未必等于同时开设的实体教学组数。
- Illinois 旧样本 825 条对应 808 个不同 ref，全部在主表内。Cornell 509 个和 NYU 88 个也全部匹配。Rice 三系的 40、81、47 个主 CRN 均在 4,917 个主表 CRN 内。Northwestern 统计课未提供同口径的完整班号，因此交集留空。Michigan 两版均有 75 个班号，交集 74、并集 76。主表 75 个班号继续作为该版分母。
- [USC 注册处课程分类](https://arr.usc.edu/registration-services/)把 100–499 对应为本科年级课程。400 段可能计研究生学分，500–799 对应研究生年级。仅作为课程层次证据，0 字头、800 及以上和未知代码不补入本科。engineering 版 1,436 个班号中 1,236 个有完整时刻，819 个同时有本科层次代码。四门课程的大纲核验对应 36 个已采班号，不重复计数。跨列和多种注册组件仍可能共用名额。
- 按资料类型补入[Chicago 秋季计算机](../catalogs/pathways/chicago/README.md)、[Duke 计算机](../catalogs/pathways/departments/README.md)和[Wharton 本科课表](../catalogs/pathways/wharton_sections/README.md)。Chicago 只计 61 个班的主要时间，不把未确认的实验分组计为授课班。Wharton 取 249 个秋季班中另有独立来源确认上下午和日期的 49 个，179 个按政策可推断的候选单列。
- 本科依据有学校直接标签、目录、官方号段或本科页面语境等不同强度。所有结果均为 real_partial。历史班额、预留说明、教室名义容量都无法证明当季空位或学生可注册。预留和联选只说明存在相应规则，不表示逐班完全覆盖。不得以某校一个来源有时段、另一来源有限额，拼出逐班都有这两项的结论。

## 离线检查与导出

```bash
python -m university.policies.evidence_union --check
python -m university.policies.evidence_union --role anchor --has ug_timed
python -m university.policies.evidence_union --school umich.edu
python -m university.policies.evidence_union --release P29 --csv tmp/cases.csv
python -m university.policies.evidence_union --xlsx tmp/offerings.xlsx
python -m unittest university.policies.test_evidence_union
```

```python
from university.policies import evidence_union as e
data = e.load()
print(e.summary(data))
print(e.select(data, school="usc.edu", role="anchor"))
print(e.select(data, required=["dated_limit"]))
print(list(e.progress_rows()))
```

默认版本 engineering。其他版使用同一版号参数传给 load、build、progress_rows 或命令行 --edition。--snapshot 只写新文件。--check 重算父索引与本版数据，无需联网。CSV 只导出所选来源。工作簿中筛选仅影响条件页，学校页保留所选学校全部版本的并集，另附示例和对应的原有仿真。筛选多个条件必须在同一来源同时出现。要求同一原始行的时刻、日期、限额和室容同时成立时需使用 joint_clock_room_limit。
