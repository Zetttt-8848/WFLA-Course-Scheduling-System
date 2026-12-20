# Boston College 本科年级指引

2026 年 12 月 20 日查阅时，[学校目录首页](https://www.bc.edu/content/bc-web/academics/sites/university-catalog.html) 标为 **2025–2026**。这里保留该版指引，无法据此证明 2026 秋季学生的适用政策或开课情况。本目录属于 Boston College，Boston University 另计。

[本科导航](https://www.bc.edu/bc-web/academics/sites/university-catalog/undergraduate.html) 的 52 个链接对应 47 个不同页面。选择 Carroll、Connell、Lynch、Morrissey 与 Schiller 所列的院系和专业入口，未纳入 Woods、Summer、Messina。[招生目录的 55 个主记录](../../programs/bc.edu.jsonl) 有 24 个按学院和学科路径关联，23 个按复核过的合并学科或异名关联，另有 8 个只到学院页。两条全球公共卫生项目记录都指向 Schiller 的课程背景，保留原学院标签。页面里也有辅修、荣誉、研究生及旧届条款，任何一条课程都不能直接作为所有关联专业的必修条件。

## 明示年级的六个序列

| 来源 | 序列 | 含完整课号的年级 |
|---|---|---:|
| [Connell 护理](https://www.bc.edu/content/bc-web/academics/sites/university-catalog/undergraduate/cson.html) | 2019 届及后续班级的典型安排，按 Semester I 和 II 分列，三年级有弹性 | 4 / 4 |
| [非洲及非洲侨民研究](https://www.bc.edu/content/bc-web/academics/sites/university-catalog/undergraduate/mcas/african-and-african-diaspora-studies.html) | 思想传统与文化生产、政治与社会研究两个分开的示例 | 各 4 / 4 |
| [化学](https://www.bc.edu/content/bc-web/academics/sites/university-catalog/undergraduate/mcas/chemistry.html) | 逐年课程建议 | 4 / 4 |
| [生物化学](https://www.bc.edu/content/bc-web/academics/sites/university-catalog/undergraduate/mcas/biochemistry.html) | 逐年课程建议 | 2 / 4 |
| [音乐](https://www.bc.edu/content/bc-web/academics/sites/university-catalog/undergraduate/mcas/music.html) | 主修逐年建议，遇到辅修标题停止 | 1 / 4 |

只登记带有明确四个年级小标题且已人工复看结构的序列，按原级次保留 24 段，其中 19 段有完整课号。仅在护理示例保存学期，音乐和化学只取每个年级标题后紧邻的首段。行内备选、交叉列名和建议都按提及处理。没有推断简称、续号或某一课程必须修读的时间。

## 定位与复核

[coverage.json](data/coverage.json) 记录入口、日期和摘要，links.jsonl 以项目编号连到页面 key。pages-*.jsonl 中 at 是导航链接位置，samples 内 heading 是 main 内 h3、h4、h5 合并后的序号，从 1 开始。items 为 [学期或空, 课号标记数组, 条件词]。课号标记为 [四字母四位数, 可选缩写尾号]。例如 CHEM1109–1110 保留为 ["CHEM1109","1110"]，不扩成两门课。AADS/ENGL4538 只记录完整的 ENGL4538 和斜杠标记。

observations 另按页面 main 内段落、三级至五级标题、末级列表项记录原位置、节点类型、课号、提示词和开头可识别的数量。43 页共 2,556 次完整课号提及，含 100 个缩写尾号。年级指引中的 86 次课号与观察行有重叠，不能相加。标记保留可能的例外语境，使用前须回到原始页面复核。

从仓库根目录执行，离线检查只需 Python 标准库。

```sh
python -B -m university.catalogs.pathways.boston.records
python -B -m unittest university.catalogs.pathways.boston.test_records
```

重新采集需安装 lxml。按 robots 和单主机延时读取公开网页。目录首页版本变化会停止。--replay 使用同批本地缓存检查指纹和输出，原网页不随仓库发布。

```sh
python -B -m university.catalogs.pathways.boston.records --fetch --out tmp/catalogs/new-bc
python -B -m university.catalogs.pathways.boston.records --replay --out tmp/catalogs/replay-bc
```
