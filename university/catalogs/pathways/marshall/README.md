# USC Marshall 不同入学届别的培养示例

[本科咨询索引](https://students.marshall.usc.edu/current-students/academic-advising/academic-programs)分两组列出样表。2026 秋起的三种商科路径、会计和商业人工智能共五表都出现单独的 BUAD 489 实习格，未给这一格学分。电影商业与房地产金融开发的实习格分别写成 CNTV 441/BUAD 489 和 RED 301/BUAD 489，保留斜线关系。此前届别的表格没有相应 BUAD 489 字样。不能仅按专业名称跨届套用要求。

**两个来源对实习学期的写法不同。** [2026 秋起 BCA 表](https://students.marshall.usc.edu/sites/default/files/2026-10/BCA%20F26%20or%20Later_0.pdf)和[此前组的 BCA 表](https://students.marshall.usc.edu/sites/default/files/2026-05/2026-2027%20BCA%20Course%20Plan%20Template%20FINAL.pdf)经坐标提取及图面核对，CTPR 410 均在大二秋季第 3 栏第 5 格。[联合专业说明](https://students.marshall.usc.edu/current-students/academic-advising/academic-programs/joint-programs/business-cinematic-arts-bca)要求大二第二学期参加该实习。两份表共同涉及一条文字证据。`records.issues()` 保留差异，未作自动调整。

## 覆盖和证据层级

2026-12-26 核对 17 个索引入口。15 份 PDF 共 16 页，其中旧组的 BUAI 举例另含免修 MATH 125 路径。WBB 入口经[媒体页](https://students.marshall.usc.edu/media/58950)链接到单张幻灯片。BAIR 入口只指向未取得结构证据的目录页，另从[校方历史样表](https://students.marshall.usc.edu/sites/default/files/2017-02/BAIR_4YR_2016.pdf)核对，文件名含 2016、URL 含 2017，未认定为确切入学年或当年现行要求。

|索引适用人群|独立示例|目录 ID|学期栏|单课号或明确任选格|同表四年每年均有单课号或明确任选的 ID|
|---|---:|---:|---:|---:|---:|
|2026 秋起|7|5|50|145|5|
|2021 秋至 2026 春，含 WBB|10|7|74|211|5|
|另列 BAIR 历史资料|1|1|8|16|1|
|全部去重|18|8|132|372|7|

共 660 个格位置，312 个单课号、60 个明确任选、217 个类别、4 个推荐、3 个斜线关系待核、44 个空白及 20 个跨栏注释覆盖位置。14 个课程或类别格没有可靠的格内学分。两三年转学示例保留原大三或大二起点。8 个示例专业、8 个[商科方向](https://students.marshall.usc.edu/current-students/academic-advising/academic-programs/undergraduate-business-emphases)与只有分组学分的[Business of Innovation](https://www.marshall.usc.edu/bs-business-of-innovation-buin)共对应 USC 207 个目录 ID 中的 17 个。13 个至少有两个具名课号。名称以目录 ID 为准，商科方向是可选专门化，未继承通用商科样表。Business of Cinematic Arts 单独对应同名 ID，未复制给旧名称 Business Administration (Cinematic Arts)。

* WBB 在旧组中，下载文件名含 Fall 2026，图中标注从 Fall 2024 intake 起。保留三种信息。前 3 年所在学校依次为 USC、HKUST 和 Bocconi，末年未指定。只标相对学期，未改成秋春。末年的课程以三校课号斜线并列，不计四年具名指标。8 栏印刷合计 135，图中另述毕业总量最低 128。末年格和 FINA 1303 未给单格数值，不用合计划分，不将不同地区课号或学分直接转换。
* ACFN 的四年合计 33、31、32、32，含大一可选两学分时，逐格加总和 128 一致。ACFN 星号含义待核。BUAI 分开标记固定学期与指定组别，REFD 保留指定组别提示。学分相加只用于校验字面数字。
* PDF 按纵向分界和各栏中心所穿过的水平线重建单元格。不同栏可有不同格数。斜线、建议、单格任选均不展开为同修。学期的 `column` 和格号 `slot` 从 1 起。WBB 嵌图与 BAIR 历史图人工核对，按文档摘要锁定。

## 规则及复算

8 个方向保留入口课、申请前提和规定高年级学分。总页列有大二身份、至少 32 个已完成大学层次单位、至少一个 USC 学期、入口课最终成绩入账和申请窗口等要求，最多申报一个方向。该页在查阅时预告 2027 年 1 月 7 日重开，未将其写成全年每个学期的固定日期。

按同一门课最多用一次、变学分从所列值取一次的试算口径，[房地产金融方向](https://students.marshall.usc.edu/current-students/academic-advising/academic-programs/business-emphases/real-estate-finance)和[风险管理方向](https://students.marshall.usc.edu/current-students/academic-advising/academic-programs/business-emphases/risk-management)分别有 224 种刚好 12 学分的局部选修组合。[会计与金融](https://students.marshall.usc.edu/current-students/academic-advising/academic-programs/leventhal-programs/accounting-and-finance)申请前提与有限课单组合共 144 种，还留有 4 学分开放 FBE 高年级专业选修。保留推荐课单来源，未判定资格、先修满足、实际注册或多余学分的处理。

```python
from university.catalogs.pathways.marshall import records, rules, source

for q in records.term_options(2, "fall", cohort=source.CURRENT):
    print(q["id"], q["issues"], q["items"])
print(list(records.issues()))
print(next(rules.emphasis_examples("risk-management")))
```

[data/sources.json](data/sources.json) 保留入口、链接位置、访问日与原始摘要，`ref=18` 独立于原菜单。[data/coverage.json](data/coverage.json) 附方向规则、来源行号及校验信息。方向页与招生政策经公开索引人工复核，没有原始响应摘要。旧材料不替代现行资料，跨目录要求不得拼接。分布与学期样本不提供真实学生选课频率。

```sh
python -B -m university.catalogs.pathways.marshall.records
python -B -m unittest university.catalogs.pathways.marshall.test_marshall
python -B -m university.catalogs.pathways.marshall.source --fetch --out tmp/catalogs/marshall-next
python -B -m university.catalogs.pathways.marshall.records --from-directory tmp/catalogs/marshall-next --publish
```

离线校验只用标准库。新采集需 lxml 与 PyMuPDF，初始采集用 1.28.2 读取 PDF。可用 `--from-local tmp/catalogs/usc-business` 从原本地缓存复算。原件不随库发布，站点或布局改变应另行复核。
