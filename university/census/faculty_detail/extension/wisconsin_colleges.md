# UW–Madison 2026 秋本科生所在学院、学籍与注册学分

[注册处公开统计](https://registrar.wisc.edu/enrollment-reports/)的 [Distribution of Credits](https://viz.wisc.edu/views/UW-MadisonEnrollmentReport/DistributionofCredits) 可按学生所属学院筛选。本次获得八份学院结果。**402 个非合计单元覆盖 37,121 名本科生**。按学籍等级和具体学分逐单元相加，全部与[同期独立全校表](wisconsin_credits.md)的 75 格相符。学院描述学生归属，不能由此识别谁选了其他学院的课。

| 学生所属学院 | Freshman | Sophomore | Junior | Senior | 合计 |
|---|---:|---:|---:|---:|---:|
| Agricultural and Life Sciences | 424 | 967 | 1,176 | 1,338 | 3,905 |
| Business | 241 | 875 | 1,214 | 1,391 | 3,721 |
| Education | 314 | 600 | 722 | 817 | 2,453 |
| Engineering | 544 | 1,488 | 1,521 | 2,170 | 5,723 |
| Human Ecology | 199 | 507 | 755 | 883 | 2,344 |
| Letters & Science | 2,195 | 4,268 | 4,983 | 6,390 | 17,836 |
| Nursing | 185 | 330 | 242 | 340 | 1,097 |
| Pharmacy | 未列 | 未列 | 9 | 33 | 42 |
| 全校本科 | 4,102 | 9,035 | 10,622 | 13,362 | 37,121 |

Pharmacy 仅在本科过滤下有 Junior、Senior。表中缺失位置保留未知，不将临床博士、非学位学生或其他项目分配给本科四个等级。分项相加一致是一项边际校验，不能还原个人多专业和跨院注册关系。

## 取证与复核

- 前一批用画面标题 Student School/College 试读，结果和全校一样。本批确认可用的筛选字段是 School/College，另加 Student Level 为 Undergraduate。例如 [Engineering 公开 CSV](https://viz.wisc.edu/views/UW-MadisonEnrollmentReport/DistributionofCredits.csv?:showVizHome=no&School%2FCollege=Engineering&Student+Level=Undergraduate) 和[同条件 PDF](https://viz.wisc.edu/views/UW-MadisonEnrollmentReport/DistributionofCredits.pdf?:showVizHome=no&School%2FCollege=Engineering&Student+Level=Undergraduate)。每院片段均以 PDF 选择条件确定 2026 秋和本科限制，核对完整可见的前 18 行，Pharmacy 只显示 10 行。共同比对 516 个值，包含合计。PDF 视窗外的数值只从 CSV 读取，按每个学分档先核对学院内学籍分项之和与学院总计，再逐格对全校表。
- [注册处 SIS 编码表](https://registrar.wisc.edu/program-codes/)标明 2026 夏生效，UGRD 部分有 72 个项目代码。使用 ALS、BUS、EDU、EGR、HEC、L&S、NUR、PHM 标识与学生学院对应的八个组。另有 MSN 下 AMAJ 和 UCRT，分别指附加本科专业和本科证书。编码表只提供代码，不将 72 个项目等同于 72 个专业或人数，不按专业标签分配学生。校级联合表里没有项目代码，学院简称映射是本次整理结果。
- [JSON](wisconsin_colleges.json) 的 facts 存八份学院表，controls 包含人数、学分档分项及核对量。sources 保存各份 URL、查阅日和摘要。复核依赖冻结的全校校验表。学院 PDF 原始摘要可因生成时间改变，程序要求选择条件和所有可见数值一致。校方默认学期切换时应另建版本。

## 供仿真读取

[rows()](wisconsin_colleges.py) 只返回 (school_college, academic_level, credits_enrolled, count)，学院字段是表中的英文全称，具体学分为整数，未列组合无记录。学籍按累计学分认定，与新入学年级分开。若已用这个联合分布生成仿真人口，比较相符只说明输入重现。

compare(histogram) 可以将同格式的匿名计数与公开量对照。返回联合分布的总变差距离，以及去学院后的学籍 × 学分距离。两者都使用完整样本分母，缺失字段以 None 保留。立足公开表的分布比较不判断课程可行性。不得据此回推班级名册、专业交叉、具体课号共选、课程开设院系或教师负荷。

程序将 16 份学院统计和独立的项目编码字典分开校验。首轮已取得注册处编码表，复核时该页曾返回 HTTP 202 空响应。replay-grids 仅读取 16 份在线学院统计并用本地字典检查范围，结果明确标记字典没有联网重读。replay 则要求所有来源均能在线访问，任一来源不可用即报错。

~~~sh
python -B -m university.census.faculty_detail.extension.wisconsin_colleges check
python -B -m university.census.faculty_detail.extension.wisconsin_colleges replay-grids
python -B -m university.census.faculty_detail.extension.wisconsin_colleges replay
python -B -m pytest university/census/faculty_detail/extension/test_wisconsin_colleges.py -q
~~~
