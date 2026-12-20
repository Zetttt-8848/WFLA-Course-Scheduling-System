# 本科排课调查基线 · 2026 年 12 月 19 日

## 本地复现

在仓库根目录运行，Python 使用主项目 requirements.txt。完整回归不联网。

```sh
python -m university.baseline.replay
node university/baseline/verify.cjs
python -m university.progress --check
```

在 output/legacy 中生成可筛选的 11 页 baseline.xlsx、explorer.html、payload.json、schools.json、meetings.json、四张逐组合明细、研究包与计数汇总。仅查看调查时可用 --quick。可安装版 Excel 采用项目已有的 openpyxl 写入明细与计算值。原工作簿的公式、版式和预览依赖另有分发限制的构建环境。保留 original.mjs 和 audit_original.py 供具备相同环境时从输出目录运行。测试对比的是数值和行记录，不要求两个生成器产出的压缩文件相同。

原始 ZIP 中的 13 个条目、输出 HTML 内嵌数据、原始 Excel 与最终工作目录逐一核对。四份穷举结果的字节哈希保存在 history.json，重跑时会比较每份明细。复核时 289,824 个判定和相应班号全部相同。康奈尔三科 15,434/19,872、四科 151,779/258,336。UIUC 三科 1,012/1,056、四科 8,888/10,560。这是限定候选课程号下的组合兼容性，任何一组都没有学生需求分母。

## 字段、来源和可发布边界

- schools.json 为校方资料的自主摘录和分析。domain 作为学校标识，id 仅供旧版历史回放。calendar 使用当地首末教学日期，blocks 包含模板 standard 与公开班次 section。majors 含示例、申报及毕业节点，years 按旧研究的四列存放。每项有 URL、上下文、适用届别或缺口。提取日期 2026-12-19。未核实值留空，旧路径没有覆盖全专业。
- 排名版本和名次交叉核对见 ranking.json。2026-12-20 以 Exa 再次对照两份汇编，保留所有并列，逐校吻合。官方公告能确认版次和头部名次。发行方完整表不可直接读取，两份汇编可能共享上游，保留二手核验标识。
- times.jsonl 每行依次使用 sources.json 的 columns 字段。来源键为历史样本编号与学科，ref 是公开课表的班号。无固定时间的记录保留。仅收录 2026 秋四校十个系的课程标识、课型及归一化时间事实。移除了教师、地点清单、教材、课程描述和网页内容，仅保留可复核的事实与自写代码。原网页及其表达由各自权利人保留，仓库许可不扩展到第三方资料。
- parsers.py 和 ingest.py 从暂存的公开时段文本或 XML 重建明细，复核 1,483 行。历史验收可用 `python -m university.baseline.ingest --captures <本地资料目录>`。重采时另装 lxml 并使用 --download，网站更新或禁止访问会使重采失败。不要以当前页面静默覆盖历史基准。
- 汇总进度用 `python -m university.progress` 生成。初始调查记录的 N、K、通过状态均为空值。后续评测按学校、学期、场景、运行及证据类型追加。
