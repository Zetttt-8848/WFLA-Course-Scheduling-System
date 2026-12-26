# NYU Tandon 进入二年级时的已申报专业人数

[学院公开入口](https://engineering.nyu.edu/about/assessment-and-institutional-research/abet-graduation-retention-and-enrollment)的[第二年留校图](https://opendata.nyu.edu/t/Guest/views/ABETRetentionandGraduation/ABET2ndyrretention.pdf?:showVizHome=no)同时给出专业人数和部分留校百分比。这里只取六组本科专业各五届的二年级人数。横轴 2018–2022 指**入学秋季**，夏季新生并至当秋，限首次入学、全日制，且到第二学年已申报 ABET 认证项目的学生。校方示例明确 2014 秋入学、2015 秋进入项目、2016 秋再回同项目才计作留存。这里未用留存率反算任何人数。

|入学秋季|按定义推得的第二个秋季|六组原图人数之和|能与独立项目普查逐名对照的组数|
|---|---|---:|---:|
|2018|2019|229|0|
|2019|2020|211|5|
|2020|2021|228|5|
|2021|2022|218|5|
|2022|2023|231|5|

保留原图专业标签。本表第 4 项显示 BS Electrical & Computer E..，与[项目普查表](tandon.md)的截断字符串不一致，不猜测二者相等。六组人数之和仅用于核验行列。没有全体二年级、入学时未申报、转学、后续跨专业或跨组去重人数。

`second_year_rows()` 保留 30 个专业与入学届别组合。`matched_census_rows()` 保持 30 行，20 行按完整同名与第二秋季附上项目普查数，5 行名称截断，5 行无同期同名普查。即使匹配，两个分母仍分开输出。2022 秋入学的 BS Computer Engineering 有 39 人符合二年级定义，2023 秋该项目普查有 224 人。不能把两数之差分配到其他年级、推算转学或当作选课申请量。`progress_rows()` 按入学届别给出五行摘要。

用 `python -m university.census.faculty_detail.extension.tandon_cohort check` 离线核验。换 `replay` 可用 Beautiful Soup 和 PyMuPDF 核验公开入口与 PDF。取数先按每个数字的横坐标对应秋季年份，复核图形高度。电机工程 2019 入学届对应的 7 在 PDF 文本流中出现在 2022 柱标签之后，按位置读回，避免错配。PDF 的生成时间可变化。见 `test_tandon_cohort.py`。
