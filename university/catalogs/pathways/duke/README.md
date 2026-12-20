# Duke 本科专业、交叉项目和院系学期样表

按[原始目录](../../programs/duke.edu.jsonl) 56 个主条目逐项核对。68 份公开网页分成 84 个来源区块，覆盖 56 个 ID。其中 46 个 ID 至少有一个专业区块出现两个独立带前缀课号，29 个保留了选定科目数量。BME 只列出了双专业规划，公共政策部分取自[本科招生的专业问答](https://sanford.duke.edu/admissions/undergraduate-admissions/)。目录包括通用跨系项目和具体组合，不能把 56 当作独立学位总数。各页可能对应不同年度、学院和学位，未推算实际选课人数或毕业比例。

## 逐学期数据

[paths.jsonl](data/paths.jsonl) 收录 16 张四年样表及一个两年片段，共 132 个学期、534 个原表栏位，含 5 个留白位置、377 项带课号。年级只用原表明确标识。关联 6 个主 ID，同一张四年表内每年均有课号的也是 6 个。9 张双专业表按页面主办项目计，伙伴栏不再给另一 ID 加分。

| 页面 | 结构与适用范围 |
| --- | --- |
| [BME 双专业](https://bme.duke.edu/academics/undergrad/double-majors/) | 7 表，其中 CS 为 BA、BS 分别按 2018–2020 和 2021 入学区分，另有 CEE、ECE、ME。保留 Bio AP、CS 先修学分等条件，以及原页 EAP 可疑拼写标记。 |
| [土木](https://cee.duke.edu/academics/undergrad/civil/) | 2029 届两条方向，原表从 2025 秋到 2029 春。 |
| [环境](https://cee.duke.edu/academics/undergrad/environmental/) | 标题 2029 届，表头却为 2024 秋到 2028 春。同时保留，标记冲突。 |
| [土木与生物医工](https://cee.duke.edu/academics/undergrad/double-major/) | 四年八学期，另有逐课先修、同时修读规则。 |
| [机械](https://mems.duke.edu/students/bse-degree-planning/) 及 [ME 与 BME](https://mems.duke.edu/academics/undergrad/me-bme-double-major/) | 常规四年、出国学期与后续课程片段、双专业四年。保留春或秋限定及大三前完成的标记。 |
| [语言学与计算机](https://cs.duke.edu/undergraduate/degrees/IDM/linguistics) | 认知神经语言学、社会语言学两条路线。推荐、交叉课号、同栏多个科目分开处理。 |
| [音乐表演方向](https://music.duke.edu/undergraduate/major/concentration-in-performance) | 二行共用年级，逐项复核秋与春，同一学期可能有多门课、合奏和个别课程。 |

```python
from university.catalogs.pathways.duke.records import programs, load_paths, term_options

examples = list(term_options(1, "fall"))
cs_joint = [s for s in term_options(1, "fall", include_joint=True)
            if s.get("partner") == "Computer Science"]
```

默认不纳入双专业、日期冲突、出国片段，分别使用 `include_joint`、`include_conflict`、`include_fragment` 复核。来源表序号、行列、栏内行号均从 1 开始。CEE 逐栏取数时 `row` 是该学期首数据行，实际行号再加 `line-1`。音乐按合并格语义列号，ME 多行按双换行分隔。不同项目不能跨表合并。

`labels` 转大写、加空格，保留 BIO 与 BIOLOGY、CS 与 COMPSCI 等写法差异。并列与择一由 `relation` 标记，附加条件、同栏组合或多科目建议仍需核对。记录语言学页面合写的交叉前缀和 BME 的 CS 续号。课程清单不承诺全量，空白、择一、样表行及旧课号都不能据此推算实际学分。部分页面上的历史课号或示范年份仅说明来源写法。

## 专业规则

[programs.jsonl](data/programs.jsonl) 以 `program_id` 连接目录，[locators.py](locators.py) 按项目名显式列出官方网页对应关系，数字和字母为本批内部来源键。[sources.jsonl](data/sources.jsonl) 附每个键的 URL、访问日、原响应 SHA-256。正文按标题、表格列或专业区段提取。仅出现样例的 BME 双专业表不自动计入具名要求清单。其他页面中列出的课号可能是先修、补充条件或示例。区间数量用二元数组表示，单值可能是最低要求，未明示总数留空。

- [心理学](https://psychandneuro.duke.edu/undergraduate/psychology/requirements) 六个学位与届别区块单列。2018 夏至 2020 春 BS 有申请减少学分的选择。中间档标题用 and 连接 2020 夏与 2026 春，不把这行转成自动判定区间。[神经科学](https://psychandneuro.duke.edu/undergraduate/neuroscience/requirements) 按四个新旧学位区块分离专业课程数和并修门数，校方明确 2025 秋入学者适用新制。[统计](https://stat.duke.edu/undergraduate/major) 2024 秋前后的条目保持独立。宗教研究导言与分节对 2024 秋用语不一致，该边界待核实。
- [rules.json](data/rules.json) 对数学、经济学、机械、电子计算机、土木与 BME、生物、心理学及跨系门槛给出局部结构。数学微积分和线性代数按每个候选序列列出，BS 科学配对只取部分。经济学区分大三前建议与大四前硬期限、AB 与 BS 高年级课数及金融方向。AB 所列应用课包含跨列课号与需审批专题。不同版本的同名课不视为可直接互换。
- 土木联合路径先修关系中，每组满足一项，各组均需满足，另列允许同时选修的条件。CEE 462L 的先修格为空，保留未知。BME 253 与 253L 字面差异未强行归并。机械工程学位要求总数 34 与示例表逐行数量是不同量。所有规则只覆盖转录片段，不能单独充当完整学位审核或注册许可。

```powershell
python -B -m university.catalogs.pathways.duke.records
python -B -m unittest university.catalogs.pathways.duke.test_duke
python -B -m university.catalogs.pathways.duke.records --out tmp/catalogs/replay-duke
```

标准库可离线核验及运行测试。最后一项依赖 lxml 和本地缓存。可加 `--fetch` 低频读取清单中缺失的官方页面，`--cache` 指定缓存。网页原件留本地。来源变化需另开版本检查。仓库内文本摘要将 CRLF 归一成 LF。
