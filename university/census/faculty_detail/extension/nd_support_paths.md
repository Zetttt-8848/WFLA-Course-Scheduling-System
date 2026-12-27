# Notre Dame 六个专业页的助教课号与联选关系

以[冻结目录的培养表](../../../catalogs/requirements/leaf/grids/nd.edu-01.jsonl)为分母。18 页共 23 个样表，筛出含 [ACMS 教学岗位页](nd_acms.md)所列课程的 6 页、8 个样表。重读这六页校方 2026–27 表格中相关课程格，核对课号与学分，沿用冻结的年级及学期标签，补查联选附课。保留 28 个目标格及 2 个相关数学先修格，格内共 37 个选项出现位置。没有声称其他无链接单元一定不含目标课。

| 官方样表 | 命中样表数 | 可核实的排课线索 |
|---|---:|---|
| [土木工程](https://catalog.nd.edu/undergraduate/engineering/cvl-envmntl-engr-earth-sci/civil-engineering-bsce/) | 1 | 二年级第一学期 MATH 20550，第二学期 ACMS 30440 |
| [环境工程](https://catalog.nd.edu/undergraduate/engineering/cvl-envmntl-engr-earth-sci/environmental-engineering-bs/) | 1 | 同样的两个位置 |
| [ACMS](https://catalog.nd.edu/undergraduate/science/applied-comp-math-stats/applied-computational-mathematics-statistics-bs/) | 3 | 三份样表单独保留，二年级含两门应用数学方法课，三年级含 30600 |
| [统计学](https://catalog.nd.edu/undergraduate/science/applied-comp-math-stats/statistics-bs/) | 1 | 二年级第二学期出现 20210 或 20220 |
| [神经科学与行为](https://catalog.nd.edu/undergraduate/science/science-deans-office/neuroscience-behavior-bs/) | 1 | 二年级 Spring 的统计学选择 |
| [科学计算](https://catalog.nd.edu/undergraduate/science/science-deans-office/science-computing-bs/) | 1 | 三年级第二学期的统计学选择 |

## 两项不能自动合并的差异

1. 上两项工程样表的 MATH 20550 明确命中工程学院限定的 ACMS 30440 先修备选。按[数学目录](https://catalog.nd.edu/undergraduate/courses/math/)，数学课还需 MATH 22550。ACMS 20550 则需 ACMS 22550。两对虽然号码相同，却来自不同学科。另两份统计学选择格可取 [BIOS 40411](https://catalog.nd.edu/undergraduate/courses/bios/) 加 BIOS 42411 共 4 学分，或 ACMS 20340 加 ACMS 21340 共 3.5 学分。原目录限制不可两门都修，主课和零学分附课须一并保留。
2. 两份 ACMS 样表和一份统计学样表均在第 27 行显示 20210 与 20220 二选一。冻结表的锚点只提取了 ACMS 20220。新接口另读整格，保留无链接的 20210。当前 [ACMS 目录](https://catalog.nd.edu/undergraduate/courses/acms/)中 118 个课号块没有 20210 独立条目，未核可选性、学分、附课或助教。不能先把这些格都算入 20220。第三份 ACMS 样表则在两个学期重复列出 20620 或 20220，未推断为两次选同一课。

## 分母

[工程学院认证统计](nd_engineering.md)中土木与环境工程 2024–25 的二至四年级合计分别为 113、36，缺少单独二年级和同期 2026–27 人数。不能套给两个样表的 30440 修读者。只有岗位类型与一般性工时，未观察到多少人需要课程、每门课配几名助教或实际开设时刻。不同方向的样表可能共用大量课号，不能把样表出现次数作为助教人数。

`rows()` 每格一行，组合键为 `page, plan_no, row, column`。保留 `program_ids`、`source`、`year_label`、`term_label` 以及冻结锚点与当前文字选项。`options` 的 `partner` 取双向核验附课，`prior_exact_matches` 仅标较早学期**提及**的先修备选。空数组不能证明学生缺先修，非空也不表示先修已修毕，尤其是转学与并列选项。其他学科的先修和限制未建模。First / Second Semester 未转成具体季节。`engineering_margins()` 分学年给出有据和缺失的原始字段。`progress_rows()` 只给出覆盖范围。重读 9 份校方 HTML 需 BeautifulSoup。

```powershell
python -B -m university.census.faculty_detail.extension.nd_support_paths check
python -B -m university.census.faculty_detail.extension.nd_support_paths replay
python -B -m pytest -p no:cacheprovider -q university/census/faculty_detail/extension/test_nd_support_paths.py
```
