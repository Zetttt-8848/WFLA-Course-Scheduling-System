# 跨校双学位与五年带薪实习

[逐格对应表](crosswalk.json) 同时保留 13 个原始来源的 URL、访问日期与 SHA-256。本层分开处理两项安排。一是先在 Emory 学习，再转入 Georgia Tech 的双学位路径。另一项是 Georgia Tech 的带薪 Co-op。即便一个专业在两项清单均有标记，也无法推出同一名学生能同时参加两项计划。

## Emory 与 Georgia Tech 的顺序

[招生目录](../../programs/emory.edu.jsonl) 将 Engineering Dual Degree 列在 Major 类别中。[教务说明](https://oue.college.emory.edu/dual-degree/engineering/index.html) 明确它是一条双学位路径，在 Emory 仍需另有主修。关联主目录 ID 作为查找入口，人数和独立专业统计不应增加一项。手册列出 11 个工程方向，涉及 9 个工程学院或系。本次核到 11 个目标学位和 11 列对应，未从项目数反推行政隶属。

- [Oxford College](https://oxford.emory.edu/academics/major-minor/engineering-dual-degree.html) 与 [Goizueta](https://goizueta.emory.edu/undergraduate-business-degree/academic-pathways/dual-degrees) 指出通常需要五至六年。[接收学校](https://admission.gatech.edu/transfer/dual-degree-pathway) 描述三年加两年的典型路径。保留两校口径，不将其写成固定毕业日期。
- [2026 年 2 月手册第 1、5 页](https://oue.college.emory.edu/dual-degree/includes/documents/dual-degree-handbook.pdf#page=1) 列明 100 个 Emory 学术学分，排除 PE 与 HLTH 100，还需完成本专业、通识和工程前置课程。7 个目标学位的总 GPA 及数学与实验科学 GPA 门槛均为 3.3，另 4 个均为 3.0。三类课程序列各有 3.0 的期望，不代替两个总门槛。
- 申请时点的文字有差异。手册第 5 页列已完成的条件，[Emory 问答](https://oue.college.emory.edu/dual-degree/engineering/advising.html) 建议最多两项尚在修读，Georgia Tech 提到可有一至三项正在修读，仍须在规定期限内完成。application_review 分开报告三种信号，不由单一阈值判定获准转学。
- [转学说明](https://oue.college.emory.edu/dual-degree/engineering/transfer.html) 对 ENGL 1102 等效评估另有程序，手册第 5 页列写作样本要求。手册第 2 页的通识示例按类别保留两侧课程，不能逐项自动抵免。[离开项目的处理](https://oue.college.emory.edu/dual-degree/engineering/graduation.html) 也须单独办理。

## 两张表怎样核对

[Emory 手册第 3 页](https://oue.college.emory.edu/dual-degree/includes/documents/dual-degree-handbook.pdf#page=3) 由 PDF 文字坐标读取勾号和菱形，课程映射依据人工核对。对应 [Georgia Tech 接收表](https://admission.gatech.edu/transfer/retp-requirements-major) 的图片替代文字。两表均有 14 行和 11 列。row 从 1 开始，不含表头，programs.destinations 保留两套缩写和原目录 program_id。

| 比较内容 | 数量 | 解释 |
|---|---:|---|
| 共同科目与项目位置 | 143 | 13 行逐列核对 |
| 双方都标 required | 114 | 要求列有对应标记 |
| 双方都标 recommended | 3 | 手册与接收表建议转学前完成 |
| 双方均无标记 | 26 | 保留 null，不默认豁免 |
| 共同位置中标记不同 | 0 | 仅核对符号，不排除课程定义和等效差异 |

手册另有 MATH 2602 行，只有 ISyE 标建议，Emory 端未列等效课。接收表另有 CHEM 1310 的 7 个 chem_choice 标记，表示可由 CHEM 1310 或 CHEM 1211K 满足相应的化学条件，不能额外计算一门必修。线性代数接收表标题并列 MATH 1553/1554，手册只写 MATH 1553。两个矩阵分别保留原始标记。

## 带薪实习的工作学期

[工学院介绍](https://coe.gatech.edu/academics/work-experience-through-co-op-and-internships) 给出五年安排及全日制身份。[Career Center 的项目表](https://career.gatech.edu/coops-internships/requirements) 列 42 项，可分别连接 43 个目录主记录中的 42 个。Computer Engineering (Dual BS) 未强行并入普通 BS。13 个 Yes 中包括双学位的 11 个目标名称，29 个空格保留未知。

[注册说明](https://career.gatech.edu/coops-internships/) 与 [2026–27 目录 Effort 6](https://catalog.gatech.edu/rules/2/) 区分工作量、旁听登记与毕业学分。三段工作在同一雇主完成，与在校学期交替，每段单独登记。秋春每段至少 14 周，夏季至少 8 周。CO-OP 2000 和 CO-OP 4000 列每周 36 小时以上的工作和 12 个 audit hours。三段可对应 36 个 audit hours，计入学位的学分为 0。不能直接套用同时覆盖兼职 Internship 的每周 10 小时下限。

[规则函数](tracks.py) 中 registration 保留实际入学第一学年秋春限制，另区分转学生与学业状态特批。rotations 接受从第一段工作开始、到第三段工作结束的连续学期，不适用其他长度或未列明的例外。匿名雇主代号、学时、报酬与登记状态由测试输入声明，未接入雇主系统。输出只表示指定规则的检查，不能用来证明岗位可得、申请已批或个人能毕业。

```sh
python -B -m university.catalogs.pathways.transitions.records
python -B -m unittest university.catalogs.pathways.transitions.test_records
```

离线检查只需标准库。progress_rows() 返回两条 real_partial 行。重放取数另需 lxml 与 PyMuPDF，本批 PyMuPDF 为 1.28.2。--replay 只在原资料缓存齐全的机器上重放，--fetch 从校方网页按域名限速读取。人工核过的原文更新后需重审，旧版不可直接套用到新学期。源文件缓存留在仓库外的工作区。

```sh
python -B -m university.catalogs.pathways.transitions.records --replay --out tmp/catalogs/check-transition.json
python -B -m university.catalogs.pathways.transitions.records --fetch --cache tmp/catalogs/transition-raw --out tmp/catalogs/transition-current.json
```
