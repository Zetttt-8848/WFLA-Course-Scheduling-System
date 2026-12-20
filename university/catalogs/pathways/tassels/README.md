# UCLA 历史学季样表

[本科教育办公室的 Tassels to the Left 专业页](https://www.ugeducation.ucla.edu/tassels-to-the-left/majors/)提供三年和四年选课示例。2026 年网页中的 36 个已命名 PDF 全部可读，空白模板除外。文件内标注的学业版本为 **Fall 2024**。它们覆盖 [UCLA 目录](../../programs/ucla.edu.jsonl) 中 143 个主条目的 36 个。使用每页标题精确匹配学位或唯一专业，另有三处有记录的名称对应。Communication 的网页索引为单数、页内为复数，ELTS 展开成目录中的全称，CCAS 的 BA 按[注册处 2026 秋改名声明](https://registrar.ucla.edu/announcements)对应。旧版课程条件仍按旧版处理。

| 对象 | 核验结果 |
| --- | ---: |
| 独立表格（URL、页码） | 63，三年 30、四年 33 |
| 年内学季栏（含 Summer） | 888，其中 741 栏学分大于零 |
| 年内带学分的行 | 2,664，含 750 个课号栏位 |
| 课号写法 | 247 个不同字面标识，有多课号的栏位 82 |
| 至少一年有课号的目录 ID | 36 |
| 同一张四年样表每年均有课号的目录 ID | 9 |
| 未发现学分缺项或加总异常的样表 | 59 |

每门课的可选性、开班、容量、时刻以及实际共同选课情况均未实测。年级出现一个课号时，其他项目仍可能只是通识、语言级别、选修或未指定高年级课等类别。数字不代表路径已建模或通过排课测试。

## 查询和复核

```python
from university.catalogs.pathways.tassels.records import load_paths, term_options

geology = next(p for p in load_paths() if p["title"] == "GEOLOGY")
for quarter in term_options(1, "fall", program_id=geology["program_id"], plan_years=4):
    print(quarter["units"], quarter["items"], quarter["url"], quarter["page"])
```

每条 `plans.jsonl` 是独立路线。页码、横带 `band`、季栏 `column` 和栏内 `line` 均从 1 开始计。按年级与学季取课程组合时，必须保留同一 PDF 页，避免把不同年制拼在一起。默认查询只输出有正学分的学季，整张存在以下问题的样表暂不进入查询。使用 `include_flagged=True` 可复核原始结果和 `plan_issues`。

- [Atmospheric and Oceanic Sciences 第 1 页](https://www.ugeducation.ucla.edu/wp-content/uploads/2026/08/Atmospheric-and-Oceanic-Sciences.pdf#page=1) 的大四秋季和 [Neuroscience 第 1 页](https://www.ugeducation.ucla.edu/wp-content/uploads/2026/08/Neuroscience.pdf#page=1) 的大二夏季均有 4 学分未标课程名。
- [Business Economics 第 2 页](https://www.ugeducation.ucla.edu/wp-content/uploads/2026/08/Business-Economics.pdf#page=2) 的三年样表标明年级内共 166 学分。另 14 学分在未标年级的第四横带、第三栏，列入 `outside`。即使显示累计达 180，也没有将该栏分配给某个年级或学季。
- [Financial Actuarial Mathematics 第 1 页](https://www.ugeducation.ucla.edu/wp-content/uploads/2026/08/Financial-Actuarial-Mathematics.pdf#page=1) 大三秋季逐行合计 18，表中小计为 17。两个值分别保留。

每张表按横带、学分列和小计行坐标分格。每行课程名与学分的基线最大容差 1.5 PDF 点，未配对的非学分提示只接收确认过的专业申请标记。29 张表的大三第三栏缺少可提取的季名，按同页前两年的 Spring 列对齐验证并标为 `season_origin=aligned`。另有四张三年表印有空白的第四年标题，这些栏未归为年级。累计数字按印刷学季小计逐一复算，`ecp_target` 保留格旁的进度门槛数字，未经个体适用性判断。

`labels` 保留原有课程前缀写法及拼写差异，`expanded` 是在同栏承接前一前缀的零起算位置。SRP99 只加空格并记录 `compact`。同一栏的 `links` 分开记录原样斜线、显式 or、加号、另选选修。斜线可能连接合修实验与讲课，语义待查。学分只按原栏计一次。语言级别、Greek/Latin 联合占位及数学序列序号不计入课号。标签概括原栏角色，脚注星号与类别组合不能直接用作毕业要求。

```powershell
python -B -m university.catalogs.pathways.tassels.records
python -B -m unittest university.catalogs.pathways.tassels.test_tassels
python -B -m university.catalogs.pathways.tassels.records --out tmp/catalogs/replay-ucla
```

前两项仅需标准库。最后一项需 lxml、PyMuPDF（采集时 1.28.2）及已有本地缓存。可用 `--fetch` 低频补取缺失的公开页面与 PDF，`--cache` 和 `--pdf-dir` 分别指定 HTML 与 PDF 缓存。原件仅留本地。每个来源在 `data/sources.jsonl` 记录 URL、访问日和响应正文 SHA-256，来源变更时需要重新审计。仓库文本校验先归一 CRLF。公开的只有课程标识、数字、结构标签和出处。
