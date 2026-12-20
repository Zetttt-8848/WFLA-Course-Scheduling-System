# MIT 班次规模和专业登记的独立复核

[MIT Institutional Research 2025–26 CDS](https://ir.mit.edu/projects/2025-26-common-data-set/) 的 I3 统计秋季有求学位本科生为学分选修的授课班和另行排课的小组。交叉挂牌只计一次，排除远程、非学分、个别指导等不合条件的课。小组包括实验、习题课、讨论等，单独统计。同一人可参加主课和附属班，两行不能相加当独立人数。

| 秋季 | 授课班 | 附属班 |
|---|---:|---:|
| 2021 | 1,018 | 278 |
| 2022 | 1,024 | 266 |
| 2023 | 1,110 | 269 |
| 2024 | 1,098 | 271 |
| 2025 | 1,162 | 272 |

每年两张表均按 2–9、10–19、20–29、30–39、40–49、50–99、100 及以上七个规模档读取。各档班数之和需等于同表总数。`facts[年份].tables` 为网页表格序号，起于 1，`values` 依原列顺序保存分档和总计。`controls` 另列按每档人数端点乘班次数得到的选课人次界。2025 秋授课班至少 18,638 人次、附属班至少 4,802 人次，两个末档分别有 41、3 班，因此都没有仅由分档推出的有限上界。这些数字可能包括研究生。它们不能给出某一门学科的注册人数、学分或开放席位。

## 2026 秋复核

复跑同步重读注册处[主专业及年级](https://registrar.mit.edu/statistics-reports/enrollment-statistics-year)、[第二专业](https://registrar.mit.edu/stats-reports/double-major)、[合计核对](https://registrar.mit.edu/stats-reports/majors-count)。每份第一张完整表的摘要和重新解析的数值，须逐项匹配原有 [mit_enrollment.json](../../mit_enrollment.json)。原始 48 个主专业代码与 42 个第二专业代码沿用此前归档，不复制到本批，也不重复产生进度。五档年级 1,131、1,175、1,095、977、88 人共 4,466 人。二年级中 6 人尚未指定专业。第二专业 379 次，登记合计 4,845，不能据此多生成 379 名学生。

MIT 的 Course 专业归属与 Subject 单科选课不同。[数据仓库公开字典](https://web.mit.edu/warehouse/metadata/tables/star/subject_enrollment.html)描述的明细属敏感资料。[汇总视图字典](https://web.mit.edu/warehouse/metadata/fields/subject_enrollment_summary.html)也有个人识别字段。这里只核公开说明，未访问记录。[EECSIS](https://eecsis.mit.edu/)与[在线课程平台](https://openlearning.mit.edu/mit-faculty/teaching-with-residential-mitx)均未提供本批可核的 2026 秋公开、完整、按课号及年级分列的校内学分选课表。2025 秋 I3 不平移为 2026 年数据。

```sh
python -m university.census.faculty_detail.extension.mit_classes check
python -m university.census.faculty_detail.extension.mit_classes replay
python -m pytest university/census/faculty_detail/extension/test_mit_classes.py
```

在线重读需要 Beautiful Soup。若注册处默认页切换到下一学年，检查会停止，应核正归档链接后另存版本。
