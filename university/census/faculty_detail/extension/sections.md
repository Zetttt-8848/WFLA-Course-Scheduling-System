# 38 校有本科生选修的授课班与附属班

本批从各校 Common Data Set 的 I3 表获得按在班人数分档的班次数。至少有一名攻读学位的本科生为学分修读，跨目录挂牌只计一次。附属班包括分开安排的实验、习题或讨论课。定义参见同版 [MIT I3](https://ir.mit.edu/projects/2025-26-common-data-set/)。MIT 已另有[五年追踪](mit_classes.md)，不重复收入本批。

- `sections.json` 按学校域名列出统计期、PDF 页码或 Excel 坐标、来源网址、访问日期、原件与入选数据的 SHA-256。`values.sections` 和 `values.subsections` 分别按 2–9、10–19、20–29、30–39、40–49、50–99、100 及以上、总计保存原数。单位为班。表格没有逐班课号或时段。
- 38 校授课班的七档和都等于校方总数。30 校附属班同样完整。Columbia 和 Penn 未显示附属班数。Dartmouth、Notre Dame、Rice、UC San Diego、Wake Forest 和 Yale 仅附属班合计显示 0、各档留白。保留印出的 0，但不作为确认没有附属班的证据，不生成空白档的上下界。
- 36 校按 2025 秋 I3 填报说明取期。Caltech、Cornell、Tufts、UC Irvine、UCLA、USC、Wake Forest 的表页仍见 2024–25 页眉，与 2025 秋说明不一致。全部标识 `header_year_conflict`。严格同期比较应另做剔除此类来源的敏感性检查。Caltech 和 Tufts 部分字形文本编码异常，已另目视核对秋季说明；原件摘要变化时停止自动重读。
- [Boston College](https://www.bc.edu/content/dam/bc1/offices/irp/ir/cds/Boston_College_CDS_2024-2025_Final.pdf) 与 [Virginia](https://api.sites.provost.virginia.edu/assets/285/CDS_2024-2025_508.pdf) 取 2024 秋，不计入 2025 秋。[Virginia 2025–26](https://ira.virginia.edu/cds-2025-26) 改用嵌入式报表。[Johns Hopkins 2025–26 PDF 第 34 页](https://oira.jhu.edu/wp-content/uploads/2025-2026-CDS-Johns-Hopkins-University-v2.pdf) 公开文本无可核分档，直接重读返回 403，保持缺失。[Brown](https://oir.brown.edu/institutional-data/common-data-set) 另有公开 Tableau 视图，不套用本模块 PDF 版式。
- `controls` 的人次界按每档班次数乘人数端点后加总。末档非零时无有限上界。不完整行不算上下界。这些班可包括研究生，不能视作本科生单独的注册人次。同一人可修多门课，也可同时计入主班与附属班。报告分档不能推出教学容量、余座、教师工时或逐人选课。各校 CDS 自有报告范围，不能默认为物理主校区。

## 复核

```sh
python -m university.census.faculty_detail.extension.sections check
python -m university.census.faculty_detail.extension.sections replay
python -m university.census.faculty_detail.extension.sections replay --school illinois.edu --school unc.edu
python -m pytest university/census/faculty_detail/extension/test_sections.py
```

在线重读使用 PyMuPDF 和 openpyxl。每次至多并发两次下载，在单线程读 PDF；按两张表的列标题与坐标定位数字，避免文件内部文本流颠倒主班与附属班。CMU 和 UNC 共用一行列标题。UNC 的合计列位于文本流末尾，按坐标分别配回两行。对 Excel 同时核对 I3 填报年、行名及两组列名。31 校已冻结的原件从 `cds_sources.json` 和 `cds_extension_sources.json` 定位。若本地已有这两批缓存，可加 `--cache tmp/census` 优先读相同文件。其余 7 份直接下载，缓存不写回。动态工作簿允许字节重打包，所选值与标题必须复核一致。所有来源均为公开数据。
