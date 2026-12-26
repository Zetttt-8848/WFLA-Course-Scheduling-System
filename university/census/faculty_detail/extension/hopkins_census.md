# JHU 工程学士秋季专业与学籍等级

以本地学位目录中 Whiting 工程学院的 12 个全日制住校 Bachelor of Science 项目页面为查找范围，逐名校验目录键。10 页在 Enrollments and Graduates 下提供标明秋季普查的年级表，2 页无这一格式的表。只在计算机科学页明确看到限第一主修的脚注。其余九个专业保留原口径，不假定第一主修、学位之间不重叠或跨专业可加。

## 2025 秋及最早可见学年

|专业及来源|可见秋季|First-Year|Sophomore|Junior|Senior|原专业总数|
|---|---|---:|---:|---:|---:|---:|
|[Applied Mathematics and Statistics](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/applied-mathematics-statistics/applied-mathematics-statistics-bs/)|未找到该表|—|—|—|—|—|
|[Biomedical Engineering](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/biomedical-engineering/biomedical-engineering-bachelor-science/)|2018 起，缺 2019|106|97|115|106|424|
|[Chemical and Biomolecular Engineering](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/chemical-biomolecular-engineering/chemical-biomolecular-engineering-bachelor-science/)|2017 起|100|108|88|93|389|
|[Civil Engineering](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/civil-engineering/civil-engineering-bachelor-science/)|2016 起|8|13|10|3|34|
|[Computer Engineering](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/electrical-computer-engineering/computer-engineering-bachelor-science/)|2017 起|14|17|15|16|62|
|[Computer Science](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/computer-science/computer-science-bs/)|2017 起|61|96|111|130|398|
|[Electrical Engineering](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/electrical-computer-engineering/electrical-engineering-bachelor-science/)|2017 起|26|36|33|21|116|
|[Engineering Mechanics](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/mechanical-engineering/engineering-mechanics-bachelor-science/)|2014 起|4|4|4|2|14|
|[Environmental Engineering](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/environmental-health-engineering/environmental-engineering-bachelor-science/)|2016 起|5|7|4|10|26|
|[Materials Science and Engineering](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/materials-science-engineering/materials-engineering-bachelor-science/)|2016 起|9|14|16|19|58|
|[Mechanical Engineering](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/mechanical-engineering/mechanical-engineering-bachelor-science/)|2014 起|82|60|69|64|275|
|[Systems Engineering](https://e-catalogue.jhu.edu/engineering/full-time-residential-programs/degree-programs/civil-engineering/systems-engineering-bachelor-science/)|未找到该表|—|—|—|—|—|
|十项相加供核对|2025|415|452|465|464|1796|

表格中的横线表示没有该项表格，非 0。时间轴含 2014–2025 年间共 97 个专业学期。388 个原年级位置中有 3 个源表短横，分别为土木 2018 一年级、工程力学 2020 二年级和 2021 三年级。未用同行总数补零。土木 2019 四项为 1、3、10、6，合计 20，公布 19。上述四个专业学期的全部 16 格均不用于分层校准，余下 372 格逐项合计与原表一致。生物医学工程 2019 整行未见。

## 与院系口径对照

`compare_cs()` 将同一项目的[计算机系主修学年表](hopkins_cs.md)按标记起始年与秋普查并排，不假定快照相同。2017–2025 九个可比起始年中只有 2024 和 2025 四项与原总数全部相同。2023 秋四项 97、128、144、146 共 515，学年表的四项和为 554，刊载总数 449。保留三个量各自的来源。2026–27 学年表有数，未找到 2026 秋同口径独立普查，不用其代替。

## 重读

- `rows()` 按学期、专业键、年级返回原格。每行 `total` 是该专业学期的同一校方总数，切勿按格重复加总。原值 `count` 与可作同口径边际的 `usable_count` 分列。仅当 `first_major_only` 为真才有明确的第一主修限定。所有新生入学年、转学身份和个人选课量均未知。
- `python -m university.census.faculty_detail.extension.hopkins_census check` 离线检查目录、缺格、表内算术与选定字段指纹。改用 `replay` 可通过 Beautiful Soup 顺序重读上述 12 个公开页面，比较数据和文件指纹。测试见 `test_hopkins_census.py`。每个有数秋季给出一条 `progress_rows()`。
