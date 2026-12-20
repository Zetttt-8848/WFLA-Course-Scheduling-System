# MIT 本科培养规则与先共修证据

本目录记录 [MIT Degree Charts](https://catalog.mit.edu/degree-charts/) 的本科要求、[GIRs](https://catalog.mit.edu/mit/undergraduate-education/general-institute-requirements/)、[主修政策](https://catalog.mit.edu/mit/undergraduate-education/academic-programs/majors/)和[课程目录与记号说明](https://catalog.mit.edu/subjects/#keytext)。采集于 2026-12-20。目录页面没有给出可可靠外推到全部规则的统一适用届别，故 `edition`、`effective_cohort`、`term` 保留空值。课程明确写出的学年单独保存。此处没有学生名单、实际选课、班次、剩余容量或全校达标率。

## 离线使用

在仓库根目录使用 Python 3.11+，查询、数据验收和以下测试只需标准库。

```sh
python -m university.catalogs.requirements.mit
python -m unittest university.catalogs.requirements.test_mit
python -m university.catalogs.requirements.mit --subject 6.1210 --completed 6.100A 18.062
python -m university.catalogs.requirements.mit --subject 6.C01 --completed 18.02 6.100A --concurrent 6.C011
python -m university.catalogs.requirements.mit --chart 6-3 --table 1 --row 3 --completed 6.100A 6.100B
```

最后一条命令在 [6-3 主表](https://catalog.mit.edu/degree-charts/computer-science-engineering-course-6-3/)第 3 行要求的 12 units 中找到第 5 行组合。输入只有 6.100A 时，没有证据满足这条要求。前两条课程查询分别示范了交叉列名和共修。参数是本地示例，命令不会写入学生档案。

- `lookup` 在已完成和同修两个集合上分别判断 `prereq` 与 `coreq`。支持正文双向确认的同课号，以及由六类科学 GIR 名单直接印证的条件。返回 `met` 仅表示表达式已由输入证据满足，`missing` 表示缺少所列条件，`review` 表示仍需个案核实，`not_listed` 表示未列出共修。课程说明还可能有额外条件，先修不足可能需教师许可。该接口不判定注册资格。
- `check_menu` 对 `select` 或 `one_bundle` 做单组子集和检验。一行带 & 的课必须共同满足，组内禁止同一门课或已确认别名重复占位。按 units 选课时只使用可确定的学分，变动和可重复情形在无其他见证时转人工。返回的行组合只对本组选项与数量有效。未联立其他组、适用方向、学分互斥、先修或脚注，不能作为授予学位的依据。调用时需先核对表和选择组的适用范围。

## 覆盖和文件

`mit-data/coverage.json` 提供可重算的统计和文件指纹，`sources.json` 按 source 键记录每一页的官方网址、取得日期、HTML SHA-256 与状态。原网页只存于本地缓存，发布内容限于结构化事实、选择关系、字段和短标签。

| 文件 | 口径 |
| --- | --- |
| `charts.jsonl` | 55 个目录 program_id 对应 54 个独立专业页。6-4 在两个学术单元下重复列名，保留两条目录关联，共用一份规则。5、8、21G、24-2 的不同选项或方向使主表共 59 张。另有 71 张附表，含细分领域、选修名单和样例。 |
| `general.json` | 记录总学分范围、主修及双专业申请条件、GIR、CI 进度、HASS、体育等共同规则。科学核心有六类共 20 个选项，REST 有 62 个选项，其中 4 项需两门合取。实验名单有 66 项，按实验认定 units 另计。 |
| `subjects-*.jsonl` | 46 个学科页共观察 6,121 个课程块。57 个范围或多编号标题未拆分，3,095 个不在本层范围。其余 2,969 块合并重复刊载后得到 2,910 个 U 和 8 个培养表或 GIR 明列的 G 课程号。目录表加 GIR 明列 1,149 个不同号码，1,144 个直接匹配。未匹配的 12.386、21G.716、21G.717、21L.715、6.4100 保留待核。 |

### 定位和解释

- 每个图表的 `source` 指到对应的学位页。按网页顺序从 1 编号，`table` 只计 `table.sc_courselist`，`row` 计其 tr。用 `tab` 与 `degree` 区分课程选项。主表 `role=award` 含专业、自由选修、重合与 GIR 之外学分四个量；`supplement` 的名单不得一律加入必修。GIR 的 `row` 为指定 field 内全部表行顺序。课程块 `origins` 为学科页键及其第几个 div.courseblock。
- `bundle.all` 对应代码列明示的整组课程。6-4 中有一个缩写 C011，链接 title 明示 6.C011，记录 `via_title`。零散正文代码记为 `mentions`，`gir_mentions` 只说明校方提到了可能重合的课程。两者都不能自动推出强制修读或给分。
- 2,307 行具名组合包含 2,354 个代码出现位置。103 个 `select` 组保留明确单位、数量和连续选项，49 个 `one_bundle` 组来自连续的 orclass 行。92 组 `list_only` 仅保留名单，2 组 `each_area` 标记需逐领域核对的集合。271 行文字仍需复查。行和分组有重合。脚注 `notes`、`review` 和开放式选修必须回查原页，未将整张表中所有课程视作必修。
- `units` 在培养表表示来源写出的上下限，单个固定值的两端相同。重合学分为正的扣减量，不能把各范围端点随意相加。实验课 `lab_units` 采用明示的实验认定额，未另注时采用该行学分。课程记录 `unit_parts` 保留课内、实验、课外三部分，2,480 条有固定总量，其他为安排待定。请勿直接换算为某周某天的上课时长。
- `terms` 是目录写明的季度性或学期性信息。414 个课程写出 2027–2028、2028–2029 两个学年，其他未标年。空数组仅用于明确不开课，`irregular` 表示不定期开设。`half` 和 `partial` 标记短期课程。实际开设应另查对应学期的教务课表，不能将本目录机械套入 Fall 2026。
- 先共修树以 `all`、`any` 连接课程代码、`@gir:`、`@permission:`、`@none` 和 `@review`。只按官方说明解释逗号、or 和括号。先修中 1,541 项明确无要求，1,253 项解析出其他表达式。共修中 105 项解析成功。任一条件需复核的课程合计 143 个。正文附加限制、例外与跨组学分分配未完全建模。没有从课程编号推算学生年级。
- 只移除末尾 [J] 标识。`same` 记录同课，`same_confirmed` 要求两端都明示是同一课。正文的裸 J 仅在找不到该原号、有唯一带 [J] 标题候选且可双向核实时处理，保留原始 `same`。共确认 581 对。`meets` 只表示合堂，`credit_excludes` 是学分互斥，均不当作同课。尾逗号等疑点保留 `link_review`。

## 从官方资料复核

HTML 解析需 lxml 5.3 或兼容版本。仅向公开目录发起低频请求，默认不联网。用新的空目录比较结果，避免用新页面悄悄改写既有快照。

```sh
python -m university.catalogs.requirements.mit --fetch --cache tmp/catalogs/req-cache/mit.edu
python -m university.catalogs.requirements.mit --replay --out tmp/catalogs/mit-replay
```

`--replay` 要求本地每份 HTML 与已公布指纹一致，重用记录的访问日期后逐文件核对；上游变更会中止。评估新快照可用新路径与 `--out`，去掉 `--replay`。共同规则有人工提取部分，三张基础页发生变化时必须先检查原文并更新代码中的来源指纹。网站更新或访问限制可能使历史 HTML 无法重新取得，发布数据仍可离线核验。
