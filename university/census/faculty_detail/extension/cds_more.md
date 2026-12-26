# CDS B1 余下十校对照

与 [31 校同表](cds_entry.md) 的四类入学身份、两种时制相同，但年份、资料状态分别标注。按校域名和年份调用 `rows(school_id, year)`，无分项时只返回空格。独立 `progress_rows()` 输出本批十条。`inventory()` 并列显示 41 校的证据状态、总数和已确认的分类。**首次入学与其他一年级均不说明专业、课程、完整四年级人数或个人学分。**

|校方 B1 原件|口径期|本科合计|八格中缺项|
|---|---|---:|---:|
|[Brown](https://tableau.brown.edu/t/PublicContent/views/CommonDataSet/B-Enrollment.pdf?%3AshowVizHome=no)|2025 秋|7,951|0|
|[Harvard](https://oira.harvard.edu/files/2026/07/CDS_2025-2026.pdf#page=3)|2025 秋|6,738|3|
|[Johns Hopkins](https://oira.jhu.edu/wp-content/uploads/2025-2026-CDS-Johns-Hopkins-University-v2.pdf#page=4)|2025 秋|6,354|2|
|[MIT](https://ir.mit.edu/projects/2025-26-common-data-set/)|2025 秋|4,561|4|
|[NYU](https://www.nyu.edu/content/dam/nyu/institutionalResearch/documents/cds-2025-2026/CDS%202025-2026%20FINAL%28including%20G%20July_2026%29.pdf)|2025 秋，仅早先 B1 合计|29,471|8|
|[Chicago](https://data.uchicago.edu/files/2026/08/CDS_2025-2026_to_publish-1.pdf#page=3)|2025 秋，页眉冲突|7,453|3|
|[Irvine](https://sites.uci.edu/irap/files/2026/05/2025-26-CDS-PDF-Upload.pdf#page=5)|2025 秋|30,260|2|
|[UNC Chapel Hill](https://oira.unc.edu/wp-content/uploads/sites/297/2026/06/CDS_UNCCH_2025-26_20260615.pdf#page=3)|2025 秋|22,007|0|
|[Boston College](https://www.bc.edu/content/dam/bc1/offices/irp/ir/cds/Boston_College_CDS_2024-2025_Final.pdf#page=3)|2024 秋|9,654|5|
|[Virginia](https://api.sites.provost.virginia.edu/assets/285/CDS_2024-2025_508.pdf#page=3)|2024 秋|17,901|0|

- **分期。** 41 校里 38 校在 2025–26 版取得部分或全部细分，BC 与 Virginia 只用 2024 秋。两者 CDS 合计减同年 [IPEDS](../../institutions.json) 依次为 −660、+16。BC 校页[另列 Messina 与 Woods](https://www.bc.edu/bc-web/sites/common-data-set.html)，不直接相加去填差额。Chicago B1 提示 2025 年，页眉 2024–25，保留标志。与上一批合并后，在各校各自期别、版本下，24 校八格均有数，328 个位置取得 272 个数字。未合成同一年全体。
- **重读。** 八份可自动核对。Brown 只列两个小计，按时制相加并与报表总数及上期重读记录核对。MIT 的横杠与 Irvine 的空白均留空。Brown 与 MIT 动态输出会改变字节，复核选定值。UC 系统数与 Irvine B1 全体及学位合计都为 30,260。Irvine 的原表其他学分生仍无明示数字。除明确标期外，不把秋季校定日或 10 月 15 日任选口径简化为单个统计日。
- **人工复核边界。** JHU 由官网公开 PDF 第 4 页可读文本核对后转录。全日制四项 1,389、3、4,229、58，共 5,679。非全日制前两项空，其余为 30 和 645，共 675。采集器未能直接读取这一原件，在线重读跳过该校，未填写原始摘要。NYU 本次公开 PDF 请求未返回可读内容，沿用 [早先独立 B1 合计](../../review.json) 中 28,283 和 1,188，逐类仍空。两校以不同状态保留。JHU 与 NYU 均不计入本批自动重读学校。

```powershell
python -B -m university.census.faculty_detail.extension.cds_more check
python -B -m university.census.faculty_detail.extension.cds_more replay
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_cds_more.py
```

复跑需 PyMuPDF 与 BeautifulSoup，可加 `--school mit.edu` 仅重读一校。没有可直接访问的复跑源不会列为该参数可选项。
