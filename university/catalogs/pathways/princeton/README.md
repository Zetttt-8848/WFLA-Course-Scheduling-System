# Princeton 本科目录与选课标签核对

复核于 2026-12-26。以校方 2026–27 Undergraduate Announcement 的
[A.B.](https://ua.princeton.edu/fields-study/departmental-majors-degree-bachelor-arts)
与 [B.S.E.](https://ua.princeton.edu/fields-study/departmental-majors-degree-bachelor-science-engineering)
两张菜单为基准，用学位和名称双键逐项核对原目录。32 + 6 = 38 个原专业 ID 全部找到对应专业要求页。
计算机科学两个学位共用 URL，取各自的 Offering type 面板，故只有 37 条不同专业页 URL。
B.S.E. 旧目录地址与本次菜单的路径别名均保留。原目录未给院系 ID 的专业继续保留空列表。

## 读数口径

- `fields.jsonl` 每行一个学位专业，字段表顺序见 `coverage.json.columns`。保留原页面定位、标题、数字、代码和提示标记。
  `records.programs()` 展开成字典并联结原 ID。截取 1,305 个有信息的行，577 行有直接代码，行内去重后计 990 次、545 个不同代码。
  数量、年级和必修、免修、学期等提示均是相应行出现的位置，不能据此断定课程数量、先修逻辑、开课学期或分年路径。
  缩写补全单列为候选，课程级别等不当作课号。36 个 ID 在学习方案、方向、语言或额外要求内有至少两种直接代码。
- 10 个专业的 Departmental Tracks 明确有 26 个子标题，按标题行关联。其他散文提及的选项未加入该分母。
  Spanish and Portuguese 的已读片段有方向，但缺面板结束标记。所有页面均为局部提取，未尝试重建完整毕业审核。
- `samples.load_paths()` 返回 10 份系方教学示意表，涉及四个原专业。没有个人修读轨迹或仅给负荷总量的表。
  三份样表在同一图内四个年级都有直接课程，去重为化工和 ECE 两个 ID。33 个学期块另加 12 个仅知年级块。
  `season = null` 无法用于学期实验，所有学分保持未知。不同示例绝不拼成同一份四年表。
- [化工基准](https://cbe.princeton.edu/undergraduate/path-graduation)和
  [物理典型课](https://phy.princeton.edu/typical-courses)未注明届别。
  物理一年级的斜线简称不作已解的备选组，跨列的论文只记年级。
  [ECE 两种起点](https://ece.princeton.edu/sites/g/files/toruqf1836/files/documents/12-7-26_ay26-27_ece_ug_detailed_hbook.pdf)
  明示 2026–27，按年建模，不用未经确认的列界填季度。
  [MAE 2029 届及以后](https://mae.princeton.edu/sites/g/files/toruqf7696/files/documents/MAE-UG%20HANDBOOK%20Class%202029.pdf)
  有三种二年级课表和三个方向示例。方向表大三表头季节不全，因此按年保留。MAE 498/499 与 498G/499G 必须同组，
  `paired_options(path, 4)` 对每张方向表只返回两种配对。二年级 5+5 个位置对应系方估计工作量约 5.5 与 4.5 门，
  该估计未当作学分或可用学位名额。
- 样表不等同于需一并满足的硬规则。未知及缩写标记不能静默变成默认选项。
  仅明确写出的秋春学期可用 `term_options(path, year, season)`，若含未解缩写则拒绝展开。返回的分类占位仍待实际选课。

## 两个可复算的条件片段

[经济学](https://ua.princeton.edu/fields-study/departmental-majors-degree-bachelor-arts/economics)
的入系课程有 12 种标签组合，其中 POL 345 与 346 必须同时出现。按三个核心领域各选一门共 8 种组合。
分别用 `rules.eco_entrance()`、`rules.eco_core()` 枚举。成绩、暑期审核、入系时间、数学准备和独立工作另存。
ECO 312 的复合先修保留复核标记，未将推荐选项直接变为自动审批。

[计算机科学](https://ua.princeton.edu/fields-study/departmental-majors-degree-bachelor-arts/computer-science)
的 A.B. 和 B.S.E. 入系时限与独立研究要求分别列出。共用四个核心领域，各取一个标签，按含替代课程口径共
5 × 4 × 5 × 7 = 700 种。与既有
[2026 秋、2027 春系方计划](https://www.cs.princeton.edu/ugrad/planned-course-offerings-2026-27)
的本科标签逐字交集。两学期各列出 21 种，320 组能在年度并集中找到四个标签，24 组全部出现于秋季，36 组全部出现于春季。
若做每学期恰两门的假设，180 个不同组合有至少一种标签分配，共 190 种分配。仅列常规选项而排除标为 alternatives 的条目时，
70 组中 32 组在年度并集全部找到。以上仅测标签交集，不说明学生应在一年内完成、实际开班、无时间冲突、课程替代已获批或有剩余座位。
并集中缺少 COS 432、436、448、487 也不能据此判定停开。

## 复查

从仓库根目录运行，无第三方依赖。源页面限公开索引可见文本，未取得完整原始字节，哈希为 null。
清单以规范化行和本地发布字段的 SHA-256 固定输出。样表示意及条件片段为逐项核对的人工结构化事实，
含页码或索引行定位，网页更新后行号可能变化。只保留结构化字段，不发布页面正文、个人材料或联系方式。

```powershell
python -B -m unittest university.catalogs.pathways.princeton.test_records
python -B -m university.catalogs.pathways.princeton.records
python -B -m university.catalogs.pathways.princeton.records --name "Computer Science"
python -B -m university.catalogs.pathways.princeton.records --out tmp/catalogs/princeton-check.json
```

如持有合法的同版公开索引文本，第一行为页面标题和 URL、后续为带 L 编号的网页文本，
菜单置于 `ab.txt` 及 `bse.txt`，专业页置于 `ab/<菜单行号>.txt` 或 `bse/<菜单行号>.txt`。
通过 `--from-index <目录> --out <全新目录>` 重跑字段抽取。手工样表和条件片段复用同一已审版本，无须联网。
`records.support()` 和 `records.progress_rows()` 供累计层使用。
