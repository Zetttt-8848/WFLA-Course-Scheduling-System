# USC 公开课程表可用的入学与专业边际

本批只记录分组汇总。原表数字、范围、网址和校验值分别见 [usc.json](usc.json) 的 `facts`、`entry / engineering / chem_scope`、`sources` 和 `controls`。每个来源键按同名事实核对。链接可能滚动更新，记录读取日和所选数据的摘要。

## 2026 秋入学群体

| 本科生类别 | 分母 | 公布的学院或项目分组 | 工程 | Dornsife | Marshall 与 Leventhal |
|---|---:|---:|---:|---:|---:|
| [初入大学新生](https://admission.usc.edu/wp-content/uploads/first-year-student-profile.pdf) | 3,766 | 14 | 12% | 41% | 17% |
| [转学生](https://admission.usc.edu/wp-content/uploads/transfer-student-profile.pdf) | 1,543 | 13 | 9% | 45% | 24% |

- 新生中洛杉矶 3,648、华盛顿特区 118，合计与招生办原表相符。学院分组没有分校区，转学生没有此处可核的校区拆分。无法给仅洛杉矶的课表直接分派全校人数。
- 两组整百分比分别合计 99%，另各有 3、4 格标为小于 1%。数据保留原符号，不拼足 100%，不反推整数人数。新生艺术组列出 Kaufman，转学表未列，且转学表未单列 Occupational Therapy。未列项保持未知。
- 转学生是入学类型，不能当大三。Undeclared 未按比例分配到院系。没有当前全校在读学生的学院 × 专业 × 修读年级三维表。

## 工程学院和专业

[学院概况](https://viterbischool.usc.edu/viterbi-at-a-glance/) 的 2025 秋人头为本科 2,789 与研究生 6,307。页面的动态计数包括固定位与动画终值，采集分别读前缀和目标值。师资块没有独立报告期，故单列未标年。全职 tenure track 213，research / teaching / practice / clinical 类 131 全职，含非全职共 285。两个重叠口径不可加，也不能推成当季本科实际授课量或教师时间表。

| 来源 | 数据期 | 记录的本科专业人数与限制 |
|---|---|---|
| [计算机](https://www.cs.usc.edu/academic-programs/undergrad/) | 2024 秋 | CSCI 753、CECS 253、CSBA 409、CSGA 172，分项和 1,587 与表内总数相同 |
| [航天](https://astronautics.usc.edu/academics/bachelor-science-programs/) | 2025 秋 | Astronautical Engineering 107，限继续就读 |
| [航空与机械](https://ame.usc.edu/academics/) | 2025–26 学年 | Aerospace Engineering 220、Mechanical Engineering 373，限继续就读 |
| [生物医学](https://bme.usc.edu/academics/undergraduate-programs/) | 2025 春 | 项目在读 236 |
| [电气与计算机工程](https://minghsiehece.usc.edu/academics/bs/program-details-abet/) | AY 2023 | 原表只标 ECE Total 204，保留原学年标签 |
| [工业与系统](https://ise.usc.edu/academics/undergrad/) | 未标年 | 项目在读 200，旁列毕业人数的学年不外推 |
| [土木与环境](https://cee.usc.edu/academics/undergraduate-programs/program-accreditation/) | 2020–21 学年 | 土木 133、环境 43，限继续就读 |
| [化工与材料系本科页](https://chems.usc.edu/academics/undergraduate-programs/) | 2018–19 至 2020–21 | 见下页内嵌的[分级图表](https://chems.usc.edu/wp-content/uploads/2024/11/Artboard-12021.png) |

化工页面说明一个化工本科项目下有五个方向。图中没有按方向分开。图注按已完成学分划分学籍等级，未说明每一档的学分门槛。每格依次为全职和非全职在读人数。

| 学年 | 1st | 2nd | 3rd | 4th | 全职、非全职合计 | 两组合计 |
|---|---:|---:|---:|---:|---:|---:|
| 2018–19 | 41 / 1 | 21 / 0 | 46 / 0 | 65 / 5 | 173 / 6 | 179 |
| 2019–20 | 27 / 0 | 24 / 0 | 33 / 0 | 62 / 6 | 146 / 6 | 152 |
| 2020–21 | 22 / 0 | 22 / 0 | 33 / 0 | 59 / 1 | 136 / 1 | 137 |

手工读取 24 个细格和 6 个行总数。重读时校验本科页面与图片的链接、整图 SHA-256 和全部行和。图片变化即停止，需要重新目视核验。图表的网页上传年份 2024 不代表其中学年。

术语 `CSCI / CECS / CSBA / CSGA` 在上表属于学位项目。不能把专业人数直接匹配为同名课号的选课人数。各专业的时间、在读范围与学院总人数不统一，不能相加做当期工程学院普查。此处未得到学生每学期修读学分分布、同一学期课程对人数、班次容量或选课志愿。合成仿真如借用历史边际，应单列借用来源、跨年假设和偏差。

## 复核

```bash
python -B -m university.census.faculty_detail.extension.usc check
python -B -m university.census.faculty_detail.extension.usc replay
python -B -m unittest university.census.faculty_detail.extension.test_usc
```

本地检查和进度接口仅用标准库。在线复读需要 PyMuPDF 与 BeautifulSoup 4。进度接口 `usc.progress_rows()` 对不同来源、学期和统计范围分行，均为 `real_partial / reference_only`。
