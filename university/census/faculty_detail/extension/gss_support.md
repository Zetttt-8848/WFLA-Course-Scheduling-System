# 教学助理资助的有限旁证 · 2024、2025 秋

本表只用于判断哪些学科有教学助理金作为主要资助方式的公开记录。**当期是否教授本科、按部门的实际任教人数、资质、可排工时及学生课程组合均未知。不得据此创建助教、工时或席位。** 只覆盖 GSS 的科学、工程和部分健康相关领域。助教的专业与其任教对象可能不同。未发表的格保持缺失，已报 0 也无法证明没有教学助理。

## 来源与范围

- [NCSES GSS 公开汇总](https://ncses.nsf.gov/explore-data/microdata/graduate-students-postdoctorates-s-e)的 [2024](https://ncses.nsf.gov/826/assets/0/files/graduate_students_postdocs_2024.zip)、[2025](https://ncses.nsf.gov/826/assets/0/files/graduate_students_postdocs_2025.zip) Excel **Support** 表。按校方报告单位在 GSS 对应的 IPEDS UNITID 与仓库 crosswalk.json 精确连接，未用相似校名合并分校。年份取 year，唯一键为 year、数值 school_id 和三位 gss_code。导出时 GSS 的 school_id 改名 gss_school_id，仓库 school_id 始终为域名。school_type_code 由原表保留，不等于本科院系。只选 hdg_code 1、2 的单元。仅有博士后项目的 3 类先确认分母为零，再排除。
- 读取 ZIP 内各年用户指南。页 4–5 说明记录量、UNITID 口径，页 11–14 为字段与代码。416 的发布名随版变动，2025 年指南第 14 页附注说明原收集名，保留两版原文名称。指南第 14–15 页指出缺项由官方插补，逐格状态不随此表发布，导出 imputed 为 null。此处使用的全是公开单位汇总，不含个人数据。
- 独立对照 [NSF 27-303 Table 1-13](https://ncses.nsf.gov/pubs/nsf27303/assets/data-tables/tables/nsf27303-tab001-013.xlsx) 工作表行 59–60、69–70、79–80 的 B/G/E 列，校验全国合计、教学助理资助和研究助理资助，含两个学历层次的控制数。原始工作表每格还对平主要机制分项及两层学历合计。全国控制不作为逐校资源。每个文件均保留读取日期和原始 SHA-256。

| 秋季 | 全国 GSS 机构 / 报告单位 / 记录 | 剔除仅博士后格 | 41 校保留格 | 资助分母 | 教学助理金为主要资助 |
| --- | --- | ---: | ---: | ---: | ---: |
| 2024 | 635 / 715 / 13,251 | 741 | 1,695 | 183,286 | 23,383 |
| 2025 | 635 / 714 / 13,394 | 748 | 1,696 | 182,090 | 23,610 |

每期覆盖 58 个 GSS 报告单位和 91 种实际出现的代码。分母为相应领域的全日制研究生计数。JSON 的 rows 每行依次为 GSS 单位 ID、学科代码、ft_tot_all_v（分母）、ft_ta_all_v（主要教学助理资助人数）。schools 按 GSS 单位 ID 索引，值依次为 UNITID、institution_id、Institution_Name、full_school_name、school_type_code。fields 提供当年原名单。全国数与控制行独立存放，不能跨表累加。

## 核验与导出

`rows(year, school_id=None)` 按上述键展开，只有原表中实际出现的单元。`comparison_2024()` 并列已有 IPEDS 岗位人数与本表主资助计数。不用其中一表补另一表缺失。CMU、Emory、UPenn 的 IPEDS 教学助理岗位缺值仍为 null。`progress_rows()` 为每校每年一行，均为 reference_only。

`python -m university.census.faculty_detail.extension.gss_support check` 离线核对。切换为 `replay` 依次下载公开汇总表和两个 ZIP（每个约 18 MB），用 openpyxl、PyMuPDF 读全国控制表和定义，标准库流式读 Support，无需保存原表。测试见 test_gss_support.py。
