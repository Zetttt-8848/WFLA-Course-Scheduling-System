# Yale College 高年级专业登记

[校方 OIR W045](https://oir.yale.edu/data-browser/student-data/degrees/junior-and-senior-majors-gender-w045) 给出 Junior 和 Senior **合并**的秋季专业登记。取该报告 PDF 第 1 页明确列明的 2024、2025、2026 秋季，用同页 CSV 逐专业读取，与六个学科分部及总计核对。两种格式同属 W045，不能视为两次独立调查。

| 秋季 | 专业登记项 | Computer Science | Economics | Computer Science & Psychology |
|---|---:|---:|---:|---:|
| 2024 | 3,967 | 241 | 448 | 9 |
| 2025 | 3,843 | 242 | 438 | 14 |
| 2026 | 3,855 | 182 | 444 | 11 |

报告末页说明包括第一及第二专业，不计休假和未付费离校的学生，学硕联合项目按所在系完整计入。跨分部的专业由校方均分。例表中的 Computer Science & Psychology 在 2026 秋季给 Engineering 和 Social Sciences 各 5.5 项，计 11 项。它和 Computer Science 分列。没有把联合专业再次并入其组成专业。无法据此区分两个年级、第一与第二专业或估计独立人数。

[数据](yale_majors.json) 按 **半个专业登记项** 为整数单位。facts.CSV 是年 × Division × Department 的数值，每年 119 个报告位置，按精确名称共 99 个 Department，其中 20 个横跨分部。只保留合并数。先要求每一位置原表两列都在，再做相加，显式零仍为零。facts.PDF 是各分部和原表 Total，逐年均相符。checks 的 major_records 已换算为完整登记项，其余字段为位置数、标签数及跨分部标签。不得把表内合计与分部行再次相加。年度资料来自校方公开下载，不提供个人记录或排课需求。

~~~sh
python -B -m university.census.faculty_detail.extension.yale_majors check
python -B -m university.census.faculty_detail.extension.yale_majors replay
python -B -m pytest university/census/faculty_detail/extension/test_yale_majors.py -q
~~~

重放需 PyMuPDF。来源索引用校方公开页的 Download as PDF 和 Download as CSV 区分两个文件。progress_rows() 每年仅返回一条合并年级的真实局部证据。
