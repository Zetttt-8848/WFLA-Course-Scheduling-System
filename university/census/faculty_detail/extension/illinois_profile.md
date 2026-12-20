# Illinois 教学量与学籍等级

[DAIR 公布的 Campus Profile](https://dair.illinois.edu/access-data/campus-profile/) Standard Profile 可按单位和项目查看十年资料。本批仅取默认 [CSV](https://tableau.admin.uillinois.edu/views/CampusProfile/CampusProfile.csv) 的 Campus Total（XXX-XX-XXX-XXX），保留 cf.YearLabel 2017–2018 到 2026–2027。每期 57 个预选项目，共 538 个有值位置。2026–2027 有 32 个项目未返回，不将此前数值沿用到本期。

| 统计期 | 本科 | Freshmen | Sophomores | Juniors | Seniors | 非学位或第二学士 | Undergrad Class Sections |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025–2026 | 38,572 | 6,054 | 8,873 | 9,678 | 12,957 | 1,010 | 8,042 |
| 2026–2027 | 39,393 | 5,657 | 8,956 | 9,939 | 13,905 | 936 | 8,103 |

等级按校方分类，不能改读成入学后第几年。另列的第二专业或辅修不加入人数。本表不含专业与等级联合分布。

## 教学口径

[DAIR 常见问题](https://dair.illinois.edu/about-dair/frequently-asked-questions/)说明一个教学单位（IU）等于一个学生学分时，课程注册与 IU 以该学期统计截点为准。多组件按上课时长分配，同一班多教师按负责比例分配。开课与支付是两种归属。课程级别、所教学生层级及教师岗位各有独立分母。

2025–2026 的 6447 Undergrad IUs 为 1,285,753，100 到 400 级课程的 IU 之和与其一致。Who is teaching 下 6351–6353 将 Undergrad IUs 分为 Faculty、Grad asst、Spec Faculty，分别为 28.7%、21.1%、50.3%。三项合计 100.1%，保留原精度。同年 6160 Undergrad Paid IUs 为 1,213,472，5620 所教本科生 IU 份额为 68.5%。这几组数不能直接相乘。6690 的 5,983 个 Faculty-taught cls sectns 未注明本科专属，不能除以 6500 的 8,042。6500 也无法由 100 至 400 级全年班次数相加还原，保留原项目名和期别。

职类同属独立汇总。2025–2026 全资金口径 1620 Specialized Faculty 有 1,330 人，对应 1420 为 1,093.45 FTE。其中 Teaching Faculty 314 人、308.80 FTE。3210–3290 是州资金口径，年化 Faculty 为 1,590.10 FTE，Instructional FTE 份额 39.1%，另列论文指导 5.9%。这些份额不能直接给出本科实际授课人数或课表中可用的教师工时。

## 复现与字典

~~~sh
python -B -m university.census.faculty_detail.extension.illinois_profile check
python -B -m university.census.faculty_detail.extension.illinois_profile replay
python -B -m pytest university/census/faculty_detail/extension/test_illinois_profile.py -q
~~~

[汇总 JSON](illinois_profile.json) 的 items 按 Item 代码列明原标签，空白字符统一为单空格。facts 为期别 × 项目。units 中百分数以 0.1 个百分点为 1，FTE 以 0.01 为 1，其余为原表人头、项目记录、教学单位或班次数。空值表示本期没有返回相应项目。sources 包含官方地址、查阅日、响应与所选值摘要。progress_rows() 只报告校级参考证据。

visible_minus_reference 比较可见分项和与报告值，均保留符号。3701 / 3711 / 3721 / 3731 / 3741 对 4100，七类专项教师人头对 1620、对应 FTE 对 1420，五档班次对 6535，100 至 400 级教学量对 6447，有数各年均完全吻合。all、100_level、undergrad 是三组教师份额之和减 100%，容差 0.1 个百分点。五档课程 IU 之和减 5200 在 −1 至 +3 之间，6160 + 6170 减 6140 在 +2 至 +14 之间，差因未核实，不直接当作舍入或补齐。
