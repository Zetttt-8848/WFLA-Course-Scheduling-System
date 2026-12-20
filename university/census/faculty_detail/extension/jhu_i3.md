# Johns Hopkins 历史 I3 与逐校最新可核班量档

[2022–23 官方 CDS，第 26 页](https://oira.jhu.edu/wp-content/uploads/CDS_2022-2023-3.19.24.pdf#page=26)的 2022 秋授课班七档分别为 476、734、135、75、31、59、41 班，共 1,551 班。该年题干明确纳入因疫情转为线上的课。按原档下端点计算，至少有 21,532 人次，可能含研究生。附属班分档均空，印出的总计为 0，保持未确认。

[2023 秋，第 27 页](https://oira.jhu.edu/wp-content/uploads/CDS_2023-2024_JHU_20250401.pdf#page=27)、[2024 秋，第 29 页](https://oira.jhu.edu/wp-content/uploads/CDS_2024-2025_JHU.pdf#page=29)和[2025 秋，第 34 页](https://oira.jhu.edu/wp-content/uploads/2025-2026-CDS-Johns-Hopkins-University-v2.pdf#page=34)两组表均无可读分档，合计均显示 0。原字段保存空白与总计位置，年级人数、实际班数和同比变化不能据此推断。进度仅列 2022 秋历史资料，空档年份不会以 2022 替代。

## 再核对

通过 Web 阅读官方 PDF 页面文字，2022 秋再与 Exa 对同一页的表格提取交叉核对。直接脚本下载返回 403，未取得可归档的原始字节摘要，故 `observed_sha256` 为空。`selected_sha256` 仅对选入数字计算。已将四个学年的网页文字分别通过 `verify_text` 复核。

```sh
python -m university.census.faculty_detail.extension.jhu_i3 check
python -m university.census.faculty_detail.extension.i3_latest
python -m pytest university/census/faculty_detail/extension/test_jhu_i3.py
```

本地若有合法取得的 PDF 页文本，可运行 `python -m university.census.faculty_detail.extension.jhu_i3 compare --year 2022 --text page26.txt`。输入 UTF-8 纯文本，需包含 Fall 年份、I3 标题和两组七档及总计列，按 PDF 文本顺序。2025 年需连同前一页的题干。文件不写回。

## 跨校汇总

`i3_latest.latest()` 逐域名选审阅范围内最近一份七档完整且合计为正的主班表。每校只保留一个实际秋季，附属班与主班同年，缺档时 `confirmed_subsections` 为空。整合 [38 校](sections.md)、[MIT](mit_classes.md)、[Brown](brown.md) 与本批后，41 校中 38 校为 2025 秋，2 校为 2024 秋，1 校为 2022 秋。31 校附属班也有可核分档。7 份页眉学年与题干不一致，保留 `header_year_conflict`。该覆盖数不得用作同年全校验证结果。
