# Notre Dame 工程本科二至四年级公开统计

[可重读选值](nd_engineering.json)取自七个院系认证页八张培养项目表。原表用学年，不指定 Fall 或 Spring 截点。只抽取 2023–24 到 2026–27，与[全校目录及 CDS 比较](college_units.md)分开。每格多个数时依次为二、三、四年级，单数为三个年级合计。空缺表示该表未给出该学年。

|项目和校方表|2023–24|2024–25|2025–26|2026–27|
|---|---:|---:|---:|---:|
|[Civil Engineering](https://ceees.nd.edu/undergraduate/program-outcomes-and-performance-criteria/)|114|113|—|—|
|[Environmental Engineering](https://ceees.nd.edu/undergraduate/program-outcomes-and-performance-criteria/)|38|36|—|—|
|[Aerospace Engineering](https://ame.nd.edu/undergraduate/aerospace-engineering-accreditation/)|52 / 58 / 37|65 / 42 / 55|—|—|
|[Mechanical Engineering](https://ame.nd.edu/undergraduate/mechanical-engineering-accreditation/)|95 / 114 / 122|105 / 109 / 123|—|—|
|[Computer Science](https://cse.nd.edu/undergraduate/computer-science-accreditation/)|428|375|—|—|
|[Computer Engineering](https://cse.nd.edu/undergraduate/computer-engineering-accreditation/)|62|71|—|—|
|[Electrical Engineering](https://ee.nd.edu/undergraduate/accreditation/)|47 / 38 / 47|75 / 48 / 41|82 / 72 / 50|87 / 84 / 73|
|[Chemical Engineering](https://cbe.nd.edu/undergraduate/accreditation/)|212|—|—|—|
|已报告项目数|8|7|1|1|
|仅限已报告项目的二至四年级相加|1,464|1,258|204|244|

各列所含项目不同，合计不可计算在读趋势，也不能解读为学院唯一人数。四年共 17 行有值，其中 8 行分开列年级，9 行仅有合计。未列的一年级、其他年级、重复专业、秋季时点和课程选择均未知。毕业数单列，原表空白或横线保留为空，不与在读数相加。2025–26 学年学校目录列工程学院 1,484，同一学年本组只取得 EE 204 的分层数，不能据此把差额分到其余专业。

`rows("2026-27")` 每学年固定返回八个项目。以 `published` 筛已报告项，再以 `reported_years` 区分 `separate` 与 `combined`。只有前者可作为年级边际。分项和 `years_2_to_4` 合计同属一群，不能二次计入。程序核对源标题、表头、学年列、毕业列、逐年分项小计和证据摘要。

```powershell
python -B -m university.census.faculty_detail.extension.nd_engineering check
python -B -m university.census.faculty_detail.extension.nd_engineering replay --group ee
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_nd_engineering.py
```

去掉 `--group ee` 可串行重读全部七页。离线核验使用标准库，重读另需 BeautifulSoup。
