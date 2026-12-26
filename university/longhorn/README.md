# UT Austin · 本科教室和教学标签的日期核对

当前仅有公开资料与有条件的排程研究。原始文件及逐日占用只留在获准的本机环境。所有真实全校验收留空。

## 有日期的占用

按[打印版 P82](../policies/AUSTIN_PRINT.md)、[补充日期 P83](../policies/AUSTIN_NOTES.md) 和[化学实验轮换 P85](../policies/AUSTIN_ROTATION.md) 展开。原始号未因文档缺失、层级不明或时刻冲突而删除。非本科和未辨层级仅用于检查共享资源。保留首课教室和按周轮换两个阶段的证据，不将大纲改动追写进原打印表。

| 2026 秋打印版 | 数量 | 口径 |
|---|---:|---|
| 本科号 | 7,806 | lower 和 upper 课号层次，不能作为实际本科生人数 |
| 组件 | 10,233 | 同一号的多行都计入 |
| 每行都有日期和时间 | 7,271 | 每个号均须全部满足 |
| 上项另有教室 | 6,873 | 日期和地点均有 |
| 有日期和教师标签 | 4,116 | 不把首行教师复制给未署名的行 |
| 基础字段齐备 | 3,928 | 逐行校核日期、时间、房间及教师标签，且无待核特殊学段 |
| 有日时的房间 | 685 | 楼名与门牌号去重 |
| 有日时的教师标签 | 1,926 | 全部标签共 1,974 个，标签可能重名或存在变体 |

[按学院统计](occupancy.json)还列出 596 个日历需核实的本科号。算法对日期按半开区间逐日扫描。每个资源、每一天分别对所有本科号求并集，同时保留班号×组件总时长、重复申领和其他层级交集。一个三重重叠会贡献三个成对关系，但只贡献一次重叠分钟。[独立校验器](verify_holds.py)根据原始日期及教师标签从头构造 1,440 分钟的位集合，分别校核两种假期口径、累计分钟、学院小计与成对交集。

- 共有 221,081 个本科教室课段日期，印刷占用相加为 18,864,060 分钟，按房间逐日去重为 13,453,050 分钟。2,286,090 分钟同时出现多个本科号，800,310 分钟与其他层级相交。保留印刷结束时刻中的间隔，不用占用分钟代替净授课分钟。
- 如果误把首课房间固定到期末，会得到 615 个与非本科或未定层级同室交集的本科号。逐周轮换后两种假期口径均为 620 个。新增的 5 个均为 CH 104M。教学标签有 621 个本科号存在跨层级交集。共用上课、相同标签与重复刊登均可能形成交集，不能据此断定存在实际硬冲突。相同房间的重叠号也不能据此取得多份座位。14 次化学实验候选日期并非 14 次已确认开课。
- 五个号的组件在印刷时钟内自相交。[大纲对照 P88](../policies/AUSTIN_REVISIONS.md) 的直接证据中，51725 和 62810 的内部相交消失。15375 的组件数量有变化，默认不免除，39285 和 39290 仍待核实。保留所有打印版疑点。

## 传播学院教室

以[学院设施索引](https://moody.utexas.edu/about/facilities/room-overview)逐个打开所有出现在本科组件里的 CMA、CMB、DMC 房间。按完整楼名和房号匹配，2026-12-26 读取房间本页的 Capacity、Room Style 与设备项。各页附带[来源、哈希和数量单位](moody.json)。覆盖 38 间、576 个印刷组件。37 间出现容量文字，35 间有一个明确值，合计对应 540 个组件。这些值包括 26 间学生座位、5 间学生工作站、2 间参会座位和 2 间单列主讲人的其余座位。不得把设备数量、主讲人位置和轮椅位相加当作招生上限。投影、白板仅记录网页有明确标注的项目，未列不能作为设备缺失的证据。

[CMA 4.146](https://moody.utexas.edu/about/facilities/room/cma-4146-undergraduate-education-classroom)没有容量字段。CMA 7.160 按布局不同为 26、27 或 42。CMB 4.116 两处分别为 31 和 30。三间的唯一值均留空。DMC 3.208 有 25 张学生椅，另注明 6 台外围工作站，不能算成 31 个座位。无一间有教学期全量占用与批准权的证明。2013 年房间表没有混入当前容量。

## 重建与测试

沿用 P82 和 P83 的两个本地投影。下载当期文件须具有相应访问权。设施重建还需要 beautifulsoup4 4.14.3，在本地目录存放设施索引 moody.html 和 [清单](moody.json) 中每条的 file 名对应的 HTML。页内动态标识可能使原始字节变化，复查同时比较选定字段。

~~~sh
python -m university.longhorn.occupancy
python -m university.longhorn.occupancy --projection local-austin.jsonl --notes local-notes.jsonl
python -m university.longhorn.moody
python -m university.longhorn.moody --projection local-austin.jsonl --folder local-moody
python -m pytest -q university/longhorn/test_occupancy.py university/longhorn/test_moody.py
~~~

同时设置 WFLA_AUSTIN_PRINT、WFLA_AUSTIN_NOTES 和 WFLA_AUSTIN_MOODY 后，测试也会执行逐分钟重算、615 与 620 的反例、房间字段比对。没有本地文件时使用已发布汇总和自造小例。

## 冻结的后续试验

[Neuroscience + Computer Science 第一秋季](neuro.json) 采用[校方跨学科方向](https://cns.utexas.edu/academics/undergraduate-study/majors/interdisciplinary-degrees-options)的一个 17 学分样例。它是一个学位项目。八门可能课程中逐人选六门并取得所有组件。P87 索引与原表交集 647 个号，另有 56 个仅出现于打印版、24 个仅出现于公开大纲索引。第一个来源缺少的不能当作已撤销，另一个来源新增的也不能直接当作空余名额。教材、班额、考试、可用师资等缺口均保留。

[单室和整楼不可用](interruption.json)测试三个中断时长，保留本研共享占用、设备、容量和原时间。只检验教室替换的条件边界，不产生学生恢复或学校验收数字。
