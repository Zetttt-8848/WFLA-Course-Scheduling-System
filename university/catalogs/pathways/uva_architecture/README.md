# 弗吉尼亚大学建筑学院本科项目与时间节点

2026-12-26 核对原目录的 3 个专业 ID，均为四年本科。共同第一年涉及三个系，春季选择拟读专业。校方项目页指向的 Undergraduate Record 要求表未能从公共索引取得。仅计 3 条关联资料，未把单个论文课号或下列时间节点计作具名课程清单和培养样表。

- [Architecture](https://www.arch.virginia.edu/programs/architecture/undergraduate) 最低 125 学分，选择专业后的培养说明列每学期 6 学分工作室。[旧版方向比较](https://www.arch.virginia.edu/sites/default/files/2023-12/UG-Pre-Professional-and-Design-Concentrations-Comparisons-REVISED-March-2019.pdf) 文件名显示 2019 年 3 月，列二年级春末分流，另含三四年级工作室时间。Pre-Professional 介绍中三年级秋两种描述可能重叠，不能直接累加。Design Thinking 有辅修或第二专业要求。旧图不直接绑定到当前入学年级。
- [Architectural History](https://www.arch.virginia.edu/programs/architectural-history/undergraduate) 最低 122 学分。最晚二年级第一学期末在建筑史与历史保护之间分流。后者建议实习。[2021 年 4 月论文指南](https://www.arch.virginia.edu/sites/default/files/2023-12/BARH-Thesis-Guide-final-4-2021.pdf) 第 2–3、6 页将 ARH 4999 列为四年级秋或春任选一个学期，3 学分，通过与否计分。`records.thesis_windows()` 返回两个候选窗口，不代表开班。
- [Urban and Environmental Planning](https://www.arch.virginia.edu/programs/urban-environmental-planning/undergraduate) 最低 122 学分及 2.0 均分，PLAN、PLAC 与建筑语言课程需 C- 或以上。转入并满足前提时，可能两年修完规划部分。荣誉方向申请时间为二年级春或第四学期。`records.planning_thresholds(cumulative, major)` 仅核对两个 3.4 门槛，不代表录取结论。建筑史与规划页明确共同核心的最低成绩，建筑页本身未列，未推断。

~~~powershell
python -B -m university.catalogs.pathways.uva_architecture.records
python -B -m unittest university.catalogs.pathways.uva_architecture.test_architecture
~~~

[来源](data/sources.json) 对应 5 个校方网页与指南。公开索引正文可见，未获来源原始字节，原文哈希留空。可用同版合法片段按每行 `[key,{"url":url,"rows":[[索引行号,页号或null,文本],...]}]` 的 UTF-8 JSONL 格式，向 records 追加 `--raw 文件 --out 新目录 --reviewed YYYY-MM-DD`。程序核对文字锚点与学分，分流条件人工编码。索引行号更改后应重核。离线验证只检查发布的结构化事实及目录映射。
