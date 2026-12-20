# Illinois 秋季本科样表的覆盖范围

本页在求解前从冻结输入生成。N 为模拟请求人，每行按该项目的样表第三学期取课。
样表学分用于核对取舍。仿真仅要求所选课程的学分。

[校级统计](https://dair.illinois.edu/access-data/student-enrollment/)中秋季本科生为 39,393。[Siebel](https://siebelschool.illinois.edu/about/facts-and-rankings) 的 CS 系列 17 项登记合计 2,528，与表列总数相差 0。两张表的计数单位不同，未用两者之差估算漏掉的学生人数。
X + DS 表列 1,287，可见分项 1,253，相差 34，全部排除。实际第三学期人数和选课请求均未知。

## 基础组的专业和学分对照

末列为 4 × N 减项目登记数，只量化整数配额的取整误差。样表链接指向校方本科目录。

| 项目 | 登记数 | N | 请求组 | 样表学分 | 纳入 | 未纳入 | 配额差 |
|---|---:|---:|---|---:|---:|---:|---:|
| [B.S. CS + Advertising](https://catalog.illinois.edu/undergraduate/eng_media/computer-science-advertising-bs/) | 58 | 15 | CS 222、CS 225 | 18 | 5 | 13 | +2 |
| [B.S. CS + Animal Sciences](https://catalog.illinois.edu/undergraduate/eng_aces/computer-science-animal-sciences-bs/) | 9 | 2 | CS 222、CS 225 | 16 | 5 | 11 | -1 |
| [B.S. CS + Anthropology](https://catalog.illinois.edu/undergraduate/eng_las/computer-science-anthropology-bslas/) | 19 | 5 | CS 225、CS 222 | 16 | 5 | 11 | +1 |
| [B.S. CS + Astronomy](https://catalog.illinois.edu/undergraduate/eng_las/computer-science-astronomy-bs/) | 37 | 9 | CS 222、CS 225 | 15 | 5 | 10 | -1 |
| [B.S. CS + Bioengineering](https://catalog.illinois.edu/undergraduate/engineering/computer-science-bioengineering-bs/) | 76 | 19 | MATH 241、CS 222、CS 225 | 16 | 9 | 7 | +0 |
| [B.S. CS + Chemistry](https://catalog.illinois.edu/undergraduate/eng_las/computer-science-chemistry-bslas/) | 34 | 9 | CHEM 232 / CHEM 236、CS 173 | 14 | 7 | 7 | +2 |
| [B.S. CS + Crop Sciences](https://catalog.illinois.edu/undergraduate/eng_aces/computer-science-crop-sciences-bs/) | 20 | 5 | CS 222、CS 225 | 14 | 5 | 9 | +0 |
| [B.S. CS + Economics](https://catalog.illinois.edu/undergraduate/eng_las/computer-science-economics-bslas/) | 196 | 49 | CS 225、CS 233、ECON 202 | 15 | 11 | 4 | +0 |
| [B.S. CS + Education](https://catalog.illinois.edu/undergraduate/education/computer-science-education-bs/) | 56 | 14 | CS 222、CS 225 | 14 | 5 | 9 | +0 |
| [B.S. CS + Geography & Geographic Information Science](https://catalog.illinois.edu/undergraduate/eng_las/computer-science-geography-geographic-information-science-bslas/) | 22 | 5 | CS 222、CS 225、MATH 225 | 13 | 7 | 6 | -2 |
| [B.S. CS + Linguistics](https://catalog.illinois.edu/undergraduate/eng_las/computer-science-linguistics-bslas/) | 80 | 20 | CS 222、CS 225 | 14 | 5 | 9 | +0 |
| [B.S. CS + Music](https://catalog.illinois.edu/undergraduate/eng_faa/computer-science-music-bs/) | 27 | 7 | CS 222、CS 225、MATH 225 | 16 | 7 | 9 | +1 |
| [B.S. CS + Philosophy](https://catalog.illinois.edu/undergraduate/eng_las/computer-science-philosophy-bslas/) | 61 | 15 | CS 222、CS 225、MATH 225 | 14 | 7 | 7 | -1 |
| [B.S. CS + Physics](https://catalog.illinois.edu/undergraduate/engineering/computer-science-physics-bs/) | 103 | 26 | MATH 241、CS 225 | 17 | 8 | 9 | +1 |
| [B.S. Mathematics & CS](https://catalog.illinois.edu/undergraduate/eng_las/mathematics-computer-science-bslas/) | 310 | 77 | MATH 241、CS 225、CS 222 | 15 | 9 | 6 | -2 |
| [B.S. Statistics & CS](https://catalog.illinois.edu/undergraduate/eng_las/statistics-computer-science-bslas/) | 331 | 83 | STAT 400、CS 222、CS 225、MATH 241 | 17 | 13 | 4 | +1 |
| [B.S. in Computer Science](https://catalog.illinois.edu/undergraduate/engineering/computer-science-bs/) | 1089 | 272 | CS 222、CS 225、MATH 241 | 16 | 9 | 7 | -1 |

基础组 632 个合成请求人，共 1,874 组。样表按人计 9,975 学分，纳入 5,740，未纳入 4,235。斜线表示二选一。逐行其余候选、课表暂未编译部分、无课号通识及学分差异见生成的 coverage.json。

## 由混合课表筛选本科面授组件

全索引包含 4,441 个课号、12,826 个班次键及 13,627 个时段行。本科样表所选 10 门涉及 186 个班次键和 188 行。保留 130 个班次，涉及 50 间教室、19 栋楼。

| 课程及教务来源 | 原班次键 | 纳入 | 单一指定人数 | 组件及假设总席位 |
|---|---:|---:|---:|---|
| [CHEM 232](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/CHEM/232.xml?mode=detail) | 33 | 14 | 0 | DIS 272、LEC 692 |
| [CHEM 236](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/CHEM/236.xml?mode=detail) | 10 | 8 | 0 | DIS 264、LEC 137 |
| [CS 173](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/CS/173.xml?mode=detail) | 13 | 3 | 9 | LBD 260、LEC 256 |
| [CS 222](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/CS/222.xml?mode=detail) | 2 | 1 | 548 | LCD 362 |
| [CS 225](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/CS/225.xml?mode=detail) | 12 | 11 | 623 | LBD 960、LEC 562 |
| [CS 233](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/CS/233.xml?mode=detail) | 4 | 1 | 49 | LCD 174 |
| [ECON 202](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/ECON/202.xml?mode=detail) | 9 | 9 | 49 | LAB 246、LEC 229 |
| [MATH 225](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/MATH/225.xml?mode=detail) | 1 | 1 | 27 | LCD 140 |
| [MATH 241](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/MATH/241.xml?mode=detail) | 82 | 74 | 477 | DIS 1753、LEC 1730 |
| [STAT 400](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/STAT/400.xml?mode=detail) | 20 | 8 | 83 | DIS 290、LEC 321 |

单一指定人数不包括 CHEM 232 / 236 的二选一请求。联选组件各占一个席位，同一班的改时备选只计一次。下表的 K 上界用 N 减去所有组件中最大的非负席位缺口，忽略了时间冲突、联选限制和二选一竞争。它不能保证有可实现的课表。

## 已登记的情景

| 情景 | N | 请求组 | 样表人学分 | 纳入人学分 | K 上界 |
|---|---:|---:|---:|---:|---:|
| base | 632 | 1874 | 9975 | 5740 | 446 |
| light | 421 | 1249 | 6643 | 3826 | 418 |
| surge | 843 | 2498 | 13302 | 7645 | 472 |
| tight | 632 | 1874 | 9975 | 5740 | 325 |
| ceiling | 632 | 1874 | 9975 | 5740 | 567 |
| travel15 | 632 | 1874 | 9975 | 5740 | 446 |
| demo | 3 | 7 | 47 | 23 | 3 |

demo 只验证开发流程。各情景分别复核，不合并分母。
