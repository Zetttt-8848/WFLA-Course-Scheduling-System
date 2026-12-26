# Michigan Engineering 的学期序列与先修条件

[统计快照](coverage.json)固定 Ann Arbor 原目录 128 个主条目，其中 19 个以 College of Engineering 为归属。可匹配 18 个，余下的是 Integrated Business and Engineering。不同学院的同名条目不合并，Computer Science (BS)、Data Science (BS) 不套用工程学位表。现有密歇根经济学样例另见[原批次](../michigan/)。

2026-12-26 UTC 查阅校方公开 PDF 的检索索引文本。学院入口的本地下载请求返回 403，未获得原始 PDF 字节。只使用检索平台已经公开的校方文档页，按标题和页码逐表检查。索引可能误识别脚注、表头、数字或缺行，记录的异常未认定为原表错误。未上传原文或人员信息。原件散列保留 null，SEALED 仅校验转录数据，原件的重新提取仍需有权访问的副本。

| 校方材料 | 版本口径 | 本批处理 |
|---|---|---|
| [College of Engineering Bulletin](https://bulletin.engin.umich.edu/wp-content/uploads/sites/306/2026/01/CoEBulletinPDF_2025-2026.pdf#page=192) | 2025–26。各张表修订日不完全相同 | 192–216 页中 18 个学位的学期和学分格，气候及空间科学各拆为两个方向。另取 197、199 页的先修表 |
| [CS Engineering](https://bulletin.engin.umich.edu/wp-content/uploads/sites/306/2026/03/WN27-CS-Eng-Sample-Schedule.pdf) | WN27 文件标签 | 128 学分，后半表的列标题不清，默认不返回 |
| [Data Science Engineering](https://bulletin.engin.umich.edu/wp-content/uploads/sites/306/2026/03/FA26-WN27-DS-Eng-Sample-Schedule-.pdf) | FA26–WN27 文件标签 | 128 学分，除先修外专业要求 42 学分。前版标为 46，分开存放 |
| [Robotics](https://bulletin.engin.umich.edu/wp-content/uploads/sites/306/2025/12/Robotics-Undergraduate-Sample-Schedule-12.10.25.pdf) | 文件名与路径为 2025-12，未指定入学届别 | 中阶课程五选三。第 7 学期列与总数相差 1 学分，保留待核 |

[21 份转录](facts.jsonl)共有 491 个学分明细行，形成 23 条路径、184 个 Term 序号。237 个不同的单学期位置课号标签包括替代项、斜杠标签和待核表。它们不能解释成 237 门已开班课程。只有序号 1–8，未提供逐学期年级、日历学期或周课表。相同目录 ID 不因版本和方向重复增加。

## 表格约定和复核

- `sheet` 为转录页组键，`pages` 为原件定位页，`url` 指向起始页。`rows` 每行按检索表格的页组内行序、压缩标签、行总量、各 Term 学分排列，页组行序含表头并从 1 开始。空格或横杠记作 null。有效零学分行单独保留，例如 Robotics 的两个未选项。单位均为 credit hours。
- 标签中 `+` 表示组合，`|` 表示备选，斜杠保留共列关系。`?` 开头仅是课程提及，可能还有额外选项、解释或先后要求。纯小写为未指定课号类别。简写按同一行已有前缀展开，索引粘连的脚注按该表说明拆除。例如 IOE 末尾的 499 与脚注 4。ME 和 MECHENG 等不同字面前缀未自动互换。
- 跨学期合列课程的总学分保留在 `rows`。对应单独学期 `items` 只列学分，不假定按列出的课号顺序分配。工程物理有 4 行索引出现第九个数值格，列入 unplaced_columns，不强行截断。生物医学的两条毕业设计方案和土木第 3、4 学期的可选位置不能按独立必修相加，保留原格并隔离。
- 逐学期计算学分上下界、逐行对照合计并核对全表是否 128 学分。13 条路径的学期数值精确合计且与每行给定范围相容，仍有一份 CS 后半表缺表头，所以查询默认只给 12 条。区间相容不证明全部可选课程都能连用，不能证明班别可选、先修已达成或学生需求已满足。其余详见 review。
- [两个 CEE 先修表](cee.jsonl)保留 51 与 56 行、81 种字面科目标识。Civil 和 Environmental 分开，保留 CEE 428 在不同选修域中的重复。每表默认先修最低 C-。解析 `rules.cee()` 后，all_groups 外层须同时满足，每组中可任选一种组合，组合内全部满足。`@permission` 等为需进一步验证的非课程条件。空值仅说明该格未列出。前后继两列未相互推断。先修或同时修、建议、例外成绩、先后次序不确定者分别保留 flags。terms 为该版本列出的开课季节，未核验实际注册。
- `rules.by_sheet()` 收录按表对应的选定脚注。如 IOE 毕业设计限本专业本科生，选修分组中 IOE 430 同时列于两组，不能自行把学分重复使用。机器人与工程物理的入门替代、双年轮开周期等条件不跨材料套用。涉及替代课和正式注册仍须向学院核对。

## 离线复现

```powershell
python -B -m university.catalogs.pathways.annarbor.records
python -B -m university.catalogs.pathways.annarbor.records --out tmp/catalogs/annarbor-copy.json
python -B -m unittest university.catalogs.pathways.annarbor.test_annarbor
```

```python
from university.catalogs.pathways.annarbor import records, rules
paths = records.load_paths()
third = list(records.term_options(3))
winter = [r for r in rules.cee() if "winter" in r["terms"]]
```

可从匿名转录事实复算目录对应、全部格和校验结果，依赖 Python 标准库。实际排课输入需另加适用届别、准确学期、方向确认、课程匹配、学生资格与班别资源。本批没有个人选课、人数估算或排课成功率。
