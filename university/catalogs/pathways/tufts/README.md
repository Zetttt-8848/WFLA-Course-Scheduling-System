# Tufts 本科院系与学位要求

将[招生目录](https://admissions.tufts.edu/discover-tufts/academics/majors-and-minors/)中的 83 个主 ID 对到[注册处院系列表](https://students.tufts.edu/registrar/forms-and-policies/departments-and-programs)、[2026–27 Bulletin](https://students.tufts.edu/registrar/forms-and-policies/bulletin)及院系专业页。本次匹配全部 83 个目录 ID，有 64 个至少一页出现两种课号，61 个可摘出某一方案明确写出的课程总数，19 个含直接摘录的学位或专业学分阈值。详见[摘要](data/coverage.json)。这些指标各自去重，不可累加。

## 范围与差异

- [来源](data/sources.jsonl)按 108 个本地引用编号保留 102 个不同 URL 的抓取日期和校方网页原始字节 SHA-256。编号小于 450 的 90 行对应注册处主表中从 1 起算的 tr（含表头），只取前两列。网页可能更名或移动，URL 由人工逐一核准并另列于 [locators.py](locators.py)。重复 URL 可对应多个学位、院系或方向。教务公报有学年，部门页常无明确版本，不能将这些页一并标成 2026–27。
- [programs](data/programs.jsonl)保留招生目录原 ID 与单位。95 条链接按独立变体/补充来源记录。学位、联合培养和第二专业身份见对应注册处行。一个招生 ID 不代表唯一学位。比如文理学院 CS 和工程学院 CS 分开处理。注册处第 188 行的网页亦含 BSEP 栏，后者另有第 170 行佐证。第 219 行 Art History 对应招生目录的 History of Art and Architecture。Interdisciplinary Art Major 仅以 SMFA 的 BFA 学位大类衔接第 369 行，不推定其为另一独立专业。
- [ILCS 院系说明](https://as.tufts.edu/ilcs/academics/majors)区分 2024 秋开始的一个专业两条路线、六种单语言方向，以及 2023 秋及更早入学可选的旧专业。招生目录中六种单语言名称和 ILCS 名称分列，共享一个现制专业。French、Spanish 各按页面内部对应标题切分。Africana、American、Race/Colonialism/Diaspora 共用 RCD 的必修条目。
- `labels` 仅是受限学科词表下的检索线索。会出现推荐项、排除项、旧制课号或同课异号，省略学科的连续数字通常不补全。化工显式并列的 ChBE10 与 11 已核实补全。英文专业的边界值与 Romance 的单课双号不计为具名清单。学校学位表、外部 Box 文件及需登录资源未计入本批，正文引用的课号不代表有具体班次、学分或第一学期需求。工程学院学位表的旧索引另见[前批](../engineering/)。
- [部分规则](data/rules.json)共 19 组，各含 source refs。课程计数涵盖面随页面而异。化学与生化总课数沿用校方列法，另附实验。Data Science 的 38 门指学位课程总数。Human Factors Psychology 的 15/11、Clinical Psychology 的 12/11 和 BSCS 的 14/15 不一致，各自标记待核。Data Science 的七门选修只将明列分类数落实五门，另两门和 CS 11 重复计数留待核对。`credit_load` 分开记录每学期常规上限、加选条件和学业进度表，累计进度阈值不能代替毕业要求或单学期最低学分。
- 数学可选择入学时或此后完整一套规则，按 Fall 2023、Fall 2025 分界。考古有 Fall 2026 新旧制选择，基础地学课程另以修读时间区分。量化经济学的统计选项按毕业届别分，`precedence_between_core_groups_one_based` 是跨组先修方向。有条件的同修与冲突需结合注册处具体班次核查。环境学的 5 个方向可对应独立专业或 co-major，选课数量不同。[方向实例](https://as.tufts.edu/environmentalstudies/academics/undergraduate-programs/babs-environmental-studies-co-major/thematic-tracks/track-i-environmental-science/track-i-examples)中 25 组各 5 格只保留课号组合与槽位，斜线并列不当多门计，年级、学期一律未知。第 V 方向另有毕业至 2028 年的旧例外。

## 培养样本与校历

[生物化学](https://chem.tufts.edu/current-students/undergraduate-programs/bs-biochemistry)、[化学](https://chem.tufts.edu/current-students/undergraduate-programs/bs-chemistry)及[化学物理](https://chem.tufts.edu/current-students/undergraduate-programs/bs-chemical-physics)系页中的 8 张四年建议表组成 [paths](data/paths.jsonl)，每表 8 个年级与秋春学期位置，合计 123 行，其中 93 行有课号。仅含专业建议。化学物理第四年都只有高阶选修类别，故只有前两个主 ID 有某一表四个年级均带课号。化学同页前两表属于常规方向，第三表属于 ACS 认证方向，按 variant_ref 分开。编号为一基索引。

`one` 从同格备选中选一，`all` 是同格组合，`course` 是单课，`upper_level` 与 `elective` 不落定具体课号。化学 31/33、32/34、51/53、52/54、61/63 按授课与实验并列，1/11、2/12 是替代选项。对同一年级只能取同一张表的方案，不可把不同表的建议相加。生化页给出的常见开课季节与春季 BIO 41 / CHEM 12 常见撞课是建议，未观测具体班级。CHEM 31 对 PHYS 2 的先修和先修或共修表述矛盾，保留两说。BIO 13 与 15 从 2027 届起的联报要求限定该页所述范围。

## 复现

```powershell
python -B -m university.catalogs.pathways.tufts.records
python -B -m unittest university.catalogs.pathways.tufts.test_tufts
python -B -m university.catalogs.pathways.tufts.records --fetch --out tmp/catalogs/tufts-check
```

前两项仅需标准库。第三项需 lxml，使用公开网页且有限速，默认缓存至 tmp/catalogs/pathways。可去掉 `--fetch` 用已有缓存。遇源内容变化停止，换版要复核源码中手工转录的规则、计数、地址和段落边界。原文仅本地临时使用，仓库只放结构化事实。校验仓库文本时统一换行。

```python
from university.catalogs.pathways.tufts.records import programs, term_options, rule_groups

pid = next(p["program_id"] for p in programs() if p["name"] == "Biochemistry")
autumn = list(term_options(2, "Fall", program_id=pid))
corequisites = rule_groups()["biochemistry"]["concurrent_from_class_2027"]
```

仅供选课路径与时间冲突研究，不证明真实入学人数、注册、席位、全专业可排或毕业审查通过。
