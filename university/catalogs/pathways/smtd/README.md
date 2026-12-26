# Michigan SMTD 本科培养表与跨院规则

本批于 2026-12-26 核对 University of Michigan 安娜堡校区[本科 Silent Advisors](https://smtd.umich.edu/silent-advisors-browse-undergraduate/)。院方要求按完整届别采用要求，不应将旧版与新版拼成一套。只纳入 2026–27 版、Fall 2026 入读的指导图。独立的跨院 Interarts 页面没有注明适用届别。

## 来源范围

- [院方目录](https://smtd.umich.edu/silent-advisors-browse-undergraduate/)可见 33 个当年标题。32 个带链接，31 份不同的官方共享文本可匿名读取。[Music & Technology BM](https://smtd.umich.edu/links-documents/pat-bm-2026-2027/) 的索引目标未见表格，管风琴表演与合唱教育双学位未见链接。两个缺口保留在 `rules.json`。`advisors.json` 按索引投影行号记录标题、院方链接及其指向的公开文件。
- 25 份八学期表、3 份九学期表和 3 份十学期表，共 257 个秋季或冬季学期。冬季沿用校方 Winter。5 年级只列 Fall 的保留 9 学期，不能自行延长到 Winter。校方标为指导样表，不能推出个人选课行为、开班、座位、课堂工时或毕业资格。
- 21 份单学位样表对应 15 个本科招生目录 ID。学位可归属同一目录领域，例如 [PAT 下的 BFA 与 Sound Engineering BS](https://smtd.umich.edu/department/performing-arts-technology/) 以及 [Theatre & Drama 的 4 个项目](https://smtd.umich.edu/department/theatre-drama/)。6 份双学位各保留两端 ID，需两项录取且同时毕业。跨乐器的两个 BMA、Harp、[与 BM 区分的 Jazz & Contemplative Studies BFA](https://smtd.umich.edu/department/jazz-contemporary-improvisation/) 单列，不计入新增目录命中数。
- [Stamps](https://stamps.umich.edu/undergraduate-programs/interarts) 与 [SMTD](https://smtd.umich.edu/degree/bachelor-of-fine-arts-in-interarts/) 的 Interarts Performance 是同一 BFA 的两个院系目录 ID。均支持课程要求，共计 17 个有证据的 ID。未将要求表算作逐学期样例。两页均称 130 学分，Stamps 校方概述的 66/64 与表内分项相加的 63/67 有差异，SMTD 按 70% 和 30% 说明，分别保留。Fall 的 INTPERF 160、INTPERF 150 时间保护、8 学期中 7 学期的讲座及最后学年秋冬的 9 学分 capstone 见 `policies()["interarts"]`。

## 逐行复核

`data/plans.jsonl` 保留 1676 个学分栏位，含 880 个单标签、61 个分支、1 个斜线未决组合、134 个泛指的器乐课号位和 600 个类别。942 个栏位有具名科目与号码，共 1012 次、276 种标签。课程名按院方标签表示，未将 Theatre、Theory 等名称擅自改成注册系统的学科代码。年级取学期标题，未按课号反推。15 个 ID 至少一年出现标签，13 个 ID 有同一份表四年各至少一个标签。表前另索引 1180 行课号提及，包含选项、替代和文字说明，不能全部视为必修。

每份图的 `line` 以公开 TXT 文件去 BOM 后含空行的 1 基行号计。标题课程链接用 `id` 关联。学分均记为闭区间，保留半学分和零学分。栏目中的多个课号共用一格学分，不逐个加算。`audit.cases` 在完整指导图上处理 5 份器乐教育图的 Music Education 341/342 二选一，以及 Violin 460 的条件。`term_options` 枚举图内明示分支，遇到开放选项、课号斜线语义未明或类别时保留未决行。跨学期比较必须匹配同一 `id` 和 `case`，另查乐器、分班和资格，不应把不同学期候选任意拼接。`indices` 是从零开始、略去 `case.omit` 后的保留栏位分支位置。

[Acting](https://smtd.umich.edu/links-documents/acting-2026-2027/) 注明粗体课程必须按指定学期修读。使用同一公开文件的 Word 版核对全部学期段落和粗体首个非空文字段，逐行对应到 TXT，21 个栏位保留 `term_required` 和 1 基段落号。音乐教育 8 份图的实习先修、2.50 双 GPA、B− 门槛、教师认证单独申请及 14 份图的 Jazz 替代与高阶 Theory 限制见 `rules.json` 与各图 `rules`。课程类别先修与审核需要院方核对，不能从样表自动断言已满足。

## 学分差异

先比较原样表每学期所列所有单元与页内小计，包括并列展示的互斥项。250 个区间相等，2 个相交但不等，5 个不相交。再按上述条件拆成 39 个完整学分情形，不自行补齐缺口。例如 [Organ](https://smtd.umich.edu/links-documents/organ-perf-2026-2027/) 的图内合计 118–119，低于页首 120 的最低值。[Choral Music Education](https://smtd.umich.edu/links-documents/mec-2026-2027/) 的 Music Education 342 在要求表写 2、学期表写 3。`data/checks.json` 每学期同时保留两侧原值，互斥情形下另记排除行和不相交学期。数值一致也未必表示可行。

## 复现

Python 标准库可离线运行，默认不打开网络。`verify()` 会复查校验值、官方目录映射、学期及学分关联。选项只供后续按课号核查。

```python
from university.catalogs.pathways.smtd import records

print(records.verify())
print(list(records.term_options(1, "fall", key="t234")))
print(list(records.term_options(3, "winter", key="t291")))
```

```text
python -m unittest university.catalogs.pathways.smtd.test_smtd
python -m university.catalogs.pathways.smtd.records
python -m university.catalogs.pathways.smtd.source --raw tmp/catalogs/smtd-new
python -m university.catalogs.pathways.smtd.records --raw tmp/catalogs/smtd-new --out tmp/catalogs/smtd-check --reviewed 2026-12-26
```

最后两行分别按已核对的公开文件链接本地获取和重建，需要使用全新的输出目录。仅为复核冻结版时使用原核对日期。院方共享文件会更新，重查时重新核对版本、导览页、链接及人工规则行，若在线访问受限则停止该来源。正文、下载中转地址与文档属性不进入发布物。TXT 按 UTF-8、去 BOM、统一 LF 后校验。Word 只校验对应到样表的格式投影，发布文件统一 LF 校验。
