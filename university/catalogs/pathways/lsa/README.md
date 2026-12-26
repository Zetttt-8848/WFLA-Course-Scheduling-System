# Michigan LSA 专业更替与规则适用期

2026-12-26 将 [Ann Arbor 本科招生索引](https://admissions.umich.edu/academics-majors/majors-degrees) 中原已冻结的 128 项按学院过滤，其中 LSA 有 72 项。在 [LSA 专业目录](https://lsa.umich.edu/lsa/academics/majors-minors) 独立数到 72 个 M 标签和 23 个 sm 标签。两份 72 项清单共有 71 项。[逐项映射](data/coverage.json)保留各自分母与变化。

* [生物系目录](https://lsa.umich.edu/biology/undergraduates/majors---minors.html)指出 Plant Biology 自 2026 年 4 月停办。保留原 ID 和 [2025 年 10 月方案](https://lsa.umich.edu/content/dam/biology-assets/biology-documents/PLANTBIO-MAJOR.pdf#page=4) 供历史审核，不向任何 2026 秋路径补入此项。Biotechnology and Bioenvironmental Sciences 在 LSA 目录中另列，自 2026 秋生效，没有沿用旧专业 ID。
* [General Studies](https://lsa.umich.edu/advising/degrees-majors/bachelor-of-general-studies.html) 在目录中有 M 标签，院方说明其性质为独立学位，学生不另修该院 BA 或 BS 专业。120 学分中至少 60 个上阶学分，上阶至少 40 来自 LSA，同一学科计入上阶最低要求的上限为 20。2025 秋起选修的上阶课有明确评分限制。保留学位说明，未伪造固定课单。
* 原招生索引中的 LSA 计算机科学 BS 和数据科学 BS 按学院与工程学院的同名项目分开。23 个子方向在七个所属专业页的明确小标题下查到，不新增主 ID。专业菜单中 28 项 HUM、24 项 NAT、13 项 SOC 和 7 项 INT 代表网页所列大类。
* 旧 72 ID 均有补充资料，60 个有具名课程清单，其中 1 个仅有停办项目历史资料。具名条件是在同一要求版本的 Requirements 节至少看到两个不同完整课号，排除带否定或例示标记的行。含对应年份不明的历史要求。先修说明、年份条件、最低学分和若干课程组不单独算培养样例。

## 生效期处理

71 份校方主页面形成 245 个非空规则段，有 244 个不同的“专业或方向、明确生效期”组合。Biophysics 的同一生效期有重复显示，保留各处定位。不计 5 个只有片段头的结果。合计 4,330 行规则事实，3,823 行含明确课号，出现 1,595 个不同课号。197 个规则段有明确的 Minimum Credits。网页中未标学分的条目不补零。课号、缩写承接、成绩、学分提及及其作用范围分别保留，含免修、转学分、限制和其他非必修条件。没有把每次出现课号都认定为选课需求。

`versions("Fall 2026")` 只接受版本有效期两端明确覆盖该学期，或恰好在该学期生效的规则。得到 26 个主项目和 7 个子方向，其中 25 个主项目能连到原 ID。24 个页面把 Winter 2027 列为最新生效期，均另查到明确覆盖 2026 秋的之前版本。只给生效期而未标终止期的旧记录，不能靠下一个标题反推仍然生效。没有学期参数时显示全部所见非空段，不宣称历史档案完整。规则生效期不自动等同入学届别。

## 局部规则实验

[计算机科学 BS](https://lsa.umich.edu/lsa/academics/majors-minors/computer-science-major.html) 要求先完成若干课再申报，第二门批准的数学课可在申报后补。2026 冬至秋版列 5 个数学例子，2027 冬版又列 EECS 245。按列出的课号组合，申报前最低集合从 15 组变为 18 组，四门先修从 30 组变为 45 组。后版对毕业综合课替代的表述也有变化。没有据此断言早期不接受 EECS 245，或校方无其他选项。MATH 465 和 MATH 565 的脚注另须核对。

[经济学 2026 冬至秋](https://lsa.umich.edu/lsa/academics/majors-minors/economics-major.html) 的统计与计量两个菜单可列 21 种课号对。将第一门与 [2025–26 年册](https://lsa.umich.edu/content/dam/lsa-site-assets/documents/saa-documents/course-bulletin/LSA-Bulletin-2025-26.pdf#page=682) 第 682、685 页中第二门的一个先修组交叉核对，8 对在组内，6 对不在该组，7 对因 ECON 454 缺对应条目而未知。未处理全部先修、校方特批及其他先前完成的课程，不能据此裁定新学期能否注册。AP 抵免课号 ECON 101X、102X 与正式 ECON 101、102 分开。后两者各 4 学分来自 2026 版 AP 注释，不能外推到所有半学期或具体班号。401、402 及至少 4 个指定上阶选修学分须在 Ann Arbor 完成。

`economics.compare()` 按完整课号联结 [早先经济学培养示例](../michigan/README.md) 与 [Fall 2026 CSP 子集](../../../policies/michigan.py)。14 门课均在 2026 版规则里出现，12 门有旧年册学分，只有 4 门有部分班号。STATS 250 只有实验班。没有推算全校供给、个人经历、真实共选或席位。

## 核验

```powershell
python -B -m university.catalogs.pathways.lsa.records
python -B -m university.catalogs.pathways.lsa.records --term "Fall 2026" --key economics
python -B -m university.catalogs.pathways.lsa.economics
python -B -m unittest university.catalogs.pathways.lsa.test_lsa
```

```python
from university.catalogs.pathways.lsa import records, rules
previous = list(records.versions("Fall 2026", key="computerscience"))
terms = list(records.versions(key="mathematics"))
examples = list(rules.cs_examples("Winter 2027", stage="all_prerequisites"))
```

`programs()` 只返回原 LSA 分母，`menu()` 对应独立的 95 条目录项。`support()` 供按 ID 核对，`progress_rows()` 仅包含本批。仅依赖标准库。所见网页来自校方公开检索和带行号的文本视图，未取得完整原始字节哈希，`source_bytes_sha256=null`。版本哈希按 LF 核对。只保存结构化字段，未分发原文、人员信息或网页缓存。原页面可能截断、更新、重复或缺少某些版次。输出 id 中的 effective 数字对应文本视图行号，并非校方 URL 锚点。

复投影时对合法持有的文本视图按 `窗口中心行/sha256(原URL).txt` 保存，首行页面题名和括号内网址，次行总行数元信息，后续为带 L 行号的文本。中心行取各记录的 windows。重叠视图必须总行数和保留内容一致。用 `records --from-index 输入目录 --out 新目录` 复算。目录入口另用 `index.extract_menu(文本列表)`，手工核对规则在 [rules.py](rules.py) 和 [economics.py](economics.py)。
