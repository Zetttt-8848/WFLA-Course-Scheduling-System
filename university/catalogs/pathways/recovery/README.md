# Undergraduate directory 16 · Nine program identities

[Review all nine IDs](review.csv) · [Five entries without undergraduate credit](remaining.csv) · [Term witnesses](terms.csv) · [41-school counts](coverage.json) · [Source manifest](sources.json) · [Prior release](../reach15/)

**One current and three historical program links were recovered.** The fixed directory contains 4,332 admissions IDs. Across editions, 4,327 now have some curriculum evidence. The count of current links among older releases has not been established. No campus-wide feasibility outcome follows from these links.

| Evidence scope | Linked IDs | Named course lists | Sample curricula | Sample with year and code | Same sample with codes in years 1–4 |
|---|---:|---:|---:|---:|---:|
| Release 15 | 4,323 | 3,070 | 1,416 | 1,069 | 611 |
| New · 2026–27 | 1 | 1 | 0 | 0 | 0 |
| New · 2025–26 | 2 | 2 | 2 | 2 | 0 |
| New · 2008–10 | 1 | 1 | 1 | 1 | 1 |
| Release 16 · mixed editions | 4,327 | 3,074 | 1,419 | 1,072 | 612 |

## What the published plans show

- [Penn, 2026–27](https://catalog.upenn.edu/undergraduate/programs/middle-eastern-languages-cultures-hebrew-judaic-studies-ba/middle-eastern-languages-cultures-hebrew-judaic-studies-ba.pdf) identifies the exact Hebrew and Judaic Studies BA concentration for students entering in fall 2026 or later. The minimum of 34 CU comprises 20 general or free, 6 language or placement-based replacement, 2 breadth and 6 concentration CU. The eight terms total 34 CU. They show no course numbers. Under the [Penn counting rule](../penn/), these loads do not earn a sample credit. Optional honors courses and cross-listed aliases do not add required units.
- [Carnegie Mellon, 2025–26 degree index](https://coursecatalog.web.cmu.edu/previous/2025-2026/degreesoffered/degreesoffered.pdf#page=2) lists the Applied Multilingual Studies BA and both Social and Political History degrees. The [language department](https://coursecatalog.web.cmu.edu/previous/2025-2026/schools-colleges/dietrichcollegeofhumanitiesandsocialsciences/departmentoflanguagesculturesappliedlinguistics/departmentoflanguagesculturesappliedlinguistics.pdf#page=1) gives 108–114 major units and a sample for years three and four. The [history department](https://coursecatalog.web.cmu.edu/previous/2025-2026/schools-colleges/dietrichcollegeofhumanitiesandsocialsciences/departmentofhistory/departmentofhistory.pdf#page=2) specifies 93 major units. The BS typically focuses 45 of those units on science, medicine or technology. Its [sample](https://coursecatalog.web.cmu.edu/previous/2025-2026/schools-colleges/dietrichcollegeofhumanitiesandsocialsciences/departmentofhistory/departmentofhistory.pdf#page=3) has no numeric anchor in year two. The [2026–27 index](https://coursecatalog.web.cmu.edu/degreesoffered/degreesoffered.pdf#page=2) lists other titles. No current equivalence or discontinuation is inferred.
- The [Carnegie Mellon archive](https://coursecatalog.web.cmu.edu/previous/) links the [2008–10 Mathematical and Statistical Sciences BS](https://coursecatalog.web.cmu.edu/previous/0810_catalog.pdf#page=101). The 360-unit degree required eligibility at both colleges. Each of its eight example terms has an identifiable course. Applicability is restricted to the archived edition.

[Structured facts](records.json) retain selected requirements and conditions. Each sample term shows at most one course also identified in its own requirements. A blank means no witness was selected. Other classes and alternatives may appear in the source. These examples do not establish actual enrollment, difficulty, sections, travel feasibility or student demand.

## Why five IDs remain

| Directory entry | Disposition on 2026-12-29 |
|---|---|
| Cornell Business Analytics | [BANA-MS](https://catalog.cornell.edu/programs/business-analytics-bana-ms/business-analytics-bana-ms.pdf) is explicitly graduate. Its ID stays in the fixed denominator. |
| Emory BS/MS | [BS/MS](https://apply.emory.edu/academics/degrees-programs/bsms-environmental-sciences-and-environmental-health) and [another ID](https://apply.emory.edu/academics/degrees-programs/public-health-environmental-sciences-and-environmental-health) led to the [same BS/MPH](https://sph.emory.edu/degrees-programs/dual-degree/bs-mph-environmental-sciences-environmental-health). The first title conflicts with its recorded degree field. No second master's program is credited. |
| Illinois Urban Planning | The [index on pages 13–14](https://catalog.illinois.edu/degree-programs/undergraduate_index/undergraduate_index.pdf#page=13) points two titles to the [Sustainable Design BS and Art & Design MFA](https://catalog.illinois.edu/undergraduate/faa/sustainable-design-bs-art-design-responsible-innovation-mfa/sustainable-design-bs-art-design-responsible-innovation-mfa.pdf). Only the matching title can support that degree. |
| Illinois Agricultural & Biological Engineering Sciences | [ACES lists a BS](https://catalog.illinois.edu/degree-programs/undergraduate_index/undergraduate_index.pdf#page=1). Its destination specifies [two degrees over five years](https://catalog.illinois.edu/undergraduate/eng_aces/agricultural-biological-engineering-bs-agricultural-engineering-agricultural-science-bsag/agricultural-biological-engineering-bs-agricultural-engineering-agricultural-science-bsag.pdf) with a different title. |
| Illinois Art & Design | The [BFA entry](https://catalog.illinois.edu/degree-programs/undergraduate_index/undergraduate_index.pdf#page=2) led to [Art Undeclared](https://catalog.illinois.edu/undergraduate/faa/art-undeclared/art-undeclared.pdf). The first-year curriculum precedes declaration of a specific major. |

## 复算与限制

2026 年 12 月 29 日逐项核查上版保留的九个 ID。新增的当版关联只有宾大一项。卡内基梅隆三项仅计入历史资料。各校原始分母、空值和未核准的冲突保留。报告不含个人请求或全校排课正式验收数据。第一列核查 41 校，其余各列核查 35 校。同一专业可能有多个招生入口，各列不能相加。当前学校规则仍需按学生入学届别核准。

```sh
python -m university.catalogs.pathways.recovery.coverage --full
python -m university.catalogs.pathways.recovery.coverage --school cmu.edu --reviewed-only --period historical
python -m university.catalogs.pathways.recovery.coverage --school upenn.edu --added-only --period current
python -m unittest university.catalogs.pathways.recovery.test_recovery
```

`--bundle NEW_DIR` 在新目录重建四份派生表。默认离线复算核对原始 ID、校级增量、各版适用期和学分。全量模式逐一重放历版来源。可选 `--raw DIR` 使用 PyMuPDF 1.28.2 严格核查 11 份 PDF 的 23 页、1 份 HTML 和两条重定向记录，包含 PDF 表格列位置和校方链接。文件按 [sources.json](sources.json) 的键与扩展名保存，如 `cmu08.pdf` 和 `emory_rollins.html`。另需 `emory_bs.meta` 和 `emory_alt.meta`，分别是两条 Emory 入口当次 HTTP 响应记录，JSON 字段为 `url`、`when`、`status`、`location`。也可传入键到本地文件路径的 JSON 映射。原始文件、路径与浏览器记录不分发。校方动态页面和后续版本可能无法逐字节重现，变更需重新核查。原文复核和离线计数核对共用同一批资料，不能视为第二次独立采样。
