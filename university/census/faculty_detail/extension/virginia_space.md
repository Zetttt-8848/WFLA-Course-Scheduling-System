# UVA Arts & Sciences · 历史班级规模与教室容量交叉表

校方公开的 [Strategic Space Study Playbook 第 22 页](https://as.virginia.edu/sites/as.virginia.edu/files/inline-files/UVA%20Arts%20%26%20Sciences%20Study_DRAFT%20Report_05-11-2023%20%281%29_0.pdf#page=22) 记录了 2021 年 Arts & Sciences 的课堂规模。该页与[第二张分布图](https://as.virginia.edu/sites/as.virginia.edu/files/inline-files/UVA%20Arts%20%26%20Sciences%20Study_DRAFT%20Report_05-11-2023%20%281%29_0.pdf#page=23)均标有 DRAFT。范围包括 College 与 Graduate School，未给本研分表、具体学期、逐课班号、同一时刻需要的房间数或学生名单。只能作历史排课资源分布参考。

## 两张图的独立校验

1. 先按第 22 页纵向教室容量、横向登记人数，逐格读取 172 个明确显示正整数的格子。前 20 档按 10 分组，后 6 档按 50 分组。登记人数一列另有 Null 标记，未给可核数量，未抄成零。其他无标签格子也未创建原始数值。
2. 第 23 页分别按同样的 26 档读取不同教室数与课程排用数。后者按全列与第 22 页纵向加总对照，**26 列全部相符，合计 2,867 条课程排用**。例如登记 11–20 人的课程排用数为 1,189。图中另举一门 78 人、236 座房间的例子，对应 71–80 × 201–250 的唯一正数。
3. 第 23 页教室数量合计 **191**，其中 52 间是 11–20 座。房间可重复使用，不能用 1,189 减 52 计算房间缺口。不可把人次、课程排用数、房间数及唯一学生数混为同一分母。

### 在整数区间上可以确定什么

每格只知道登记人数 [a,b] 和房间容量 [c,d]，比较 b/c 和 a/d。下表不使用组中点。第 22 页对 80%–100% 有理想占用区间标示，这里按端点独立再算。该区间仅用来描述历史资料。

|由两端点能确定的登记人数 / 容量|课程排用数|
|---|---:|
|必低于 80%|1,071|
|必在 80%–100% 内|38|
|必超过 100%|24|
|两端点跨过至少一条界限|1,734|

这里的 24 条对应小容量房间档和更高的注册人数档，需要进一步核查。数据不能证明实际到场人数超过房间容量，未查清是否含混合教学、轮换、日期不一致或历史记录偏差。没有把这 24 条当成可接受的排课样本。

## 师资与学籍分母

- [第 17 页](https://as.virginia.edu/sites/as.virginia.edu/files/inline-files/UVA%20Arts%20%26%20Sciences%20Study_DRAFT%20Report_05-11-2023%20%281%29_0.pdf#page=17) 给出 2021–22 年 810 教师及 2021 年 560 员工 FTE。图中师生资源按不同口径展示。按学部的员工加教师标签合计 1,407，与上述两个数简单相加相差 37。按岗位堆叠图各行合计标签共 594，与 560 相差 34。Social Sciences 的有数标签 53、18、9 合计 80，图示合计 79，保留差 1。岗位分类含教学与研究及行政岗，无法据此拆出本科实际任课教师。无标签的岗位保留 null。
- [第 18 页](https://as.virginia.edu/sites/as.virginia.edu/files/inline-files/UVA%20Arts%20%26%20Sciences%20Study_DRAFT%20Report_05-11-2023%20%281%29_0.pdf#page=18) 中 2017–18 至 2021–22 的本科与一年级 Engagements 序列分列。2022–23 与 2023–24 的 1,900、2,800 按预计值单列，不能视为实际人数。2021–22 本科序列 11,603 与第 19 页 2021 年 BA/BS 图 13,191 相差 1,588，二者并列，未推断为双专业或漏报。
- [第 19 页](https://as.virginia.edu/sites/as.virginia.edu/files/inline-files/UVA%20Arts%20%26%20Sciences%20Study_DRAFT%20Report_05-11-2023%20%281%29_0.pdf#page=19) 按学部和学位给出的逐行合计为 308、1,384、3,841、3,818。后三者与第 18 页相同标签逐个对齐，Arts 在第 18 页只有 2.1%，不按百分数反推。四个学部的本科数量加第 18 页未定专业和跨学科两个标签恰好等于 13,191，仅作算术交叉核对。图表没有说明如何处理重复专业。前十个本科专业公开标签之和 2,529，也不作独立人数。Computer Sciences 是与 Engineering 合办的项目，不增设第二个人口池。

## 复核与接口

原图通过 Poppler 按完整页面及放大区域检查，数字人工录入。没有重新发布原页或图像。纸面页码与 PDF 页码一致。脚本 `transcription()` 逐行记录第 22 页格子，点号表示没有读取量。第 23 页两个直方图独立输入。`room_bins()` 生成每个正数格的上下限及归类。`teaching_inventory()` 返回 26 档两组边际。`progress_rows()` 仅计历史参考。

```
python -B -m university.census.faculty_detail.extension.virginia_space check
python -B -m pytest university/census/faculty_detail/extension/test_virginia_space.py -q
python -B -m university.census.faculty_detail.extension.virginia_space replay
```

离线检查包含图表值、文件标识、直方图和跨页合计。联网重读需 PyMuPDF，单次约 41 MB。按整份文件的 SHA-256 与相应图像流摘要确认版本，无法自动判断原图人工辨认是否有误。若文件版本变化，程序停止，需重新核对图表。
