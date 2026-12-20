# UT Austin 主归属学院 Faculty 人数

[EVPP Trends in Faculty Data](https://reports.utexas.edu/spotlight-data/faculty) 的[公开 PDF](https://iq-analytics.austin.utexas.edu/views/Stathandbookfacultydemographics/Facultydemographics.pdf?:showVizHome=no) 默认选择 Primary college、Number of faculty 及 Exclude medical school，含 2017–26 年十个秋季。校方排除 ROTC、visiting、adjoint、emeritus 和 retired 等，也明确屏蔽不足 5 的小格。

[数据](utexas.json) 中 facts 按秋季年份、校方学院或类别保存，单位为人。每年按原表 19 行，共有 162 个数字，28 个空白。空白可能是屏蔽、该期未列、分类改变或无数据，全部保留 null。2026 年 17 项可见，Engineering 为 382，Natural Sciences 为 692，Information 与 Undergraduate Studies 未列。没有构造屏蔽人数、强制补零或处理成时间趋势。整表不提供该筛选条件下的校级合计，published_total 为 null。只能用于核查单个可见分项。

代码逐年定位表头，再逐行按坐标读取，第二次用 PDF 原始文本序列核对所有非空数值。此检查能核对数字与顺序，无法独立验证全校合计或本科授课人数。progress_rows() 仅报告可见位置数量和空缺。

~~~sh
python -B -m university.census.faculty_detail.extension.utexas check
python -B -m university.census.faculty_detail.extension.utexas replay
python -B -m pytest university/census/faculty_detail/extension/test_utexas.py -q
~~~

联网重放需 PyMuPDF。
