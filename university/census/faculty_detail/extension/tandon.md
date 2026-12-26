# NYU Tandon 本科工程按项目普查

[学院入口](https://engineering.nyu.edu/about/assessment-and-institutional-research/abet-graduation-retention-and-enrollment)公开嵌入[ABET Census Enrollment 图](https://opendata.nyu.edu/t/Guest/views/ABETRetentionandGraduation/ABETCensusEnrollment.pdf?:showVizHome=no)。数据源为 NYU Student Information Systems，说明按 Tandon 普查日后更新。默认图在 2026 年 12 月读取得到 2020–2024 年五个秋季。每次导出的页面时间戳会刷新，不能据此把人数移至 2026 年。

|维度|含义|
|---|---|
|列|秋季普查年份，未分入学届别或学籍年级|
|面板|图上六个 BS 项目标签。第 4 个只显示 BS Electrical & Computer ..，不并入计算机工程或电机工程|
|数值|校方标记的项目内学生人数。各面板人数之和依次为 1183、1223、1240、1258、1326，供校验提取。未核跨组去重，不代替 Tandon 本科总人数|

运行 `python -m university.census.faculty_detail.extension.tandon check`。改用 `replay` 时通过 Beautiful Soup 核查公开图表地址，并用 PyMuPDF 读取默认 PDF。以各柱下方的秋季年份为位置基准，逐项匹配印刷数字，再核对矩形高度与百人刻度。不根据柱高估算人数。原文件指纹和选定字段指纹分开保留，未归档图像、个人或敏感分类。

`census_rows()` 给出 30 行原标签、截断标记、学期、人数和网址。`standing` 和 `demand` 保持未知。`progress_rows()` 生成五行摘要。测试见 `test_tandon.py`。
