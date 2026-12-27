# CMU 本科专业、方向与旧届别

本批于 2026-12-26 复核 Pittsburgh 本科招生目录中先前没有资料链接的 17 个 ID。依托 [2026–27 校方课程目录](https://coursecatalog.web.cmu.edu/schools-colleges/) 5 页、校方补充说明 6 页和 2024 年专业要求 PDF 6 份，增加 12 个 ID 的课程依据，其中 11 个有当版依据，1 个仅有旧版。仍有 5 个 ID 的归属或版本缺口。不同学位、方向、课程目录小节和专业 ID 各自计数。

## 名称与范围

- [表演学位](https://coursecatalog.web.cmu.edu/schools-colleges/collegeoffinearts/schoolofmusic/music-performance-bfa/) 之下的声乐、钢琴、弦乐、管乐与打击乐各有八学期表。[音乐学院](https://www.cmu.edu/cfa/music/programs/undergraduate-programs/bfa-music-performance.html)与[入学页](https://www.cmu.edu/admission/majors-programs/college-of-fine-arts/school-of-music)按 Vocal、Piano、Instrumental Performance 分组，两份器乐表共用一个目录 ID。
- [CMIST](https://www.cmu.edu/cmist/academics/undergraduate-programs/bachelor-science-international-relations-political-science.html) 明示 IRP 为 2023 夏以前的名称。以原招生 ID 对应现行 [IRPS](https://coursecatalog.web.cmu.edu/schools-colleges/dietrichcollegeofhumanitiesandsocialsciences/carnegiemelloninstituteforstrategyandtechnology/international-relations-political-science-bs/) 四年样表。第一年春季 84-226 和 84-275 二选一，后一项在正文中出现，单纯检查超链接会漏掉。校外学习栏保留为建议。
- Statistics 的[原始目录锚点](https://www.cmu.edu/admission/majors-programs/dietrich-college-of-humanities-social-sciences/statistics-data-science#statistics)现在明确指向 Statistics and Data Science。保留[两张不同起点的指导表](https://coursecatalog.web.cmu.edu/schools-colleges/dietrichcollegeofhumanitiesandsocialsciences/departmentofstatistics/statistics-data-science-bs/)，不含另一个数学方向。两表第一年春季各有一个 15-110 / 15-112 二选一，第四年只列类别或通配符，不计四年均有明示课号。`checks.json` 单独复核 36-200、线性代数、36-401、36-46x 的先后，成绩及导师许可均未知。
- [Biological Sciences BS](https://coursecatalog.web.cmu.edu/schools-colleges/melloncollegeofscience/departmentofbiologicalsciences/biological-sciences-bs/) 的 Neuroscience 仅是可选方向。保留第 11 张课程表的选课数量、层级与学分上限。排除只对 Qatar 校区开放的替代，斜线课号不拆成必修或推定研究生资格。
- [Languages and Cultures BA](https://coursecatalog.web.cmu.edu/schools-colleges/dietrichcollegeofhumanitiesandsocialsciences/departmentoflanguagesculturesappliedlinguistics/languages-cultures-ba/) 有 10 个方向。与原目录同名且仍在[入学页](https://www.cmu.edu/admission/majors-programs/dietrich-college-of-humanities-social-sciences/lcal)的中文、德语、西语、日语、俄语 5 项，只作为当前方向及单独的 2024 专业要求记录。现行核心和方向课共 108–120 units，跨项目复用上限 3 门。校方旧表为 [中文](https://www.cmu.edu/dietrich/lcal/academics/undergraduate/major-minor-pdfs/chinese-major-reqs-f24.pdf)、[德语](https://www.cmu.edu/dietrich/lcal/academics/undergraduate/major-minor-pdfs/german-studies-major-reqs-f24.pdf)、[西语](https://www.cmu.edu/dietrich/lcal/academics/undergraduate/major-minor-pdfs/hispanic-studies-major-reqs-f24.pdf)、[日语](https://www.cmu.edu/dietrich/lcal/academics/undergraduate/major-minor-pdfs/japanese-studies-major-reqs-f24.pdf)、[俄语](https://www.cmu.edu/dietrich/lcal/academics/undergraduate/major-minor-pdfs/russian-studies-major-requirements.pdf)及 [French & Francophone Studies](https://www.cmu.edu/dietrich/lcal/academics/undergraduate/major-minor-pdfs/french-franco-studies-major-f24.pdf)。最后一项仅计 2024 旧表，不自动映射到 Global French Studies。六份旧表的课程组学分区间均与标题一致。旧版法语基础课要求六门，列出四种位置及可换题重修的说明，仍需复核。旧表的重复计算、先修、学分与当前方向隔离。

`rules.json` 的 `excluded_from_support` 另存余下 5 个缺口。Applied Multilingual Studies 的 2024 官方 PDF 仅在公开索引中可读，直连时已返回 404。其余为 Environmental Policy、Social and Political History、Global Studies、Mathematical and Statistical Sciences。其他年份或不同学位的相似名称尚不足以确认对应关系。

## 样表核查

7 份完整四年图共 56 学期、374 栏位。202 为单课，39 为互选，133 为类别。284 次课号、89 个不同编号。297 个栏位有明确单位，其他保留空值。按目录 ID 计，5 个有样例和年级课号，其中 4 个在同一表每年都有明示课号。音乐另逐项比较单位，保持 CMU unit 原值。

|方向|校方毕业下限|类别合计|学期标题合计|各格合计|
|---|---:|---:|---:|---:|
|声乐|429|429|429|423|
|钢琴|376|376|382|382|
|弦乐|380|392|380|380|
|管乐与打击乐|379|391|379|379|

声乐第三年秋季标题为 54，该表没有底部小计，行值合计 48。其余 31 个底部小计均与行值相符。类别合计可能含交叠，超过最低值不能直接判为错误。`term_options()` 仅枚举明示的单学期分支，类别与 57-5XX 等保留未决行。在 56 个学期上共有 145 条候选输出，不构成实际修读或开班证明。

## 复现

```python
from university.catalogs.pathways.pittsburgh import records

print(records.verify())
print(list(records.term_options(1, "spring", key="stats_2")))
print(records.catalog_tables("neuro"))
```

```text
python -m unittest university.catalogs.pathways.pittsburgh.test_pittsburgh
python -m university.catalogs.pathways.pittsburgh.records
python -m university.catalogs.pathways.pittsburgh.source --raw tmp/catalogs/cmu-check
python -m university.catalogs.pathways.pittsburgh.records --raw tmp/catalogs/cmu-check --out tmp/catalogs/cmu-check-derived --reviewed 2026-12-26
```

前两行仅需标准库和仓库中的 [branches](../branches/) 资料。后两行需 certifi、lxml、PyMuPDF 及校方页面仍公开。旧目录底表截至 2026-12-20，校验原始字节，更新时会拒绝跨版本拼接。可选 `--cache` 指向当时本地缓存。用新目录重建，核对日期只在重放已核对版本时沿用。学期表 `table`、`column`、`rows` 从 1 开始，普通音乐列表按 sc_courselist 序号与数据行定位，平行学期表按 sc_plangrid 序号、列与含标题行号定位。历史 PDF 按页及 PyMuPDF 默认抽取的行号定位。页面与 PDF 保留在本地，发布清单存来源、范围、校验值和学术规则。
