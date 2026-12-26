# UVA Engineering 本科专业 × Enrollment Year × 修读状态

**仅有校方公开索引证据。** 2026-12-26 读取 [Undergraduate Enrollment and Graduates](https://engineering.virginia.edu/undergraduate-study/current-undergrads/degree-information/undergraduate-enrollment-and-graduates)、[Facts at a Glance](https://engineering.virginia.edu/about-our-school/facts-glance) 及以下学校原 PDF 的公开检索表格。直接获取摘要页和 CS 文件时收到 403，停止直连。未获取各原始文件字节，raw_sha256 为空。只保留可见汇总数字，不声称此版可自动重新获取。

每份 PDF 读取第 1 页 Enrollment Year 2nd、3rd、4th 和 Undergrad Total 的 FT、PT 两行。保留最近三个已公布学年的分项，MSE 可见两年。每表最后一列另存当年学士授予数，只用于核对年度，不把学位计入学籍人数。来源键与专业完整名称一一对应，详见 [JSON](virginia_engineering.json) 的 programs。

[Aero](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/Aero%202018-2025.pdf)、[BME](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/BME%202018-2025.pdf)、[ChE](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/ChE%202018-2025.pdf)、[Civil](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/Civil%202018-2025.pdf)、[CPE](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/CPE%202018-2025.pdf)、[CS](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/CS%202018-2025.pdf)、[EE](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/EE%202018-2025.pdf)、[EngSci](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/EngSci%202018-2025.pdf)、[MSE](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/MSE%202018-2025.pdf)、[MechE](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/MechE%202018-2025.pdf)、[Systems](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/Systems%202018-2025.pdf)。

| 学年 | 已见专业 | 报表 FT 合计 | 报表 PT 合计 | 有数值的年级格 | 组内差额 |
| --- | ---: | ---: | ---: | ---: | --- |
| 2022–23 | 10 | 2,207 | 67 | 59/60 | Civil PT 三年级原文横线 |
| 2023–24 | 11 | 2,367 | 28 | 66/66 | BME FT 的分项少 1，CPE FT 的分项少 4 |
| 2024–25 | 11 | 2,344 | 25 | 62/66 | Civil PT 二、三年级空白，CPE PT 二、四年级空白 |

上述为专业表各行相加，学校没有提供跨专业去重证明。空格、横线及算术差异全部保留。complete_reconciled 仅在同一专业学年 FT 或 PT 的三项都明确，且等于官方对应小计时为真，共 59 行、177 格。此标志不表示已取得原始文件或已知独立人数。

**两个不能直接联排的口径。** 摘要页 10 个专业的 Fall 2025 合计 1,683，数值分别与 2024–25 学年对应 FT 加 PT 相同。CS 单列 Fall 2024 为 809，等于 2023–24 学年 FT，另有 PT 19。CS 2024–25 年度表则为 FT 672、PT 14。摘要页末还同时提到 Fall 2024 与 2025-11-07 统计日。两层保留各自明示时期，不按相等的数值将年度改为秋季。摘要标注的 11 个学士授予数分别对平对应学年。

该摘要说明一年级尚未定专业，另列 Undeclared 725 但该行未列年份。Facts at a Glance 在 Class of 2030 标题下列 First Year 725、New Transfer 130。无法证明与 Undeclared 口径一致，不互相替代，不假设转入年级。Facts 另列 BS 3,102、Computer Science BA 414、Faculty 268、Tenured/Tenure-Track 192，未标招生统计学期或当期实际教授本科人数。BA 不并入工程 BS 路径，师资不作为可用课时。

`python -m university.census.faculty_detail.extension.virginia_engineering check` 离线核对转录摘要和算术。切换 `rows` 可导出逐格记录。rows() 不含学位或学年合计行，reported 是重复出现的原 FT 或 PT 小计，不能逐格累加。headlines() 与 progress_rows() 分列学期、学年及未标日期视图。只能用作历史学籍的有限校准，不能凭此推算当期真实志愿。
