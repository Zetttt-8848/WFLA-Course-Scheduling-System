# Penn 学院归属、人员类别与本科范围

[全校事实表](https://www.upenn.edu/about/facts)给出 2025 秋在校学生 29,384 人。4 个本科学院为 7,212、1,782、401、1,841 人，共 11,236 人。12 个研究生学院合计 18,148 人。各组分别与学院合计、全校合计、全日制与非全日制合计核对。全日制本科生为 10,325 人，不能据此认定其余人均不选课。

[IR&A](https://ira.upenn.edu/penn-numbers/university-composition) 公开图表采用 University、AY 2026 筛选，标明秋季两项普查按本人主归属学院计一次。校历年选项原样保存，以全校事实表的 Fall 2025 为时间锚点。每行在 PDF 左图按位置提取中间总数，并校验两侧分量与总数相符。只保留汇总。9,989 名传统本科生加 1,247 名其他本科生，恰为全校本科人数。Standing 2,995、Associated 3,054 分别与事实表一致，共 6,049 人。学术支持人员 2,151 和博士后 1,354 另列，不并入该总数。此处没有本科任课人数、FTE 或个人可授时段。

- `facts.university` 为全校表原始人头，`undergraduate` 和 `graduate` 逐学院，`students` 按在读状态，`faculty` 保留支持人员列。各 `total` 只作核对。
- `facts.ira` 为主归属口径分类。`differences` 按键名的前项减后项，与本项目 `cds_extension.json` 2025–26 对照。全校本科较 CDS B1 多 1,247 人，与 B2 本科总数一致。IR&A 传统本科与 B1 本科数、B2 求学位数相同，尚不能从人数相等推定个体集合相同。全校研究生较 B1 多 3,954 人，全体多 5,201 人。保留差额，不逆向设定资格。
- `facts.design` 来自[设计学院概况首页](https://www.design.upenn.edu/sites/default/files/uploads/WeitzmanSchoolProfileFall2025.pdf)，时期仅据文件名。建筑、美术、设计分列主修与辅修登记。教师栏分别列出长聘及长聘轨道 54、实践及兼任访问等 17、高级讲师 9、博士后 1、讲师 126。学院未提供互斥性或人数合计，不能相加，也不把它们逐项硬对齐 IR&A 校级分类。学院页研究生数带小数，未说明转换口径，排除于上文人头核对。

每份来源记录 URL、取数日期、原文件与选中值的 SHA-256。按仓库根目录运行。在线重读需要研究依赖中的 Beautiful Soup 和 PyMuPDF。

```sh
python -m university.census.faculty_detail.extension.penn check
python -m university.census.faculty_detail.extension.penn replay
python -m pytest university/census/faculty_detail/extension/test_penn.py
```
