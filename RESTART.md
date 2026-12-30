# 大学排课研究恢复记录 · 未完成

截至 2026-12-30。分支 [codex/top40-undergrad-scheduling](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/tree/codex/top40-undergrad-scheduling)。本文件记录实验代码版本，分支头由下列命令另查。主分支保持独立。仅分发已复核的公开摘要、工作簿与复现代码，保留个人和受限资料于仓库之外。

## 2026-12-30 · UT Austin 考试与活动证据边界，未完成

上批远端已核 `ee0a125d4cc7f086e1ee5e63ebc6d48d099ed075`。进度表 92,080 行。运行 `python -m university.longhorn.neuro_follow.readiness` 和 `python -m pytest -q university/longhorn/neuro_follow/readiness` 核对 216 个条件、8 项检查，8 项测试通过。保留 12,960 个模拟请求位置与 2,884 个旧完整位置。三门必考试段已知相容 784，待核 2,100。缺实际实验分组、讲座方式及考场，无法验证完整义务。下一步按原资源验证替换课程时段能否降低同日双考负荷，并单列自愿重考。

## 2026-12-30 · UT Austin 选中班号逐门考核复核，未完成

上批远端已核 `9198e8d97ce8338c0e8063b8b650bd9dea93381d`。进度表 91,864 行，本次仅加 1 行真实局部来源，正式 902 个单元均未验证。

- [逐门核对](university/longhorn/neuro_follow/assessments/README.md)覆盖旧 216 个模拟条件的 2,884 个完整位置。784 个位置两门同日普通考试仅相隔 30 分钟，242 个位置的可选重考与另一必考重叠一小时。两项分开，均不推断学生实际参加。
- 上一口径有 4 个条件达到模拟线，其中的 48 个位置都涉及仅给出备选日期的生物考试。部分大纲另有讲座要求。不能沿用旧成绩判定扩展情景。
- `python -m pytest -q university/longhorn/neuro_follow/assessments` 9 项通过。用三个投影、旧摘要和本地课程 PDF 执行 `python -m university.longhorn.neuro_follow.assessments --source-dir <目录> --old-receipts <旧清单>` 通过。25 份 PDF 对照成功，4 个网页为人工核对，另 1 班只见于印刷课表。下一步单列未定时刻和新增要求，并预注册保护既有人的换班检验。

## 2026-12-30 · Cornell 四版对照和 2,360 次固定合并，未完成

上批远端已核 `faf08ae6d6510dbff63d0de8a4b723b631fe2de1`。进度表 91,863 行。新增 2,360 条公开历史登记的时段仿真。真实 902 条仍未验证。

- [英文展示](showcase/cornell/)保留四版证据。两种登记层级合并观察时，抽象时段界从 24–31 更新至 24–28。本科标记含学士前继续教育，范围为 16–20。28 时段中合并任意两段至少 492 人冲突，另一份 27 时段从头搜索只剩 2 人。后者尚无法证明无解。
- 七份无冲突排表的 2,360 种直接合并均有冲突。在[内存复验](university/showcase/cornell/README.md)中，16/16 份原聚类排表的逐人、冲突和时段指纹两次回放吻合。聚合摘要 `ef5b482739477b0053a3df8055a993f9439259cb9260a2cc164fcdadff1c3126`。不发布个体、登记篮子、班级对应时段或图边。
- `python -m university.showcase.cornell --check`、旧图文和新展示共 17 项测试通过。Chrome 48 个布局、2,360 个合并、153 个容量档、16 个预算、28 个快捷选项、5 类输入和 4 次导出通过。下一步预注册两个残余 2 人冲突的修复实验，原有失败照存。

## 2026-12-30 · UT Austin 大纲直链补核，未完成

上批远端已核 `e6a0dd256849a570a19c274256aeab36a80bd68e`。进度表 89,503 行。仅新增 1 条真实局部资料，真实全校验收仍有 902 条未验证。

- [P96 补核](university/longhorn/neuro_follow/rechecked/README.md)保留此前状态。285 个原直链另加 10 个收齐的链接，跨日期覆盖 295 个直链和 597/671 个索引注册号，去重有 141 份不同 PDF、1,360 页。另有 74 个外部平台号。实验课 140 个链接对应同一份文件，无法确认实际 A/B 分组。
- `python -m pytest -q university/longhorn/neuro_follow/rechecked` 8 项通过。用本地首次记录和 11 份对应 PDF 执行 `python -m university.longhorn.neuro_follow.rechecked --source-dir <资料目录> --old-receipts <原核查记录>` 通过。原始文件不发布。下一步核实这些课程在早先模拟课表中的考试、活动和重考限制。

## 2026-12-30 · Rice 整学期注册字段与共享席位核验，未完成

上批远端已核 `2e5b3f5fd980110c316aeb2429d78e749af5696b`。进度表 89,502 行。新增 1 条真实局部参考，未填全校 K、N、达标或恢复率。真实 902 个评测单元仍未验证。

- [Rice Fall Semester 2026](university/provenance/rice_term/README.md)的 4,922 个班号含 4,917 个旧课表班号和另外 5 个 AWAY、XCHG 班。表中 UG 与 UP 数字合计 30,033 个注册人次，含旁听。1,626 行明细空白。合班总注册数逐行求和会多计 10,493。287 个跨列组中 286 个闭合，另一个缺少被引用班号，保留未决。
- 2,110 个班有完整周时钟，28,537 个学士层级注册人次有标称时长，另 1,496 人次时钟资料不足。周时钟不能证明实际出勤。原始请求、资格、排队与授权上限变更仍不可得。
- `python -B -S -m unittest university.provenance.rice_term.test_review` 14 项通过。独立运行 `python -B -S -m university.provenance.rice_term.review --live`，969,676 字节及全部汇总吻合，响应日期未变，可能缓存。仅发布可核对汇总和代码。继续检验各学科时段占用及资源重叠，不打印逐班人数或教师信息。

## 2026-12-30 · 工作台补排、分组、撤销和独立复核，未完成

上批远端已核 `27310d29ea6fa4815330e9b2ef715fd1b87a8fa4`。进度表保持 89,501 行。工作台新增交互功能，绑定本机，不写入真实教务系统。902 个正式验收单元尚不可算。

- [操作说明与浏览器实图](university/web/README.md)提供“教学与验收反例”中的 34 人示例，也可对已复核的本地常态课表补排。逐人、分组、Excel、复核包和切回都使用实际求解输出。增加独立校验，重新核对每份旧选课及四项个人保护，峰值和连续时长恶化人数单列。超预算维持原方案。
- `python -m pytest -q university/web university/access` 62 项通过。`python -m university.web.smoke --all` 16 份公开仿真、41 个合成面板、7 个示例通过。Chrome 的 `browser.cjs` 已覆盖 41 校和 4 个断点。`fill_browser.cjs` 在 320、390、768、1024、1440 宽度分别完成求解、分组、切回与下载，五个复核包在独立进程逐个重放通过。320 宽改用逐组卡片。
- 保留初测站外请求失败。对照页磁盘源码无脚本，经回环地址到达浏览器时出现两段脚本。每次两项外部请求与工作台的来源、路径、方法、类型匹配，均为测试拦截，未定位加入环节。原始数据仅在授权受控环境使用。下一步先核对 Rice 公开整学期汇总，再测试补排对完整历史面板的增量。

## 2026-12-29 · UT Austin 期末窗口来源复核，未完成

上批远端已核 `ae310f60c6f179c73a769fbb7e394b0c9fd0432d`。进度表 89,501 行，增加真实局部来源 1 行，保留 902 个真实验收单元未验证。未增加模拟人数，未清除原始待核项。

- [七个大纲链接](university/longhorn/neuro_follow/exam_audit/README.md)对应五份不同文件、30 个注册号。原 P92 涉及 2,344 个模拟人次，652 已恢复，未恢复的 1,408 个与 BIO 311C 缺少考试终点有关，284 个与 M 408C 仅有暂定日期有关。无法由同日推断重叠。
- `python -m university.longhorn.neuro_follow.exam_audit` 和 9 项测试通过。用三份本地投影和 7 份原 PDF 再跑 `--source-dir` 及 `--csv` 共复算 1,512 对照行，均一致。下一步核对其他已获配班号的考试时段与免考依据。

## 2026-12-29 · 三校英文交互案例和 GitHub 图文，未完成

上批远端已核 `94a4be5517c931cc89c3e804c67c88c29edb76d2`。进度表保持 89,500 行。五份公开存档完全复用，展示不产生新实验。902 个真实场景未验收。

- [GitHub 图文](showcase/decisions/)和单文件离线交互展示 Berkeley 教师转场、Austin 首次排课与恢复的差别以及 Irvine 预留资格。新增核对 216 个 v1e 上界，将原 v1c 的 140 个表面余位与后来联合上限对照。英文案例不含校内个人材料。
- `python -m university.showcase.decisions --check`、7 项测试及 `node university/showcase/decisions/browser.cjs output/decisions-review` 完成。Chrome 159.0.8154.113 从 320 到 1,920 像素共 72 组布局，1,026 个调课候选、864 个恢复阶段、440 个活动配额、8 次跨列计算与 55 个预留设置吻合。6 次比较导出通过，无外联和控制台报错。三张屏幕图与复跑逐字节相同。手机为模拟触控，实体设备、读屏、其他浏览器未测。
- 第 180 次工作流的 Windows 和 Ubuntu 均通过。后续在本地排课工作台接入补排、撤销和复核包。

## 2026-12-29 · Austin 全员保护换班的上界验证，未完成

上批远端已核 `e46cbb5c5ae02dcc99d63c73c74aa59be6b7b313`。进度表 89,500 行，新增 216 条公开课表仿真。冻结于 `9e4cdd371f7070d099c5eeba0d1ead3aa57ab612`。结果摘要 `6e3a720127509b98663a557ffec6f2c4656d5530c1a58fd92978a0dd77fe7d21`。902 条真实验收尚不可算。

- [全员保护换班](university/longhorn/neuro_follow/mobility/RESULTS.md)按时复核 216/216 个模拟条件，新增人数与上界均为 0。2,884 个既有完整获配人次均保留。与 v1 first 比，652 人次长空档恶化，110 人次换楼增加。与 v1c 比，八项指标全部维持原值。
- 在看似有余位的 24 个条件中，独立枚举 17、58 和 1,142 种可选课表，每个人分别至少占 2、1 和 1 份紧缺资源。三个瓶颈的总量仅为 3q，原有两组已用完。只有 4/216 达到模拟情景的算术线。
- `python -m university.longhorn.neuro_follow.mobility check`、同模块 `.report`、34 项测试及本地 `python -m university.longhorn.neuro_follow.mobility verify` 均通过，有三条第三方弃用提示。下一步溯源 P92 缺失时段，先核查资料，不用默认时段代填。

## 2026-12-29 · 保留每份既有选课的联合补排工具，未完成

上批远端已核 `7b8b693ad0c1122700e762b3a63493be1ee9c8a0`。进度表保持 89,284 行。此提交是可运行方法与自动测试。发布的 34 人样例只用于构造反例和本地操作核对，正式 902 个单元仍无可验收输入。

- [本地执行与复核](university/access/README.md)在已核验的课表上联合补排。同一学生先前已领的全部班号、课程及联选组件保留，个人四项负担不得增加。覆盖优先级同时检查受损组、毕业进度、首次有课和最差专业年级组。另列模拟人次、首选和获准替代。完整获配目标使用原始分母。
- `python -m pytest -q university/access` 32 项通过。16 个小型资格网络分别与穷举最优向量一致。覆盖 100 人 90 席、实验与跨列、外部占位、优先名额、少数组、输入遭改与超时。运行 `python -m university.access demo --folder output/access/first` 再 `python -m university.access verify --folder output/access/first`，构造例 N=34、K=3→24，零获配 19→7，新增完整 21 人，首次获课 12 人，两者可重叠，硬违规 0。下一步在本地工作台增加操作、对照和下载复验，并对原有所有可用历史测试输入作独立增量研究。

## 2026-12-29 · 四校的申请、排位与候补，未完成

上批远端已核 `9e4cdd371f7070d099c5eeba0d1ead3aa57ab612`。进度表 89,284 行，本批只增 7 条真实局部参考记录。902 个真实常态及应急单元仍无完整分母。

- [Princeton 和 Stanford](university/provenance/empirical_requests/SEMINARS.md)分别核对跨学期去重和年级口径。若 Princeton 的超过 1,200 名申请者逐年去重且范围对应，827 个参课人次最多覆盖 827 人，至少 374 人未体现在参与数里。若可按学期重复计数，保守下界降为 0。Stanford 的 1,176/1,762 能复原 67%，551/1,704 算不出报道的 23%。
- [Chicago 和 Dartmouth](university/provenance/empirical_requests/ROUNDS.md)保留校报时间、约数和限制。两种历史志愿解释在 276 个构造排序对中有 90 对相反。Government 5 候补净减至少 26 人，转正人数未知。
- 前批第 179 次工作流另有 Penn 检查出现同类导入错误，第 180 次修复已覆盖。只装开发依赖时 `python -m pytest -q university/provenance/empirical_requests` 79 项通过。另核对 Stanford 原表和 `python -S -m university.provenance.empirical_requests.round_check --fetch` 的 5 份网页。后续检索同学期、同范围的请求和处理结果。

## 2026-12-29 · Austin 全员保护换班预注册，未完成

上批远端已核 `5a20fa5b036be1dd98dabff8fb833d85e1803f4b`。进度表保持 89,277 行，902 个正式单元未验证。本次仅冻结方法。上层数据摘要 `e07b49a7ad6b6d51893a520e0192245e330e6f60eea82404409bcdbf6194520a`。

- [v1e](university/longhorn/neuro_follow/mobility/README.md)固定 216 个条件和 12,960 个模拟位置。允许原 832 名无损、652 名恢复和 1,400 名此前首次获配的模拟人次一同换班，每人八项指标不得更差。原来未恢复的 2,764 人次单列。用逐项整数计价和独立排课路径枚举检验新增人数上界。
- `python -m pytest -q university/longhorn/neuro_follow/mobility` 31 项通过，3 条 SWIG 弃用提示。核验远端后按说明设置三个本地来源，再运行 `python -m university.longhorn.neuro_follow.mobility run --revision <冻结提交> --folder output/local-texas/mobility-checkpoints`。单次尝试，不回填原验收。

## 2026-12-29 · Austin 两种保护的余位上界，未完成

上批远端已核 `059ed98c7ed32058d2c39291c458663063869236`。进度表 89,277 行，新增 432 条模拟。冻结于 `c536e272490556967117d56159cfb0beb7151d99`。结果摘要 `e07b49a7ad6b6d51893a520e0192245e330e6f60eea82404409bcdbf6194520a`。902 条真实常态和应急未验证。

- [报告](university/longhorn/neuro_follow/residual/RESULTS.md)每层保留全部 12,960 个模拟位置、2,884 个旧受益人。原本尚有 140 个算术差额。在锁定组，24 个有差额的情景无剩余完整路径。在允许 1,400 人次调整且保护个人八项负荷的组，每条可用路径需同一共享池，已无余量。两个试验各 216 个案例的实际增量和上界均为零。7,312 个模拟人次仍在等待首次获配，2,764 个原未恢复，均保留。
- `python -m university.longhorn.neuro_follow.residual check`、报告、31 项测试及本地三来源的 `python -m university.longhorn.neuro_follow.residual verify` 通过，3 条依赖弃用提示。下一步检查扩大可换班人群且不降低原个人权益是否仍受同一上界约束。
- 第 175 次工作流在 Windows 和 Linux 的两项坏文件测试均因先导入可选 PDF 包而失败。五个来源检查已改为先校验版本再加载阅读器。只装 `requirements-dev.txt` 的新环境与含研究依赖的环境各 57 项通过，旧失败保留。

## 2026-12-29 · Penn 年级和项目申请核查，未完成

上批远端已核 `da833618d64bd9e0f50cdd57815e61183fd61ea1`。进度表 88,845 条，新增三年项目统计及一门单课的真实局部参考。真实 902 项整校验收仍缺少逐人请求、资格与资源。

- [Penn](university/provenance/empirical_requests/PENN.md) 2024–25 年 1,445 次申请，303 名参与者。年级合计与地区合计分别对齐。2022–23 年分布总和 104%，无法在 198 人下还原，保持未知。2023–24 开课表与年报名单差异保留。申请次数、独立申请人及参加人数分开。不能由未参与反推拒绝。
- 三份年度 PDF 按文件指纹重读。可用 `python -m university.provenance.empirical_requests.penn_check --fetch` 与 `python -m pytest -q university/provenance/empirical_requests/test_penn.py`，10 项测试通过。原始文件只保留在本机。下一步交付 Austin 余位上界及其复核。

## 2026-12-29 · Berkeley 课程署名交叉核对，未完成

上批远端已核 `c536e272490556967117d56159cfb0beb7151d99`。[补充核查](university/berkeley/transfer_followup/PROFILE_CHECK.md)仅为既有模型的一项佐证，未重复求解或增加情景。进度表保持 88,841 条，902 项真实验收未核实。

- 六份学院单班页与两份课程注册页均以学期、课号、节号、班号、地点和到场状态复核。ECON 375、100A、301、1 的单一课程资料引用与署名一致。140 引用不同，101A 对应栏无卡片。保留共同授课标签的条件假设，不推定实际逐次出勤或真实通勤时间。
- `python -m university.berkeley.transfer_followup.profile_check --fetch` 本机再查通过，8 项配套测试通过。仅持久化相等与缺失判断。无个人资料页、联系方式或姓名。下一步检查 Austin 余位两种保护的上界与实际可行解。

## 2026-12-29 · Austin 余位实验冻结，未完成

上批远端已核 `45c5d2d778a7be4f95c96da9302da92efb67a6ec`。新登记 [v1d](university/longhorn/neuro_follow/residual/) 摘要 `fb7f47ba034f6b3f9869b57881bc369bf2dff722f5145e6b561050dca1a8da2e`。只提交事前方案及程序，沿用 88,841 条进度，真实 902 项仍未验证。

- 216 个条件均原样保留。已恢复与未受损的 1,484 个模拟人次不得移动。上次首次获配的 1,400 人次在锁定组不动，在个人保护组八项负担逐项不劣才可改，任何已获服务者不得掉课。
- `python -m pytest -q university/longhorn/neuro_follow/residual` 28 项通过，3 条 SWIG 弃用提示。设置之前的三份本机投影，按说明运行 `python -m university.longhorn.neuro_follow.residual run --folder output/local-texas/residual-checkpoints --revision <本次完整提交>`。每个条件 60 秒，两组共用一次计时，超时保留。

## 2026-12-29 · Berkeley 教师转场与学生资格保留，未完成

上批远端已核 `3c2db26d6e62512cd05f615992a55fb7196ded09`。实验冻结 `75a82b7004193de34c2f659c4c353c2c3d1e7fdf`，结果摘要 `11b766e4bdf73d74c7c95384cce26060005d09ce7e231c10fc1ad41c1a88720e`。进度表 88,841 行，新增 1,026 条 public_simulation，真实 902 条验收仍空。

- [复核结果](university/berkeley/transfer_followup/)中 378 项教室重叠、162 项教师转场冲突、296 项既有受益人缺位、54 项外部资格未知、136 项条件性保留。54 份父安排中 38 份至少有一种保留方案。16 份没有，含对每名联选者至少新增 13 次长课紧邻的反例。30 项整组互换均不能保留全部旧受益人。既有 24 个被否决案例均留档。
- `python -m university.berkeley.transfer_followup verify` 和 `python -m university.berkeley.transfer_followup.obstruction` 已重放，21 项测试通过。所有原人保留方案仍有师生负担恶化。继续核实 375 跨楼与资格，真实同一教师及授权仍待核对。

## 2026-12-29 · 主修准入门槛与校外对照，未完成

上批远端已核 `a95494e28cecece42dd142991ad2518be2d286bf`。进度表共 87,815 行。新增 41 条真实局部参考，902 项整校常态与应急仍缺逐人数据。

- [准入](university/provenance/empirical_requests/ELIGIBILITY.md)对照作者公开表中 39 校五个领域共 195 项。2019 年 14 校有 45/61 个所列开设领域带标记，2022 年另 25 校为 18/93，样本与年份均不同。BC 和 BU 的校内转学院要求单列，未并入这两组。作者公开原表、四校历史观测总量及两份官网复查通过。
- [Purdue 校外资料](university/provenance/empirical_requests/EXTERNAL.md)核查同一研究两版论文中的请求、未入班与分母差异，不新增目标校或进度行。可复核 `python -m university.provenance.empirical_requests.eligibility_check --fetch` 及 `python -m university.provenance.empirical_requests.external --fetch`，两组共 19 项测试通过。下一步验收 Berkeley 转场计时及反例。

## 2026-12-29 · Austin 恢复上界与首次补排，未完成

上批远端已核 `582ad46bdcf397bd478f2e13b896ee5a9fc14d6d`。进度表 87,774 行。新增 864 条公开课表模拟，真实 902 个验收仍未核实。实验冻结 `2cb924c84b1bc4ac90de5ccc0cb4eb959e460833`，结果摘要 `56226d74e1670d31e5afba8b62394e9b2efe6bb4344a623c9a2d9f3cb33b5b97`。

- [明细](university/longhorn/neuro_follow/events/RESULTS.md)中四阶段分别保留 12,960 个模拟位置。原 4,248 个完整获配人次中 3,416 个受筛查影响，只换 UGS 恢复 0 个，六组重选恢复 652 个，达到个人负荷保护与共享池的条件上界。832 个未受损者均原位。2,764 个未恢复中 2,662 个没有受保护的时段组合，102 个受共享名额所限。另有历史未完成者 1,400 人次首次获配。最终仅 4/216 个条件达模拟目标。
- `python -m university.longhorn.neuro_follow.events check`、报告、18 项测试与设置三来源后的 `python -m university.longhorn.neuro_follow.events verify` 均通过。独立重读 24 组成对时钟。不得将活动票额未知或 11,422 项期末缺时刻判为许可。继续追查剩余 140 个算术上界差额。

## 2026-12-29 · UC 候补、拒绝与通识课体验，未完成

上批远端已核 `75a82b7004193de34c2f659c4c353c2c3d1e7fdf`。新增 Berkeley 两个春季与 UCLA 一次毕业生问卷，共 3 条真实局部参考。进度表 86,910 条，902 项真实验收未核实。

- [核查报告](university/provenance/empirical_requests/ACCESS.md)保留 4 门同为单班的数学课和当时的全部可见多班说明。2013 年春季开课前第六周，按单班候补去重假设，拒绝但不在同班候补名单的记录范围 43–113。资格不符也在拒绝中。Math 1A 的 83 若改读为 63，范围变成 23–93。两份截图来自同一数据。19 个对照数字的取样变动已记录。
- UCLA 同一题按入学渠道分别用 262、3,466 作为答题人数。三份官方 PDF 的指纹、图表与区间核查已通过。复核入口 `python -m university.provenance.empirical_requests.access_check --fetch`、`python -m pytest -q university/provenance/empirical_requests/test_access.py`，12 项测试通过。下一步接入 Austin 计时并逐人复核的重排结果。

## 2026-12-29 · Berkeley 教师转场与讨论班重排预注册，未完成

上批远端已核 `21ae3ec511441c8e855f697305abb2cccaed59c4`。本次先冻结 [v3c](university/berkeley/transfer_followup/DESIGN.md)，延期至正式计时后记录结果。维持 86,907 条进度和 902 项未核全校验收。协议 `9e95c67c4cfcf9bb162dace228fe37438c96e867c480b675f3e9583f25200e8e`。

- 全部 54 个有见证的父方案每个比较 19 种候选，并另追踪原先 24 个被教室占用否决的单元。保留 15 分钟转场、固定课时、原受益人及原考试安排。教师同一性和调班许可未获确认。约束通过不代表获批。
- `python -m pytest -q university/berkeley/transfer_followup` 本机 16 项，`python -m university.berkeley.transfer_followup.evidence` 离线通过。下一条命令 `python -m university.berkeley.transfer_followup run --folder output/berkeley/repair-run`，单线程、每项限时 60 秒，保留打断记录。

## 2026-12-29 · Berkeley 课程选择偏好证据，未完成

上批远端已核 `852755fa28d4a290e48647d3621a9341e97d97e0`。新增一条真实局部实验参考，进度表共 86,907 行，902 项真实整校验收仍为空。

- [选择实验](university/provenance/empirical_requests/BERKELEY.md)涉及单学院 61 名本科生的问卷。论文 3,355 次判断，换算每人 55 次，比预注册每人 60 次少 5 次。作者的固定版目录没有最终配对表。图 4 的三个合计分母 1,708 为条件性复算，不能据此补入个人注册、推导选课人数或负荷因果权重。
- `python -m university.provenance.empirical_requests.figure_check` 和 `python -m pytest -q university/provenance/empirical_requests/test_berkeley.py` 通过，11 项。作者仓库 API 再查先超时后限流，用固定提交的 Git 树 6 项逐个核对，`python -m university.provenance.empirical_requests.source_check --fetch --inventory tmp/dec29/paper-inventory.txt` 已通过，在线同时复核论文和登记。继续单独核实拒绝记录的统计单位。

## 2026-12-29 · UCI 可筛选工作簿，未完成

上批远端已核 `2cb924c84b1bc4ac90de5ccc0cb4eb959e460833`。本次 [十张表](university/provenance/irvine_term/irvine.xlsx)展示已进入进度表的四期档案，不另计四个学期或排课样本。仍有 86,906 行，902 条真实正式记录全部未验证。

- 1,624 行，23,413 个非空单元格，1,625 条公式及 1,624 个链接。逐格验证和第二个读取器的独立交叉检查均通过。十张表的预览范围已检查。8 种人为篡改测试均拦截，本模块 49 项测试通过。已绑定版本与本机重新绑定的 SHA-256 均为 `631af3f4c5f01a856aac8f134decc7ab780ad0f651eafa3a3f45b3204b288e40`。没有在所有版本的 Excel 中验证显示，也未重新直连所有原 HTML。
- [重建](university/provenance/irvine_term/METHOD.md#filtering-the-workbook)用 `python -m university.provenance.irvine_term.workbook --out output/local-irvine/linked.xlsx`，须新路径。接着检查 Berkeley 的课程选择研究与实际注册差别，保留旧结论和未核实请求。

## 2026-12-29 · Austin 强制活动与考试重排预注册，未完成

上批远端已核 `a1d44c4d45fcc90aa675974e94a014604b6b47a8`。本次只冻结 [v1c 研究协议](university/longhorn/neuro_follow/events/README.md)与可执行代码，研究摘要 `7ff22add36b4f93ca6ff7ac6bd77d72283cbd918ddcf88e3f999eb7b78d956aa`。沿用 24 组、216 个条件，4 个阶段共 864 个单元，每阶段 12,960 个重复模拟位置。原来 8,712 个缺额一律保留。正式 902 项未知，进度表保持 86,906 行。

- `python -m pytest -q university/longhorn/neuro_follow/events` 本机 13 项通过。下一条命令按说明配好三份本地投影后执行 `python -m university.longhorn.neuro_follow.events run --folder output/local-texas/event-checkpoints --revision <本次完整提交>`。单线程一次，60 秒每组，另计准备和独立审计。保留超时和中断标记，禁止优选重跑。

## 2026-12-29 · UCI 全目录四个时点核对，未完成

上批远端已核 `36dcda4b3c00723e6e853d7e862b5ff8f71d3e59`。进度表 86,906 行，本次只新增四条真实局部参考。正式 902 项仍缺少可配对的真实需求、资格及资源。

- [UCI 报告](university/provenance/irvine_term/)核查 4 份索引和 496 个目录页，4 个日期累计 42,917 条代码。5 月 2 日本科课号 5,916 条，仍有 1,838 个零学分组件。776 条请求次数低于本班登记数。368 组相互确认的本科合班里有 28 组 Max 不同，另有 6 个跨列目标未出现在索引。
- [方法](university/provenance/irvine_term/METHOD.md)保留 2 月 14 日的两个单向关系、2 月 21 日的 214 条窗口前登记、2 月 28 日的 4 个已关闭候补栏。两套读取、SQL、CSE 先前子集校验均通过，工作目录 `tmp/dec29/uci_scope/c` 只保留本地处理过的公开表。原站 TLS 直连超时，未验证所有原 HTML 格式。可运行 `python -m university.provenance.irvine_term --directory tmp/dec29/uci_scope/c`。公开版用 `python -m university.provenance.irvine_term`、`python -m university.provenance.irvine_term.report` 和 `python -m pytest -q university/provenance/irvine_term`。下步整理可筛选表，继续验证资格及席位规则。

## 2026-12-29 · 英文展示页与逐校统计更新，未完成

前一批远端已核 `bc427178f37b064a4a02b93dce9e5911a74ca17a`。使用已有汇总重建两个离线案例及 [41 校表](showcase/schools.md)，不新增研究成绩。进度表 86,902 行，902 项真实全校指标仍待验证。

- 现有分母 4,332 项中，4,327 项有跨版来源。重点 115 项中 110 项能追溯来源，22 项有 2026 秋或 2026–27 年度证据。612 条四年示例的核查范围只有 35 所学校，不能推到所有专业或当前版本。
- `python -m university.showcase --check`、`python -m pytest -q university/showcase` 的 11 个测试通过。[浏览体验核查](university/showcase/design-qa.md)覆盖 17 个宽度、两种触屏模拟、1,640 个有序学校组合、6,228 个取消目标、115 条目录导航和 41 个请求来源。已在 Chrome 从离线总览下载并实开第二个案例。未用实体手机、其他浏览器或读屏软件验收。下一步复核远端单文件哈希和原始来源。

## 2026-12-29 · Berkeley 讲座与讨论班联动实测，未完成

上一批远端已核 `a4139546a2f1ef4026fda825ca688250ab173255`。程序冻结于 `3332346502d7fe9a96658cfa769b4c200b6db1db`。新增 234 个公开课表仿真单元，进度表 86,902 行。全校真实 902 项未验证。

- [Berkeley 联动改时](university/berkeley/linked_followup/)保留 96 个有效优化单元、12 个原始对照、72 项时刻排除和筛选后 54 项跨层固定冲突。72 项时刻排除中另有 24 项也遇到固定冲突。一个 10 分钟转场样本的两个方案都从 4,780 提高到 4,822/4,825 个完整安排，却分别影响 69 人和 447 人。后者为 354 人新增长空档。15 分钟条件受 13 次固定转场冲突影响，条件解不能计作完整成绩。
- 17 项测试通过，`python -m university.berkeley.linked_followup verify` 已重建全部档案，`python -m university.berkeley.linked_followup export --folder output/berkeley/linked-tables` 导出 20,412 项时钟筛选与逐项分组统计。下一步核实共用标签和未公布的院系占用。

## 2026-12-29 · Austin 逐人空档与名额对照，未完成

上批远端已核 `3332346502d7fe9a96658cfa769b4c200b6db1db`。本次分析冻结于 `445b08f18499dfc69dc19abc498fc998aebde433`。新增 576 项 public_simulation，进度表 86,668 行。902 项全校真实指标都为空。

- [长空档报告](university/longhorn/neuro_follow/RESULTS.md)含 432 次策略对照和 144 次假设名额敏感度对照。相对上版个人保护方案，4,248 个完整获配配对人次中 3,636 个长空档减少，612 个持平，八项指标无人次变差。每项策略的 8,712 个未获配人次仍计入覆盖分母。相对最初的覆盖方案仍有 1,196 个长空档变多的人次。
- `python -m university.longhorn.neuro_follow verify` 以三份投影重放，报告与 16 项测试通过。可用 `python -m university.longhorn.neuro_follow.report --csv output/local-texas/filtered` 导出。下一步检查后续 P95 活动资料带来的 1,056 人次碰撞，保留原试验和双对照。

## 2026-12-29 · Berkeley 讲座与讨论班联动实验冻结，未完成

上一批远端已核 `445b08f18499dfc69dc19abc498fc998aebde433`。进度表仍为 86,092 行，未新增结果。902 项正式验收指标继续为空。

- [预登记的 v3b 对照](university/berkeley/linked_followup/DESIGN.md)覆盖 18 套既有需求、六个讲座时钟组合和两个保护条件，另保留 18 个原时钟对照。检查 20,412 组讲座与讨论班时刻。13 个周三的跨楼间隔不足 15 分钟，源标签同一性仍未获证实。保守审查保留固定阻塞。
- 预检 `python -m pytest -q university/berkeley/linked_followup` 通过 11 项，小例 52 组。旧 v3 的 108 项已经重放。程序指纹 `84504de040ba65f7aa8e0b1fff8328a0a21a76202332b6c7bfbf91f1760d8814`。下一步按目录说明执行一次全量、归档并逐条核验。

## 2026-12-29 · 冻结 Austin 逐人空档与假设名额对照，未完成

上一批远端已核 `e092b83df2a4c7022ecafc65566f2165c775b9d0`。本次只冻结分析和测试，进度表保持 86,092 行。902 项正式全校验收仍为空。

- [Austin 长空档对照](university/longhorn/neuro_follow/)保留原 24 个面板、九个人数与资源组合、全部原需求及未排上者，比较两个保护策略。单列每个假设同额下界与前一档能否给出同表见证。不是实际扩容。
- 已核三份本地输入及父版本，`python -m pytest -q university/longhorn/neuro_follow` 的 12 项测试通过。程序指纹 `ffc7ac15213c0f5ec6091b508be4939928a03c3839d051256d7e1475af4db9fd`。下一步按文档的 run、collect、verify 执行和复核。

## 2026-12-29 · 实测 Moody 设施停用，未完成

分析冻结并核验 `87ec3b8f44c9f8723847ee83aefc6897efd4faa3`。进度表 86,092 行，新增 369 个 public_simulation 单元。902 项真实全校验收的 N、K、硬违规和通过状态均为空。

- [Austin 报告](university/longhorn/INTERRUPTION.md)保留 123 个停用事件。353 个有损害且经独立重建两个目标，15 个无损害，1 个超时。楼内调换和跨楼方案分别有 4 和 8 个单元保住至少 95% 的活动。学生获配、人员通勤及房间使用权并未核实。
- 整栋 CMA 停用至学期末的跨楼方案超时，事后按单间恢复上界相加，至多保住 967/2,636 个活动，缺口至少 1,538。原结果没有替换。已跑 `python -m university.longhorn.interruption check`、`verify --authorized-local`、`python -m university.longhorn.interruption_report --check` 及 25 项测试。可离线复验公开结果，原始投影及 39 个网页仅限本地。下步对照分解求解与完整人员路径。

## 2026-12-29 · 冻结 Moody 设施停用求解与校验，未完成

上批远端已核 `8a1d26a9b4ae290de0561f035b830f7334920da1`。本次冻结方法和代码，没有新增案例成绩。进度表保持 85,723 行。902 项真实全校验收仍为空。

- [方法与原始资料说明](university/longhorn/INTERRUPTION_METHOD.md)规定 38 个房间及 3 栋楼、三个影响期、三种方案，共 369 个公开课表仿真单元。以受损活动日为单位，不能据此计算学生获配或恢复率。相同标签、占用、辅助设施、容量与替换资格均单独审查。
- 本地已核 39 个设施页面及两份课表投影，运行 `python -m pytest -q university/longhorn/test_interruption.py university/longhorn/test_moody.py`，22 通过，结果档待生成跳过 1。分析摘要 `c82c91ea071b93a11e5f03f5b49b0391562083ed519f764c5dcaf4939279458e`。下步在已配置本机输入路径的环境执行文档中的一次性 run、collect、verify。

## 2026-12-29 · Dartmouth 选课结果与公开数据集筛选，未完成

上批远端已核 `6c70a687a0130d5b03ab98e840feb01a68f20106`。进度表 85,723 行，Dartmouth 新增一条真实局部参考。跨校检索没有新增验收结果。902 项真实全校指标仍然未知。

- [Dartmouth](university/provenance/request_supply/DARTMOUTH.md) 的零获配人数降幅不能换算成拿齐课程的比例。分别按精确数值和最近百分点重算，有 3 和 20 对可能的整数，均非已知观测。
- [DataCite 核查](university/provenance/request_supply/DATASETS.md)涉及 18 组、38 页元数据，合计 2,307 条、去重 2,229 个 DOI。人工检查 15 个候选描述，分页总数有变化。未读取所关联的个体数据。已通过 `python -m pytest -q university/provenance/request_supply` 的 36 项测试及 `python -m university.provenance.request_supply.dataset_review --compare tmp/dec29/request_supply/meta2` 的本地重放。下一步在保护个人完整获配的前提下测试零获配与空档指标。

## 2026-12-29 · 师生和开课数据核对，未完成

上批远端已核 `7f15f58b75b968ba340180bedc8d2070b0d73214`。进度表 85,722 行，新增 18 项真实局部参考。902 项真实全校验收仍为空。未从职称或专业登记推定可用课时或真实需求。

- [四校教学统计](university/census/teaching_load/)附可筛选工作簿。五份报告在线与缓存复查，521 项班级统计中 485 项数值、36 项缺失。保留 UNC 两个合计差额，Florida 两个比例无法由已列分母和整数分子一次四舍五入得到。
- 已跑 `python -m university.census.teaching_load check`、`replay`、`replay --cache tmp/dec29/teaching_load`、对应目录 19 项测试。工作簿 335 行、506 公式已复核。未用桌面 Excel 实测。下次可从项目根运行 `python -m university.census.teaching_load.workbook_audit university/census/teaching_load/journalism-teaching.xlsx`，再查课程与教学班权重的区别。

## 2026-12-29 · 核查逐校选课请求来源，未完成

上批已核 `3e07a077bfac568b9579e24a12109ac7809ffb6f`。进度表 85,704 行，新增 41 条 real_partial/reference_only。尚无一份已核实的全校请求与当期资格、席位、合班、可用师资及场地的联表。902 项正式分母、分子、违规与通过状态继续留空。

- [逐校登记表](university/provenance/request_supply/)复核 41 个校方来源。123 批中逐校合并后合计 1,102 个搜索结果网址，包含无关页面，不能当作已核查档案数。MIT 四份字段字典合计复核 34 项声明。已跑 `python -m university.provenance.request_supply.channel_report` 及对应 16 项测试。
- 如需重查公开字段，执行 `python -m university.provenance.request_supply.channels --dictionary`。下一步核验 UCI 公开学季代码与教师统计的缺失项，继续处理各类请求和已占席位的区别。

## 2026-12-29 · 公开英文分组与负荷交互页，未完成

上批已核 `6194e9c8336ba20470869d8927fa84025fe0889a`。本次为既有三套研究的只读视图，不新增求解记录，进度表 85,663 行。902 项真实验收指标仍空缺。

- [招生图文入口](showcase/rights/README.md)及[单文件交互页](showcase/rights/index.html)展示 41 组校历、294 个参考或候选条目、943 个分组、820 个独立目标和受保护个人的得失。通过 `python -m university.coordination.rights_ui --check` 和 `python -m pytest -q university/coordination/rights_ui`，共 16 项测试。Chrome 复验 1,108 个选项、69 个布局与 320/1280 宽正反向键盘焦点，未产生网络请求或页面错误。没有用实体手机或读屏软件验证。
- [离线复核方法](university/coordination/rights_ui/README.md)。下一步对比更新后目录快照及盲测分支证据，继续复核 UCI 与突发重排。

## 2026-12-29 · 重新核验历史登记投影的两个上界，未完成

上批远端已核 `5d4306079e80eba450ac3b94aa8f5b222ae4ea59`。新增 16 条公开数据投影，进度表 85,663 行。真实全校验收 902 项未获必要数据。

- [Cornell 完整图复算](university/ithaca/CLUSTERS.md)。冻结代码 `272751e`，实测提交 `8aec686`，Node 24.19.0。全部 16 个时段数均限时交付，7 个给出无冲突见证。独立冷重放指纹 `8a5bb253afefac29edafcce2b2d7b91c69770bb7d9927a2862163b1333db6f3c`。联合档 24–28，本科编码档 16–20，仍含未决区间，不能用于正式成功率。复核 `python -m university.ithaca.cluster_results` 和 `python -m university.ithaca.cluster_study replay`。
- 两次 Ubuntu 全集运行在同一个进程峰值断言失败。改用小型解释器单独启动该有限用例，保留同样双进程内存和时间上限，新增超限反例。两套局部测试共 17 项通过。下一步核实双方远端 CI、招生展示和 UCI 学期来源边界。

## 2026-12-29 · 选课请求的计数口径和临界反例，未完成

上批已核 `8aec6868f1b36247deb4cff0190c7ff3af4a41b8`。新增四份 UCI 真实局部统计及两份独立合成反例，账本 85,647 行。902 项真实全校验收仍无合格样本。

- [UC Irvine Spring 2014](university/provenance/request_supply/IRVINE.md)复核 4 个校方日期、24 个院系页面及其索引。5 月 2 日相关 209 个代码经互指合成 69 个组，35 行本码登记量超过请求数。WL 未报告不能当零。保留代码口径、合并口径及不一致项，均未当作校方可授权的余席。网页工具核查后用两套解析和本地暂存文本复算。直接主机 TLS 取源未跑通。
- [合成反例](university/provenance/request_supply/COUNTEREXAMPLE.md)保持每课的请求边际、资源及所见登记一致。两种原始请求归属对应精确上限 19/20 和 18/20，联合求解和穷举相符，不能从边际数值反推 95%。`python -m university.provenance.request_supply.irvine_report`，`python -m pytest -q university/provenance/request_supply/test_irvine.py`，15 项通过。下一步核验 Cornell 完整图的新上界和公开源重放。

## 2026-12-29 · 41 种校历三权重个人保护试验，未完成

上批远端已核 `272751ed31b0410a0cd803eaf7ed16cba63f81bd`。新登记 123 条合成对照，账本 85,641 行。902 项真实全校验收仍缺必要输入。

- `db1443c` 的[原方案保护试验](university/coordination/CALENDAR-COMFORT.md)覆盖 82,432 种组合。82,374 种改变教师任课门数，其余中 3 种改变接触总量、11 种硬违规、3 种伤及个人。每校只余原方案。三组权重都未能降低双方峰值。独立复核 `python -m university.coordination.calendar_comfort_study verify`。
- [通勤总量持平下的获益与损失](university/coordination/CALENDAR-COMFORT-VETOES.md)另审查未获采纳的个体后果。`python -m university.coordination.calendar_comfort_vetoes`。不假设实际在读人员的通勤时长。
- 下一项 `python -m university.ithaca.cluster_study run --out output/dec29/clusters`。保留每个已开始单元，任何超时不可当成不可行。

## 2026-12-29 · 保留获益和受损者的冲突搜索冻结，未完成

上批已核 `db1443c16bee6c4e8c21d86ed2339989319293cb`。三权重校历实验正做独立归档。总账 85,518 行，902 项真实全校验收均尚未取得合格输入。

- [Cornell 时段试验](university/ithaca/CLUSTER-METHOD.md)按原登记测试全部 16 个时段数，包括已由权重界排除的本科编码 15 个时段。按受冲突人数、按人累计的冲突对、冲突边及并发负荷的顺序比较完整方案。只写聚合计数和指纹。每项单种子、单进程搜索，不得选择性重启。
- Node 24.19.0 和 Python 联合测试 `python -m pytest -q university/ithaca/test_clusters.py` 通过 5 项，覆盖所有 1,024 张五节点图、125 个有重复共选的构造、31 位掩码、超时和篡改。下一步 `python -m university.ithaca.cluster_study run --out output/dec29/clusters`。

## 2026-12-29 · 41 种校历下的个人保护和三组权重冻结，未完成

上批已核 `26e3e1c25eae2499a6a8d706a196ec3e98b8b013`。本次对应 `8a98f54` 的[预登记](university/coordination/calendar-comfort-protocol.json)，冻结数据一致性、可变教室和日期候选、权重、独立审查和单次计时代码。26 项本地微型与反例通过，已复验原有 41 份输入。尚未纳入本次新观测，账本 85,518 行。902 个真实全校单元仍缺必要资料。

- 下一条 `python -m university.coordination.calendar_comfort_study run --out output/dec29/calendar_comfort`。每校只进行一次搜索。保留 Illinois 未获全套课程者，逐人保护原学业结果及既有负荷上限。检验双方的全体及共同活跃人群 P95，统计个别日期改善和退化。

## 2026-12-29 · 逐人逐日保护下调整上课时刻，未完成

上批已核 `19f2aa8c44fdb48a84eab234ba692b808a10af7d`。按 `5bd7b17` 登记的方法保留八条合成结果。进度表累计 85,518 行，902 项全校验收无新增真实输入。

- [逐日保护](university/coordination/PROTECTED-CLOCKS.md)对 7 份可重建课表和 1 个原求解 UNKNOWN 独立回放，14 项测试通过。50,000 人联排版本在全部原选课、教师、教室和日期固定下改动 119 项时刻。7,400 名学生、29 名教师的至少一项受保护指标改善，未见受保护指标退化。双方每日强度峰值 P95 保持 480、240。未取得主目标改善。提案 1.524 秒，含重建、独立检查等共 77.794 秒。
- `python -m university.coordination.protected_clocks_study verify`。对原始及扰动后的两份输入均做审核，原个人标识仅为虚构。下一项 `python -m university.ithaca.weight_results` 核实历史上下界后按独立登记试验联动改色。

## 2026-12-29 · 条件分组及一年级校历证据，未完成

上批已核 `0563b21e411408fdf9a8127fa4d48b3883322960`。本轮新增 41 条合成上界、7 条合成候选和 1 条真实局部校历研究。累计 85,510 行。902 个真实全校单元尚缺原始需求及同学期资源证据。

- [权益核对](university/coordination/CONDITIONAL-GROUPS.md)用 `4f9986b` 冻结版本。合成 943 个分组上界和固定课表 820 个独立目标各有匹配见证。Illinois 保留已获课程后请求单元 316→328，原先完整的 72 人不变。12 人单日峰值上升，加入个人保护后无增量。对照 41 校和假想换人损失均已归档。`python -m university.coordination.conditional_groups_study verify`。
- [Notre Dame 的 Moreau](university/provenance/notre_dame_moreau/)单列 2026 秋 5 个归属争议班、2027 春试点 20 班与明细 17 行冲突。`python -m university.provenance.notre_dame_moreau --out output/dec29/moreau/next`，输出目录需新建。两模块 65 项本地测试通过。
- 下一步 `python -m university.coordination.protected_clocks_study run --out output/dec29/clocks`，保留未取到原始候选的行。

## 2026-12-29 · 复算时段下界及专业目录第十六版，未完成

上批已核 `4f9986b210c25e2394957ac9ae1a5dc81082d175`。新增 16 项公开登记投影、41 所学校覆盖快照和 5 份来源复核，累计 85,461 行。902 项真实全校指标保持未知。

- [Cornell 2019 投影结果](university/ithaca/WEIGHTS.md)。冻结版本 `9626d37` 单次试验 16 项均在限时内，已从校验和匹配的公开源独立重复全部 16 组，重建摘要 `925b35575431cacdcdf4c265fa2c8ce5e3618253cfb3e840fb56003361c0bfdd`。本科编码档下界 15→16，联合档 24 不变。一个主问题未解，保留最后权重的独立整数证明。复核 `python -m university.ithaca.weight_results` 及 `python -m university.ithaca.weight_study replay`。
- [目录核对](university/catalogs/pathways/recovery/)复查 11 份 PDF 的 23 页、1 张 HTML 和两条重定向，形成 4,327/4,332 项跨版资料关联。一项现行和三项历史依据分别列示。请执行 `python -m university.catalogs.pathways.recovery.coverage --full`。相关本地回归 24 项通过，未分发原始记录。
- 下一步从已登记的合成条件试验回算各组及个人代价，并检查 Moreau 时段来源。

## 2026-12-29 · 保护既有获配的条件实验代码冻结，未完成

上批远端已核 `9626d37f6fbf9a3df4c352f01b903c60639aa495`。本次冻结[条件试验](university/coordination/conditional-groups-protocol.json)的独立上界、有限反例、权益保护、候选求解与计时复核。保留原始 41 份合成校历案例及其 6 项对照。试验不参与真实验收，进度表仍为 85,399 行。

- 本地测试 `python -m pytest -q university/coordination/test_conditional_groups.py university/coordination/test_conditional_replay.py`。下面执行 `python -m university.coordination.conditional_groups_study run --out output/dec29/conditional`。仅恢复登记匹配的记录。各组最优值不能合并，不把未发布的换人诊断用于撤回任何已获配权益。
- Cornell 加权下界 16 项已完成冷复算，完整聚合归档另行登记。902 个真实整校单元仍待校方数据。

## 2026-12-29 · 登记冲突时段下界算法冻结，未完成

上批远端已核 `09b101471273e46a2d35196ade8e0883c4fce40f`。保留 [Cornell 原协议](university/ithaca/fractional.json)。本次只冻结算法及测试，尚未计入新观测，进度表仍为 85,399 行。主协议下 902 项真实全校验收仍缺必要数据。

- 两个独立的带权无冲突集合算法已对照全部五节点小图、两组权重和四种搜索预算。嵌入五环、整数边界、破坏证据和中断试验均通过。命令 `python -m pytest -q university/ithaca/test_weights.py university/ithaca/test_weight_study.py`。
- [方法与复现](university/ithaca/WEIGHT-METHOD.md)。下一条命令 `python -m university.ithaca.weight_study run --out output/dec29/weights`。如有中断保留已开始记录。研究仅给历史登记抽象时段下界。

## 2026-12-29 · 41 个案例缺课诊断和 BU 培养路径学分对账，未完成

远端已核 `229d8ae9651bbfcd14aafbc8c994a8977a6e6f4e`。本次增加 41 条合成上界和 1 条公开课程资料，进度表 85,399 行。真实全校 902 项均未获得完整输入。

- [分组和原始选项诊断](university/coordination/CALENDAR-DIAGNOSIS.md)保留全部原课表与相同人员的六组对照。Illinois 情景中 44 人缺 R2、12 人同时缺 R2 和 R3，56 人均未满学分。128 人各自可行，固定开课选项下共同核心讲座等限制将总获配人数限制在 72。未把单组上界合并成联合成绩。复核 `python -m university.coordination.calendar_diagnosis_study verify`。
- [Boston University](university/catalogs/pathways/bu_calendar/) 的 202 个旧编号对应 194 份归档和 192 个规范来源。33 份样例路径含 1,381 个课程位置，25 份可比学位总数中 24 份相符，Global Music Studies 四年合计 127，与最低 128 仍差 1。六张衍生表从本地存档复算后逐字节一致。离线复核 `python -m university.catalogs.pathways.bu_calendar`。

## 2026-12-29 · 恢复提交 MIT 十年统计表与合成课表变动核对，未完成

12 月 27 日的实验与原始时间戳保留。12 月 29 日确认原开发分支和本机尚未分叉，前次提交两端 CI 通过。冻结[群体与部分选课条件分析](university/coordination/conditional-groups-protocol.json)。原草案时间是本机编写时刻，正式冻结以本次远端提交为准。原始合成 72/128 基线不得替换。

远端已核 `8a98f549b8367c1ba6378d976ce41a98e34969f2`。新增 60 项合成成对比较，进度表 85,357 行。MIT 工作簿复用既有年度观测，未重复增加分母。41 所真实全校的验收值仍无法确定。

- [MIT 表格](university/provenance/mit_calendar/mit.xlsx?raw=1) 9 张表、13,387 个非空单元格、136 个公式、1,583 个链接对应 44 个来源。独立核验 `python -m university.provenance.mit_calendar.release --out output/mit-verified.xlsx`。8 次可逆修改复算通过，单独导出并复核副本和原件 SHA-256 均为 `40cad2535ce51f47507dc571a08d23a7f4c968e0cb8be16325fc3d9fc754edd7`。辅助预览在 Windows 写出图像后退出异常，10 年数据的正式生成路径已移除此依赖，9 张表逐页复查。相关工作簿和对照测试合计 19 项通过。
- [排课变化](university/coordination/PHYSICAL-CHANGES.md) 60 对预登记对照中 43 对双方均有校验通过的课表，剩余 17 对无法计算变动，不计为 0。50,000 人对照中，按授课组、时刻、教室等物理变化去重后 3,025 班有变化。属于开学前的合成候选，不据此授权改动已公布方案。复核 `python -m university.coordination.physical_changes_study verify`。

## 2026-12-27 · 41 套校历无提示重排、5 校研讨课志愿证据，未完成

远端已核 `7b2adec49dcc7abb82b19aa4ec25474f4117c1eb`。新增 41 组合成常态结果及 5 条局部资料，统一表 85,297 行。真实全校 41 校 × 22 项仍缺完整需求与资源。

- [校历逐校记录](university/coordination/CALENDAR-ROUTING.md) 保留 29 个开发与 12 个已观察迁移案例，顺序打乱、无原配班提示，合成学生及资源均不变。41 组均进入联合求解，40 组全获配，Illinois 72/128，23 组中 11 组低于 95%，最低 0/32。相对只优化完整人数的同 K 解，38 人受益且 38 人受损。复核 `python -m university.coordination.calendar_routing_study verify`，另冻结失败诊断代码和体验试验协议。
- [研讨课](university/provenance/seminar_demand/) 仅 Princeton 报告明确未获该课席位 83 人。Harvard 与 Northwestern 的申请差额不推断为实际拒绝人数。Stanford 写作选项互斥，CMU 2013 年旧数据保留全部 308 人及报告内部差异。复核 `python -m unittest university.provenance.seminar_demand.test_review`。本批相关 17 项本机通过。

## 2026-12-27 · 事前改变排法能否保护受损者，未完成

远端已核 `11ee6583afc0120318c65f9fc7b2c5c3d20fa262`。两个研究各 8 个合成必要条件，已独立冷复算，统一表 85,251 行。上界行的 K、recovered、pass_95 均留空。41 校正式数据仍缺。

- [教学能力上界](university/coordination/FACULTY-CUTS.md) 从合格教师和负荷限制推导必须取消的班次下限，不把放松问题中的匹配视作课表。复核 `python -m university.coordination.faculty_cut_study verify`。
- [事前排法](university/coordination/ADVANCE.md) 800、4,000、10,000、50,000 人四档双事故下，保持同样资源、事前全员获配、未受影响者不丢课，至少 150 人无法完整获配，受影响集合最多 600 人，故恢复率最多 75%。原课表固定组的 150/300 仍单独保留。单事故上界为 100%，仅表示未排除。复核 `python -m university.coordination.advance_study verify`。

## 2026-12-27 · 两校平时与期末冲突、41 校时段试验冻结，未完成

远端已核 `47bbed62b93690f7f0fef2a7632480ff103ffab6`。新增两行局部公开证据，统一表 85,235 行。41 校 902 项正式验收均未取得完整输入。

- [Michigan](university/policies/michigan_winter/) 2027 冬季 CSP 的 56 个班相互比较，1,451 对不同课程中有 242 对平时冲突、30 对另有潜在期末冲突，395 对缺信息，784 对未发现时间重叠。未假定学生有权改考。[Illinois](university/provenance/illinois_finals/) 9 门课的 19 行考试记录显示，CS 100 和 MATH 221 的两个讲座组合即使改考仍存在平时冲突。复核 `python -m university.policies.michigan_winter`、`python -m university.provenance.illinois_finals --out output/illinois-finals`。
- 冻结 `calendar_routing.py`、`calendar_routing_study.py`、`test_calendar_routing.py` 和后续诊断协议，未计入正式验收。
- 前一版 Ubuntu CI 的单个恢复回归记录 829.2 MiB，超过 768 MiB，Windows 通过。Linux 可保留启动时继承的地址空间峰值，改从小解释器启动测试，保留全部资源门槛和超限反例。相关 30 项本机通过，CI 另验。

## 2026-12-27 · 可交互登记研究、四年级换班和工时边界，未完成

远端已核 `104e36280e92c95f7f7506b4724e0772bf58a239`。新增 112 个合成权限条件和 1 行真实局部观察，统一表 85,233 行。历史登记交互图复用旧结果，不叠加新分母。41 校 902 项完整本科需求未取得。

- [Cornell 图文页](showcase/ithaca.md) 和单文件离线查看器覆盖两个群体、10 个时段预算、5 个登记负荷范围，以及后续 26 种时段限制。20 个宽度逐一核两个口径，100 个比较、52 份负荷图、1,486 根柱、键盘、触控及 JSON 下载均通过，无外部请求。复核 `python -m university.ithaca.gallery --check` 和 `node university/ithaca/gallery/browser.cjs output/ithaca-browser`。
- [Michigan Ross](university/catalogs/pathways/ross_bba/) 4 版公告和 4 个本科年级注册指南。ACC 300 与 BCOM 250 按 9 组、18 对校方关联核查，换班权限与实际空席分别表达。14 项测试通过。
- [四档授课上限](university/coordination/DUTY-ENVELOPE.md) 112 个反事实预算中，108 个被必要条件排除，4 个在额外 2 班、学期 360 分钟和每周 60 分钟的组合上有已校验的解。该变化未获批，原事件成绩不变。复核 `python -m university.coordination.duty_envelope_study verify`。[本地核验](university/coordination/LOCAL-REVIEW.md)及迁移限制已附。

## 2026-12-27 · 先调整开学安排能防住多少事故，未完成

已核对远端 `0c8da75a92e392afd89c00b4fdded9a15cc051bf`。统一表增加 224 行，合计 85,120 行。真实全校 41 校 902 项未获完整资料。

- [授权与时段对照](university/windows/RESULTS.md) 完成 112 个合成事故，每组含改动上限内和取消该上限的诊断版本。最慢 14.513 秒，峰值 120.21 MiB。196 份方案有效，28 份上限内无合法安排，极端事件可行的 0/100 单列。重求解全部一致。原表同资源对照达到服务条件 7/21，假设增加原有备用房时段许可且事前分日后 12/21。100 名学生和 10 名原教师的两周到校天数从 2 天增到 4 天，课堂强度峰值从 480 下降到 240。4 个中强度复合事故因 4 个必排实验仅有 3 个可达房间时段，被证明确需再改 1 班。
- 复核 `python -m university.windows.publication`。逐项审计 `python -m university.windows.publication --replay --out output/paired-next`。原始计时 SHA-256 `652aa7c5f80be39de6285bbd281ab733500fcb38145273cf922d97d0ac8a0d85`。20 项本模块测试通过。教师权限敏感性、无提示排课和 Illinois 另 10 项通过。后续 41 校历无提示迁移仅为合成回归，已单独预登记。

## 2026-12-27 · 五万人无提示联合排课与授课权限代价，未完成

前置远端 `5bd7b17e39d3defbc42712c2c4e61ec084f66a54`。进度表新增 32 行合成研究、1 行真实局部统计，累计 84,896 行。41 校 902 个真实全校单元仍缺完整原始申请和资源权限。

- [无提示排课](university/coordination/CONNECTED-OFFERINGS.md) 沿用旧四批合成输入。原五万人 UNKNOWN 保留。新方法对 4,000 个班先暂缓 250 个可替代位置，分成 125 个 32 班子问题，分班与最终核查回到完整全表。求解 34.288 秒，交付 65.198 秒，重查原输入另用 26.781 秒，385.004 MiB。50,000 人全部获配、150,000 项首选，硬违规 0。两次核对使用同一个独立于优化器的检查模块。复核 `python -m university.coordination.connected_offerings_study verify`。
- [权限敏感性](university/coordination/DUTY-SENSITIVITY.md) 800 人双故障固定受损 300 人。原批准额度仅恢复 150 人。28 个假设预算中有 1 个同时满足两组目标，需要额外 2 项授课班次许可、学期 360 分钟和每周 60 分钟。200 人时刻变化、100 人新增早课和 3 名教师峰值上升。假设额度不计入原成绩。复核 `python -m university.coordination.duty_expansion_study verify`。
- [Illinois](university/provenance/illinois_assessments/) 三份公开研究，54 个数值和文件摘要核对，7 项测试通过。预约取消率和从未改约的学生与考试组合比例分母不同。复核 `python -m university.provenance.illinois_assessments`。

## 2026-12-27 · 反向转场和师生个人保护，未完成

上次远端核对 `c5916ce0ece5e9f1944f35be4fa117973580bc3e`。统一表增加 1 行真实局部观察，累计 84,863 行。真实全校 902 项原始数据缺口未解除。

- [USC](university/catalogs/pathways/usc_arch_load/studio/) 两个本科培养示例 74 行，46 行有院系课程链接，秋季表精确匹配 12 行。ARCH 215 和 ARCH 313 的先后顺序在周二和周四相反，表上各留 10 分钟。175 个条件测试和 3,969 个小组合另列。14 项通过。复核 `python -m university.catalogs.pathways.usc_arch_load.studio`。
- 保护每名学生和教师的改时算法先用 15 个微例、32 个时间组合检查，20 个符合个人保护约束，5 项通过。实施大规模对照前固定程序。复核 `python -m pytest -q university/coordination/test_protected_clocks.py`。另有 112 组受限和无改动上限的授权重排计时已落盘，逐项冷验与上下界分析中，原始目录 `output/dec27/windows-1` 仅供本地恢复。

## 2026-12-27 · 授课量边界和期末考试日历，未完成

远端前置提交 `563427ab01aedee33b1a25e70e0d180227ddf704` 已核对。本轮 8 项合成上界、1 条真实局部日历，总表 84,862 行，正式 41 校 902 个单元没有新增实测通过。

- [授课边界](university/coordination/DUTIES.md) 逐一重建 8 张原表和事故后的解。双故障在允许未来课任意改时并去除教室竞争的宽松上界下，受损 300 人仍仅能恢复 150 人，距 285 差 135。至少另需 2 个授课班次许可，必要性不等于足够。5 万人两例的原始重放各逾 247 秒，上界求证各不足 0.25 秒，原时限成绩不变。复核 `python -m university.coordination.duty_study verify`。
- [Georgia Tech](university/provenance/atlanta_exams/) 两版矩阵与五份课纲核对。405 个数学 CRN 有 151 个能映射候选考试时窗，120 对不同课程首个上课时段错开但候选考试重叠。无实际报名或缓考许可。复核 `python -m university.provenance.atlanta_exams`。

## 2026-12-27 · 注册口径、在读与合聘，未完成

已核对远端 `7576711e42f91667f0889e4f21881a2ede88bb32` 和两平台测试。进度表新增 17 条真实局部观察，共 84,853 行。41 校 902 个正式单元仍欠完整原始需求与资源权限。

- [MIT](university/provenance/mit_calendar/) 核验 21 张历史注册处表、年度汇总、8 版 MIT Facts 和研究手稿。2019 年 4,530 名本科生与 290 条第二专业登记分列。ISO 经公开索引读取，直接重取 403，2019–20 年相差 11 名本科生和 6 名研究生，口径原因待查。2021 与 2022 各有一条专业编码差异，两表均保留。复核 `python -m university.provenance.mit_calendar`。
- [Georgia Tech](university/provenance/atlanta_oscar/) 两轮读取 82 页，41 门课程与 405 个班号。系表可解析联选中 106 个与 OSCAR 角色不同。复核 `python -m university.provenance.atlanta_oscar --out output/gt-class-review`。两地证据测试 18 项通过。
- 固定事前恢复上界程序。12 个微例的 496 张表中有 16 张满配，通过 688 个事件后组合核对，4 项测试通过。个人保护条件另行登记，完整实验待测。下一步 `python -m university.coordination.advance_study --help`。

## 2026-12-27 · 全口径离线核对与个人损失，未完成

上次核验远端 `c560e1c53c0bb405bc8a80ed8de7e80c8a19106a`。匿名访问 GitHub 首页、学校索引和 439,532 字节离线 HTML 均成功且下载与本地相同。微调后工作台 11 项通过。统一表 84,836 行，本轮 28 条历史登记时段仿真、1 条校方课时核对。正式 41 校 902 项均缺完整原始请求、可调资源和资格记录。

- [Cornell 第二轮](university/ithaca/BOUNDS.md) 28 次均限时交付，联合图上界 33 降至 31，该方案单时段峰值 3,817 等于算术下界。较小图仍 15 至 21。21 个时段时 53 对冲突降到 47，受影响的人从 78 增加到 294。保留上轮 21 个时段可完全分离的方案。相关 53 项测试通过。总表可用 `python -m university.ithaca.second` 离线核对。完整复核 `python -m university.ithaca.resolve replay`。下轮另登记分数着色下界、逐人优先和成组移动，不替换当前失败。
- [保护已分配学生的命令行](university/coordination/LOCAL-ROUTING.md)分开新学期联合排课和增补两种流程。原表锁定包含部分登记、已关班与空班。8 项策略测试和 5 项 Excel 导入保护测试通过。新增事前事故保护上界登记。
- [USC 教学时段](university/catalogs/pathways/usc_arch_load/)核实 21 条课程资料和 26 个学期，10 项测试通过。ARCH 521 的示例 3 学分与院系索引 4 学分仍有差异。课号含后缀时秋季匹配从 8 改为 7，两种对照并列，不推算个人作业。

## 2026-12-27 · 读者互动与工作台的第十五版培养目录，未完成

已核验远端专用分支 `c09d0bb4cfd6a944a85e57b78b2fb0c433e0cc0a`。本次把同一进度表和第 15 版目录投影到两套界面，不重复计入已有实验，仍为 84,807 行。真实全校验收未完成。

- [招生阅读入口](showcase/README.md)及[学校索引](showcase/schools.md)无需启动后端。下载 [HTML](showcase/index.html) 后离线打开，选择 USC 可调整步行时间，比较样例学期学分与秋季实际公开时段。英文展示 17 宽度，6,228 个案例、1,640 组校园比较、3 份学位表 26 个学期均已回放，零外网请求。中文工作台复核 4 种宽度，已单独标出示例第四年第一学期和同周一两场课的条件，避免混入第二学期示例。
- 目录、展示、师资证明、工作台及公开荣誉资料联合测试 62 项通过，布局微调后另重跑工作台浏览器。下一条生成验证命令 `python -m pytest -q university/test_directory.py university/showcase university/web`。按[离线说明](university/showcase/README.md)复核页面。未合并、未部署。

## 2026-12-27 · 预约可靠性与既有资源授权，未完成

最近核验远端 `720f4a705a4534adc294957205752bb696f61f77`，第 131 次远端 Ubuntu 与 Windows 通过。新增 2 条 Georgia Tech 的公开局部来源，累计 84,807 行。缺少真实全校需求与资源权限，41 校 902 项常态及应急验收均无法记分。

- [房间周表](university/provenance/atlanta_bookings/) 99 页摘要复核相同，8 项测试通过。9 月 334 间房间的 2,338 个房间日均显示全天空闲，但与数学系周课对照的 135 个可匹配房间日没有足够的 Class 分钟，另有 33 个无法匹配。不能直接据此开新班。[三版荣誉指南](university/provenance/atlanta_honors/)共 59 个班号，49 个三版共有。须联选的 10 组名额每版合计 244，不能按两个组件翻倍。后续保留不同版本、开课校区、课时冲突及未明权限。
- [假设授权比较](university/windows/)保留原 94 项参照和全部历史。先用单组 10 人课程逐项穷举，8 项测试通过。新命令 `python -m university.windows.experiment run --out output/dec27/windows-1`，启动后同路径续算。新增教师容量证明、实际排课变化的离线独立重建，不得把更换标识当作改变上课时间。

## 2026-12-27 · 逐人保护和 28 组负荷取舍，未完成

专用分支最近核验 `67a8b51516dc6238d5f967ba923af97a6d3525b5`。第 130 次交付 Linux 3.12 和 Windows 3.13 均已通过。本轮新增 28 条合成记录，统一进度表 84,805 行。真实全校 41 校 902 单元仍缺完整原始请求、授课权限、可用场地和时段，不能记分。

- [师生个人体验](university/coordination/WELFARE.md)四种规模同一批人、同等资源，逐人保护方案全数选齐，师生强度峰值未降。高负荷相邻次数的下降会以早课或长空档为代价。不能说双方都更舒服。`python -m university.coordination.welfare_study verify` 可从原始合成需求冷重建。保留共享电脑环境与运行记录。
- 无提示 50,000 人失败后新增资源连通分解、全局审计与完整回退，另有教师预算对照和下界。先跑 `python -m pytest -q university/coordination/test_connected_offerings.py university/coordination/test_duty_envelope.py university/coordination/test_welfare_release.py`。使用事先登记的方案和新目录，已启动的目录原位续算，不替换失败记录。

## 2026-12-27 · 无提示三档成功与 50,000 人 UNKNOWN，未完成

沿用独立分支。上次核实远端 `da0137909faa4b5727bc7437d8c98044eae68b98`，未登录打开两个研究页及 206,982 字节的登记模拟汇总报告，内容相符。上轮定向测试 28 项通过。进度表本轮增加 4 条合成记录，至 84,777 条。正式目标仍未知。

- [无提示首次排课](university/coordination/NEW-OFFERINGS.md)保留同一请求、强制锁定、资格、资源、日期和联选。800、4,000、10,000 人全部首选满足，两份输入审查一致。50,000 人首提案 23,250 个候选，20 秒内 UNKNOWN，原联合回退在总预算内仍为 UNKNOWN。保留此前以现有教学时间表为提示的成功记录与本轮失败。已另行登记资源连通分量和物理差异对照，不把班次选项 ID 变化当作个人实际周表变化。下一条核对命令 `python -m university.coordination.new_offerings_study verify`。
- [Cornell 第二轮](university/ithaca/RESOLUTION.md)已实现固定时段下的团证据、联动重排与峰值均衡。微例含 1 到 5 个点的全部 1,099 个标号无向图。按登记运行 `python -m university.ithaca.resolve run --out output/dec27/ithaca-2`，中断后必须使用相同目录。网络取数验证 SHA，完整登记簿及指派仅在内存使用。

## 2026-12-27 · Cornell 全量历史登记时间冲突与 USC 院系，未完成

上次已核专用分支 `0040953e7afdd46f6e5d0dbdb0da9b99ef3ec03b`。补入 72 条公开登记投影与 42 条目录观察，进度表 84,773 条。正式验收分母未核实，真实 K、硬违规和 pass_95 均为空。

- [Cornell 72 项](university/ithaca/RESULTS.md)采用 `c0fb70833d0ed6b0e44ae1848139b1dd056ee65f` 实现。第一次取数在 SSL 层中断，尚未开始试验，保留同一启动目录重连。公开原档指纹 e6de6ac8…42c6。第二次完整取数已核实所有收据。试验摘要 `6a3bf271a023920068d37a7658d89b9583e6a9a4b87b1835567a8d1356bd0ed5`，配对摘要 `d901750ac8eaf8780f855a1e488df86c93e9bdeb5e5b302c777fda24927720ff`。离线检查 `python -m university.ithaca.release`，联网独立复核 `python -m university.ithaca.study replay --paired university/ithaca/paired.json`。无个人课单、成员链接或课程分配落盘。全部登记联合时段数区间 24–33，本科标记组 15–21。已登记缩小界限的 [28 个处理](university/ithaca/resolution.json)。未评估校级总需求和资源。
- [USC 核对](university/catalogs/pathways/reach15/)保持目录初始 4,332 ID，有关联 4,323，具名 3,070，样表 1,416，年级 1,069，同表四年 611。已通过 `python -m university.catalogs.pathways.reach15.coverage --deep` 与 `python -m university.catalogs.pathways.reach15.ordinal --online`。三个学位共 26 期，23 相等、1 区间、2 相差一单位。手册对研究生课程 588 的本科许可尚未逐人核实。
- [师资容量检验](university/coordination/faculty-cut-protocol.json)另行登记。下一步检查原有教师方案如何限制双事件恢复，并另测未使用既有课表提示的新排。已有四项新排登记和诊断脚本，分开保留时间预算和执行记录。

## 2026-12-27 · 首次在 20 秒内返回 5 万人单事件模拟修复，未完成

专用分支上次已核 `c0fb70833d0ed6b0e44ae1848139b1dd056ee65f`。上次两个报告和原始合成压缩包通过未登录 HTTP 200 与内容检查。新增 8 条合成响应、41 条资料复核，共 84,659 条。三组共 13 项定向测试通过。所有正式验收均未知。

- [8 个模拟突发响应](university/coordination/READONLY.md)与未修改复核器逐字段一致。50,000 人单事件交付 16.846 秒、恢复 150/150，双事件 15.015 秒、仅 150/300。构造索引和事后复核另计。旧超时与缺口均保留。上一版本使用同一原始输入的两个 50,000 人交付均超时。见 READONLY-HOST.md 记录共享机限制。
- [档案筛查](university/provenance/archive_screen/)覆盖包含并列的目标名单。未找到第二套能公开重算的、校名可核的逐人登记关联表。登记记录本身不能确认所有原始意愿或资格。可用 `python -B -S -m university.provenance.archive_screen --out output/replication/archive_screen` 复核。
- [新排命令](university/coordination/PRIVATE-OFFERINGS.md)的输出含本机详细指派，须保存在非公开目录。本轮只提交已测试、未见学校实际数据的工具。下一条压力试验按已登记 new-offerings-protocol.json 执行。

## 2026-12-27 · 94 个应急前沿处理与匿名课表投影，未完成

专用分支上次已核 `f9d39ab85fa8f64e2030988545545de7949416fa`，第 127 次 GitHub 检查两平台通过。本轮进度表 84,610 条，合成应急 94 条、公开局部交易资料 2 条新增。三组定向测试合计 46 项通过。逐校 902 个正式单元仍无可用的真实学期分母。

- [合成重排](university/relief/FINDINGS.md)的独立代码版本 `232a184051b15d4aefc04302be8140bd2d7a8d9e`。一次执行 94 个处理，全部限时送达，原始档 `0187fd40aff3ef292be78094d487cd46fa5cd9eacea76db93afe0308ada8e603`。已完成 `python -m university.relief.experiment verify --recalculate` 与逐人、逐日重建，派生档 `e387765c5d77427052c4cfc1f6a51f069e7e92b88fc0052e4e80bd6f96fe7ad2`。重放可用 `python -m university.relief.ledger --details output/replication/paired`。21 必测中 7 个通过原合成服务标准，全组达标仅 5 个。新增 10 人时单独达标的最少联选对为每班 10 席。不可用过往教学补记学分，复合事件会挤出 20 名原本可恢复的学生。原全局人数和原变动数未被超越。已登记 [112 个授权时段试验](university/relief/windows.json) 和 [师资许可下界](university/coordination/duty-envelope-protocol.json)。
- [Berkeley 研究](university/provenance/berkeley_events/)复核旧表交集和差分，3,867,184 行差额不可直接解释为未成功需求。两篇论文结束时间口径不同。仅保留匿名表格汇总、网址和复现代码。复取为 `python -B -S -m university.provenance.berkeley_events --fetch`。
- [Cornell 实验](university/ithaca/)已完成代码与合成反例核对，下一条命令 `python -m university.ithaca.study run --out output/dec27/ithaca-1`，接续必须使用同一目录。按登记只在内存处理公开匿名关系，不落盘任何成员关系、课程指派或个人编号。不得把抽象单时段的无冲突率当作真实全校排课率。

## 2026-12-27 · 首次配班与 Cornell 两期时段，未完成

开发分支上次已核 `232a184051b15d4aefc04302be8140bd2d7a8d9e`。本轮加入 4 行合成首次配班、2 行局部课表观察，进度表增至 84,514 行。指定 3 个测试文件 14 项通过。真实逐校分母仍未知。

- [首次配班](university/coordination/FRESH.md)沿用原始资源和物理提示，800、4,000、10,000、50,000 人四档全员完整，零硬违规。50,000 人原两法均 UNKNOWN。构造与分配 33.758 秒，独立审查 40.382 秒，端到端 75.482 秒。共享机记录见 FRESH-HOST.md。已复核原始输入与人次。后续先按登记测试只读排课，再对去除建议方案的同一批输入另算。
- [Cornell 时段](university/provenance/cornell_clocks/)按 182 个 2019 秋学科分别查验，历史缓存与 2026 秋档案均已复放。2019 秋 4,878 条明确时间中 4,272 条与 2018 年参考表兼容。分阶段实施、短学期差异、受保护时间与例外许可仍须核实。匿名选课无连接键，严禁交叉还原。
- 已登记的 94 个开发试验完成一次计时，另行交付。重放命令为 `python -m university.coordination.fresh_study verify` 和 `python -B -S -m university.provenance.cornell_clocks`。全量重取历史课表见该目录 README。下次先运行 `python -m university.progress --check`，仅在指定机器空档执行新计时。

## 2026-12-27 · 项目证据界面与恢复算法登记，未完成

沿用开发分支 `codex/top40-undergrad-scheduling`。上次已核远端 `9bdd868fc4e06c4806fb8a22a0dc17d8d0768f19`。本机 `python -m university.progress --check` 复核 84,508 行，`output/dec27/progress-125.xlsx` 4 张筛选表分别有 902、2,395、74,408、6,803 条。此提交只展示既有记录与冻结下一次执行代码，无新增正式成绩。

- 英文离线页面和工作台均可追溯第十四版 115 个编号，并保留前版导出。工作台与目录测试 32 项、展示页 8 项通过，`python -m university.showcase --check` 已完成。工作台浏览器覆盖 41 校及 4 个断点。展示页复查 6,228 个干预情形、1,640 组有序学校组合、17 种宽度，未见自动外部请求。已目视检查 USC Dance 的中英文手机及桌面示例。离线主页 SHA-256 `68ed23ae87da9ae44099783253099dea5fa5d1cecbb26f1e5bea3ee475393722`。
- [中途恢复](university/relief/README.md)和[师资上界](university/coordination/duty-protocol.json)的实现独立于冻结旧版的求解代码。`python -m pytest -q university/relief/test_relief.py university/coordination/test_duty.py` 21 项通过。小例枚举退课、授课历史、转场、附加课程、受损身份与删除或篡改记录。94 个大样例处理尚未运行。扩展申请课程严格单列，所有既有原资源结果保持不变。
- 下一条 `python -m university.relief.experiment run --out output/dec27/relief-1`，中断时重新运行同一命令，仅继续未开始项。随后 `python -m university.relief.experiment archive --out output/dec27/relief-1` 及 `python -m university.relief.experiment verify --recalculate`。另需八组师资证明、分组负荷、全校申请缺口和独立重放。

## 2026-12-27 · Cornell 匿名登记、目录第十四版与合成应急交付，未完成

分支 `codex/top40-undergrad-scheduling`，上次公开提交 `5aafbe70d2c224c3ba83ae4e98fb82351d208ba2` 已核对远端。匿名访问分支的 README、[Illinois 案例](showcase/illinois.md)及 HTML 均为 200，下载的交互文件与本机字节一致。此次 `python -m university.progress --xlsx output/dec27/progress-125.xlsx` 的总账重建到 84,508 行，SHA-256 `52a699942365b2e294b06cc2fb5d3cbc1c241340430efcd8dfc1f113ea447a56`。其中 902 行真实全校状态的 N、K、硬违规和通过字段仍为空。

- [Cornell](university/provenance/cornell_enrollment/README.md)已用 `python -B -S -m university.provenance.cornell_enrollment --replay` 读取并核对校外公开匿名来源。两种算法复核全部 118,314 条登记，本科与学士前继续教育合计 14,811 人、83,024 条登记和 120,573 对共选课程。本组同学关系与期刊吻合。全层次 5,832,360 对与次年重报吻合，保留与原表差 2 对的问题。不存个人标识或边表。已登记[抽象时段检验](university/ithaca/protocol.json)，仅限方法开发。
- [14 校 115 条缺口](university/catalogs/pathways/reach14/README.md)复核新增 105 条资料关联，共 4,322/4,332，明确为 2026–27 或 2026 秋的新增为 20，仍缺 10 条。已跑 `python -m university.catalogs.pathways.reach14.coverage --deep` 及 `python -m university.catalogs.pathways.reach13.inventory`。41 校的固定分母和所有新证据三元组均重建。
- [16 次对照](university/coordination/ONLINE.md)每项计时后另行重建输入、受损学生和完整安排，5 次满足本地综合标准。5 万人单次事故原法 332.454 秒、预建索引 46.086 秒，均超 20 秒。两起同时受损时恢复上界为 150/300。[共享主机说明](university/coordination/REPLAY.md)保留原记录及可能的并发负担。已跑 `python -m university.coordination.online_report verify`，连同 Cornell 和第十四版目录合计 23 项针对性测试通过。
- 下一条 `python -m university.progress --check`。按 [REPLAY](university/coordination/REPLAY.md) 串行安排第二次完整冷重建。新增两份事前登记分别研究师资上界与假设超额授权。现有结果不变。随后推进原预算 22 个中途事件与 72 个新增教学方案，各自独立识别无解、超时与明示新增授权。

## 2026-12-27 · Illinois 房间重排的交互复核，未完成

沿用 `codex/top40-undergrad-scheduling`。上一远端 `f19070aae443f23d03a2e47fd3d7091b9bc661bc` 的 Windows 与 Linux 均通过，84,450 行总账在本机用 `python -m university.progress --check` 验证。展示层只重放先前已登记的 3 × 1,053 个结果，不重复计入总账。

- [图文案例](showcase/illinois.md)和[离线工具](showcase/illinois.html)由 `python -m university.champaign.gallery --check` 重新核对。对三个档案逐次核查实际占用和末版最优界，独立日历使用五分钟格重新计算全部可选房间、冲突与四级目标。嵌入数据 SHA-256 `24c1697bdba953b391e267bce084f8179dd2e56046d7ab069a9909dd386d457f`。离线 HTML 为 991,708 字节，SHA-256 `ad6977b788e65a224e26c48143d4426cf9ff201810f4dae742738ba54e7ce05d`。
- `python -m pytest -q university/champaign/gallery` 4 项及 `node --test university/champaign/gallery/model.test.cjs` 3 项通过。按[复现入口](university/champaign/gallery/README.md)执行 `node university/champaign/gallery/browser.cjs output/dec27/galui2`，17 种屏宽、1,053 个情景与策略的展示核对，触屏和桌面下载、反查、键盘切换均通过。未收到脚本错误或自动外部请求。已目视复核两张 SVG、桌面和窄屏截图。
- David Kinley Hall 假设停用时，350 组有日期的占用中 344 组能搬到 19 栋楼。6 组仍缺 12,300 分钟，每组的 11 间对照房间均能定位占用冲突。房间库存与校历只是公开匹配范围，不能据此判断学生完整获配或真实通行。
- 下一条 `python -m university.champaign.gallery --check`。继续合并 14 校目录复查、Cornell 匿名登记汇总和中途重排试验，所有学校的完整本科需求仍未核实。

## 2026-12-27 · 41 校课堂中断与教学连续性范围，未完成

沿用独立分支 `codex/top40-undergrad-scheduling`。上一远端 `bb0a54198e9466708f7eb8129df199e62977a306` 已核对一致。公开背景材料现覆盖 41 校，真实全校验收仍无法验证。

- [新增 25 校](university/provenance/continuity/README.md)共 34 个来源、28 条记录、90 项观测，含两条仅能说明统计范围。UVA 有 4,273 堂课转线上，JHU 是两个学院 1,428 门本科课的基数，不能互换统计口径或据此计算恢复比例。
- 已运行 `python -B -S -m unittest university.provenance.continuity.test_review`，6 项通过。`python -B -S -m university.provenance.continuity --out output/dec27/qa123/continuity` 逐字比对报告。总账通过模块增量核对至 84,450 行，SHA-256 `6733eeca977d39ba40177433aeac2a65bab724d627117f2ad9bdecd701e9964f`，本批新增均为 reference_only。
- 继续用 `python -m university.progress --check` 全量核对。待完成 41 校合表、Illinois 案例的离线审计、原预算恢复上界和新增课程对照。

## 2026-12-27 · 课堂中断证据与 Brown 时段复核，未完成

分支 `codex/top40-undergrad-scheduling`，上一已核远端 `c4d708f112e0e596278791efa6f278820ab8a434`，该提交 Windows 与 Linux 检查均通过。继续沿用 41 校 902 个正式单元的空值，未得到校方全校脱敏请求与可授课、可订房记录。

- [17 起事件](university/provenance/disruptions/README.md)来自 15 校 30 个原始链接，共 44 项，和前次逐间换房的学校去重后为 16 校。仅作校方事件背景。Duke 有 11/80 跨校区，Boston College 的补课也挤掉原日课程。这些数字的单位是课或日。
- [Brown](university/provenance/brown_blocks/README.md)保留 57 个 CS 班号，分析本科 11 与本研混合 31，另列纯研究生 15。原时段模板覆盖 31/42，扩展后 40/42。两节可核对房号的课均未落入拟关闭清单，另 40 个房号仍未知。课表时段吻合不能推出学校已批准。U 预计人数等于 40 单列待核。
- 已运行 `python -B -S -m university.provenance.disruptions --out output/dec27/qa122/disruptions` 和 `python -B -S -m university.provenance.brown_blocks --out output/dec27/qa122/brown`。两份 README 逐字复核，`python -B -S -m unittest university.provenance.disruptions.test_review university.provenance.brown_blocks.test_review` 共 14 项通过。总账按模块增量核对至 84,422 条，SHA-256 `fcc04e9774d22f3af16fd7d8f799accb4178884d2795ac1f0d09d2a0fa41d680`。
- 下一条全量复核命令 `python -m university.progress --check`。后续核查 Cornell 公开课程共选数据的口径与授权，继续受损人群恢复试验。未经授权不使用学校内部数据。

## 2026-12-27 · 71 个独立复核行动、名次和历史迁移，正式验收未完成

已核远端 2c5cc4ce780e463a1ab9c77eccc358f6c1f3d067，[119](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/actions/runs/52099435503) 与 [120](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/actions/runs/52100641249) 的 Windows 与 Linux 都通过。102 份联合分班记录的第二遍离线重放全部对上，有效方案 99，未解 3。

1. `python -m university.confirmation.publication --expand output/exercise-copy` 及 `python -m university.confirmation check-demo output/exercise-copy` 独立重放全部合成资料，原目录和解压目录均通过。档案内容摘要 87639e556fdcace11f7e829678f15df411f565422ca319445bfef5019a796ad8，结果摘要 685a862889f68b904728ea444ae5a0f9d9c4cbb5b4ce9c81ca58588470684c11。22 个预指定条件的 14 个低于人数线。中等新增 5 人均未获完整安排，全体仍 100/105。下一步按[原资源与新增授权开班的分项协议](university/confirmation/frontier.json)复算失败原因，原始成绩永久保留。
2. 重跑 `python -m university.provenance.rank_audit`、`python -m university.provenance.mit_pilot`、`python -m university.provenance.berkeley_linkage`、`python -m university.provenance.relocations`。第三方名单原页 SHA-256 18f12f9547c33418d468b56808cd3acd261a748b24f0dfb556aa974593929418，51 行中截至第 42 名按校名核实，两个边界校不纳入。未取得学生获配名册。原始页面和逐班数据留在本地。另有 25 项轻量核对通过。缺逐人请求、资源、资格与留出学期。未将历史公告推断成恢复结果。
3. 本次从已复核分块表接入 71 条合成、45 条公开事实，核对增量前后摘要，84,404 条。完整复建应运行 `python -m university.progress --check`，另运行 `python -m pytest -q university/confirmation/test_publication.py`。合成判定不会进入任一真实学校的 902 个正式单元。

## 2026-12-27 · 41 校选课证据、联合分班与教室代价证书，未完成

进度表已重建为 84,288 行。另用 `python -m pytest -q university/coordination/test_attribution.py` 检查 6 项[群体归因](university/coordination/ATTRIBUTION.md)，可导出分组 CSV 和 JSON。4,000 人合成实例的直接方案虽有 3,913 人完整获配，仍有 14 个专业和 42 个专业年级组低于 95%。

已核验代码 9fa6c1e13df89c5cb770dfcc0ae071bc97cf2f8e。从远端单独克隆 e94cddf 并新建虚拟环境，pip check 无异常，pytest 1,943 通过、28 跳过、3 条上游警告。GitHub 的 [117](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/actions/runs/52098455150) 和 [118](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/actions/runs/52098744641) 两个系统均成功，不撤回 116 的 Linux 失败。

- [41 校来源核对](university/provenance/registration_signals/README.md)在原资料之外查到 37 页、2 份 PDF 正文和 2 条索引摘录，其中 4 个网址与原清单重叠。在本组仅 MIT 和 Berkeley 两项有历史获配或拒绝数字。用 `python -m university.provenance.registration_signals` 重建统计，登记为 41 条口径资料。
- [102 组比较](university/coordination/PLACEMENTS.md)从 102 个检查点重放，24 组合成和 78 组公开资料仿真，压缩还原核对每个原档指纹。5 万人初排两种方法都未得有效解，双重撤离离线只能恢复 150/300，两种方法均错过 20 秒。用 `python -m university.coordination.placement_hosts verify` 和 `python -m university.coordination.placement_ledger verify` 重查，远端不要求复现相同计时。
- [Illinois 第三轮](university/champaign/CERTIFIED.md)的记录摘要 9241905cfed1abe6f1608c0d05a351b8295c42c489cfbef32b6345297f550c81。用 `python -m university.champaign.priced_ledger --full` 复核全部 1,053 份结果。另跑本轮 16 个定向测试。全四层的可行解和下界重合，整楼测试下仍损失 1,114,505 分钟。合并这些进度用 `python -m university.progress --check`，实际验收单元仍缺完整名册、资格、资源与未使用学期。
- 另已在相同提交执行 `python -m university.confirmation demo --full --out output/confirmation/exercise-100-v1`，不同哈希种子单独重读 71 个行动成功。下一步重算合成受损组、失配原因和资源上界。原试验目录不可重复作为新输出。

## 2026-12-27 · 登记试验代码与原始缺口，正式验收未完成

远端已核对 0797ae05b5876d1c9d5d5f1c4e4a953b66185d53。匿名获取 GitHub 两个展示页和交互文件均成功，下载字节与本机相符。运行 `python -m university.catalogs.pathways.reach14.cohort` 逐项重算 4,332 个登记标识中仍待查的 115 项，清单同时保留目录版本。运行 `python -m pytest -q university/champaign/test_price.py university/coordination/test_welfare.py`，11 项通过。包含 512 个小匹配图、96 组穷举、按日复核和证书篡改测试。未增加正式或实验行，进度仍为 83,092 行。

下一步运行 `python -m university.champaign.priced run --folder output/illinois-remap/v3 --archive output/illinois-remap/v3-trials.json`，对所有事件独立检查，保留原两轮。固定选课的师生研究依赖 fresh_study 同一输入的对照归档，待对照完成后才运行 `python -m university.coordination.welfare_study run --out output/welfare-v1`。现无真实全校授权数据，正式项不填成功率。

## 2026-12-27 · 英语双校对照与来源导出，全校验收仍未完成

已核对 aa3b4e47540a394d1113776d5c7b07b7052cef1a。入口 [showcase/README](showcase/README.md) 和 [schools.md](showcase/schools.md) 可直接在 GitHub 阅读。交互文件 352,229 字节，SHA-256 0a5423fb3bec32d0fe390680e6c3df69eea4d5e78acbfcdc39d1f7e747de84c2。运行 `python -m university.showcase --check` 和 `node university/showcase/browser.cjs output/showcase-browser`。自动化在 17 个宽度、1,640 个有序院校组合、6,228 个事件目标及两类导出中未观察到自动外连或页面错误。15 项相关测试通过。203 条观察只作说明，保持同一 83,092 行进度表。真实全校常态和突发项仍待核验。

## 2026-12-27 · 保留 Linux 失败并隔离有内存指标的测试

远端 [第 116 次检查](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/actions/runs/52097359255) 的 Linux 任务中，一例得到 K=95、改 1 个班但综合条件为假。日志没有资源明细，未证实唯一原因。独立进程重做原例峰值约 101.6 MiB，95 人恢复且守时。相同方案的受控元数据试验显示 768 MiB 可过本地线，768.0001 MiB 不可过。峰值包含进程内前序作业。现以全新进程执行同一组断言并补超限负例、资源日志。运行 `python -m pytest -q university/trials/test_cuts.py` 本地 3 项通过。原判定函数、时间和内存限制不变。待检查修复后两个远端任务的完整结果。

## 2026-12-27 · 历史拒绝、只读校验与体验登记，未完成

已核验 e94cddfe44f481495d40102771cf89cfbd383171。运行 `python -m university.provenance.berkeley_demand` 可复核两学期派生量。原 PDF 的两种解析逐项一致，独立重跑 PyMuPDF 也与归档一致。执行 `python -m pytest -q university/provenance/berkeley_demand university/coordination/test_readonly.py`，两组件合计 11 项通过。未重新发布原表。2024 秋 172 行、2025 春 104 行仅反映被选择课程，拒绝计数不能直接相加作为独立学生。进度表增加 2 条局部核查。只读索引已对 408 个小例和 22 项有效或损坏案例比对，观察者仍须对每个计时结果独立冷回放。读取 `python -m university.coordination.readonly_study --help`，等先前 16 项在线对照全部完成再实测。体验权重方案单独登记在 `university/coordination/welfare-protocol.json`。

## 2026-12-27 · 独立封存与再校验，尚未取得正式输入

前一提交 5ef4ee9be5f2ece8d2bd81ddc68e53b135e45fee 已核对。安装 `python -m pip install -r requirements-dev.txt`，运行 `python -m pytest -q university/confirmation`，23 项通过。小型集成例完成 71 个动作并跨进程复核。预选的 22 个必测项中 7 个达到演练条件、6 个未满足恢复要求、9 个低于全体阈值。极端恢复另列，演练正式值全为空。运行 `python -m university.confirmation matrix` 与进度表 41 校共 902 个未验证单元一致。没有受信的实际输入、授权台账、审批和全量留出集，不能据此验收。下一条命令为 `python -m university.confirmation demo --full --out output/confirmation/exercise-100-v1`，随后在不同进程运行 `python -m university.confirmation check-demo output/confirmation/exercise-100-v1`。保留全部成败记录与初始教学安排，不重跑挑选。

## 2026-12-27 · 目录筛选和开班证书，真实全校仍未验证

已核对上一提交 882eb08b98cbed22f14d02506bc02cb1b1297b28。当前目录支持 4,332 项和版本过滤，第 13 版依据对应进度表既有 41 条。目录、工作台、展示页与对应培养资料合计 59 项测试通过，四个宽度试过 41 校的展开列表。用 `python -m pytest -q university/coordination/test_fresh.py` 复查 6 项测试。固定课表因教室、教师或二者冲突而失败的小例，在释放暂定位置后都可达 3/3，真短缺仍为 2/3。临时位置无解不能推出整体无解。保留原始大规模算例，完成原两种方法的 102 个归档后，方可在相同输入上执行 `python -m university.coordination.fresh_study run --out output/coordination/fresh-v1`。另登记 `university/coordination/single-pass-protocol.json`，审查提速必须与原始冷回放逐字段一致，不替换旧计时。

## 2026-12-27 · 202 个校方地址的核对与下载，正式验收未完成

已核实专用分支 319d05a873daddd485d8f2f03481b174b83e0f4d。进度表 83,090 行，来源索引合并已登记资料不重复计数。运行 `python -m university.provenance.atlas --check` 及 `python -m university.provenance.atlas_book --output output/atlas-rebuild.xlsx`，再执行 `python -m pytest -q university/provenance/test_atlas.py university/provenance/test_release.py`。新旧两份工作簿合计 7 项测试通过。新表的 3,847 个非空单元格、497 个公式及缓存、405 处网址关联已核，离线重写与发布文件一致。Michigan LARC 的两条观察共用同一地址。公开页面的权限说明不等同于获准使用真实资料。下一项 `university/coordination/fresh-protocol.json` 预登记 4 个合成规模及 6 个小例，先试已公布时空与教师方案，未达独立界时释放暂定位置。未经认证的输入不得转为正式结果。

## 2026-12-27 · 冻结两种联合建模与在线重排代码

实施前已发布两份协议。微例运行 `python -m pytest -q university/coordination/test_placements.py university/coordination/test_placement_ledger.py university/coordination/test_online.py`。先保留原 102 项对照结果。随后按 `python -m university.coordination.online_study run --out output/coordination/online-v1` 对 8 个合成事故使用两种方法各一次，计入交付环节，任何逾时不算按时恢复，另需从原始资料复查。尚无真实全校输入。

## 2026-12-27 · 核对第 13 版培养依据，真实全校仍未验证

前一提交 b4803ced37d1586d043e6f21a6fa89394f150d2e 已在专用分支远端验明。运行 `python -m university.catalogs.pathways.reach13.coverage --deep` 和 `python -m university.catalogs.pathways.reach13.inventory --deep`。CMU 与 Vanderbilt 共 27 项新关联，分别核对学年。52 个培养路径模块均已分类。第十二、十三版及两校测试合计 23 项通过。保留 115 个未链接 ID 和 2,808 个已链接但未获样表的 ID。已接入同一进度表，未把专业数或样表数用于学生 K/N。继续分学年查询和来源复核。

## 2026-12-27 · Illinois 同预算重排与教学依据，尚未完成

已核实前一提交 8575e95a1b87c0993b26d366c19c4667ec6feace。原登记、第一轮迟到方案及 41 校未验证状态保留。第二轮代码在该提交上仅运行一次。执行 `python -m university.champaign.paired verify`，并用 `python -m university.champaign.paired_ledger` 对账。日历交换保留同样时长，整楼 3 次迟到降为 0 次，四层目标仍有 3 个未证最优。受损时段只覆盖已知教室，不能计为学生。下一轮按 `university/champaign/cliques.json` 从零试验。此前并行的同机研究会影响墙钟时间。

`python -m university.provenance.teaching --out output/research/teaching` 生成逐校教师头数、全职当量、教学助理和规则复核表，3 校助理统计留缺。两个模块 15 项测试通过。新计时对照先核 `university/coordination/online-protocol.json`，执行前冻结代码，不加入同时段重型基准。没有校方授权的全校请求与资源台账。41 校常态、突发的 902 个正式单元继续留空，公开证据核查与实现继续。

## 2026-12-27 · 课室重叠与 351 起停用重排

上次远端提交 [789d6d7](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/789d6d7221ee4ddbc799cbb087bebe30490e5bf7)。总台账 81,954 条，包括 Illinois 1 份公开观察、1,053 份重排，41 校教室使用规则、12 个容量对照和 22 项离线应急界。可用 `python -m university.champaign.run verify`、`python -m university.champaign.publish` 与 `python -m pytest -q university/champaign` 从仓库复核第一轮。归档校验摘要为 `a1269d92cdd636e48af0585e044bf59dc354df92fd5ca45fbbb699cccc7f5845`。3 次楼栋搜索超时和 7 次未完成全层最优证明均保留在[图表](university/champaign/BUILDINGS.md)及原始数据。

下一步运行 `python -m university.champaign.paired run --folder output/illinois-remap/v2 --archive output/illinois-remap/v2-trials.json`，复核 `python -m university.champaign.paired verify --archive output/illinois-remap/v2-trials.json`。时间、容量和场地均不放松。对 512 种阻挡关系与 48 个小型重排问题的独立枚举已通过。教学分钟不能替代实际学生完整获配率。

## 2026-12-27 · 名额临界值、登记口径与本地界面

[e02f853](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/e02f8535ce510e1ea7a039f2d15853fea9f6ddc3) 已在远端核对，两平台自动检查成功。工作台呈现当前样本与真实验收的区别，支持师生峰值周定位、独立复核和只读展示页。运行 `python -m university.web.smoke --all`，16 个公开课表模拟、41 个合成面板和 6 个小案例通过。用正式 Waitress 启动方式在 Chrome 实测 41 校、4 种宽度。较早的开发服务器测试在首次切换时未完成，保留本地记录。

本轮台账 80,825 行，含 11 组聚合改进与 16 条登记定义或历史观察。另有 12 个许可和容量分离的合成反事实、22 个应急资源计算，独立复算分别运行 `python -m university.coordination.capacity verify` 和 `python -m university.coordination.recovery_bounds verify`。仅 5 个标准模拟事件能在限定资源及改动上限内实现全部服务目标。详见[比较与重建命令](university/coordination/README.md)。

下一步核对本地 Illinois 351 事件及[等预算后续实验](university/champaign/followup.json)。此前在三次整楼搜索中发现超时。另有[多资源等价性方案](university/coordination/placements-protocol.json)。真实全校仍需经查证的同一学期全体需求与教学资源，尚无法验收。

## 2026-12-27 · 联合分配和 Illinois 排课占用

[上一已核验提交 fa48ddc](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/fa48ddc495f9bfac3e87f4a20b2f62cf409a05a8)。以未登录的公开访问核对分支主页、[图文案例](showcase/README.md)、两张 SVG、交互 HTML 和公开来源 Excel。此次台账 80,798 行，含新增 88 条合成分配与 246 条分校分配。原 902 条真实全校记录保持未验证。

从归档复核 `python -m university.coordination.ledger verify` 及 `python -m university.coordination.scale_ledger verify`，分别覆盖合成 44 例和 82 个分校基准及 164 个反事实对照。后者的转配可使原先部分 v3 获配者失去名额。查看[各校独立记录](university/coordination/SCHOOLS.md)，按默认名单和其他预算分开理解。新登记的[应急上界](university/coordination/recovery-bounds.json)另查失败原因。

[Illinois](university/champaign/README.md)从公开课表逐日复核 3,319 个占用单元与 1,165 对相交记录。预检与小例穷举四项通过。下一条命令 `python -m university.champaign.run run --folder output/illinois-remap/proof --archive output/illinois-remap/trials.json`。时间和资源数据仅适用于本地试验，尚未获得学校分配授权。

## 2026-12-27 · 展示、公开来源与联合分配

上一已核验提交为 [18a9d99](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/18a9d990457fc46042b9d510bbd88be31c429729)。[图文版](showcase/README.md)可以直接由 GitHub 阅读。离线交互版为 `showcase/index.html`，已在 Chromium 验证 17 种宽度、41 校、6,228 次情景与目标切换，无外部请求。命令为 `python -m university.showcase --check`、`python -m pytest -q university/showcase`。

本轮台账加入 41 条公开来源核对记录，共 80,464 条。93 条校方资料和 2,169 条房间记录的统计及证据边界见[七表成品](university/provenance/README.md)。`python -m university.provenance --check` 可核实来源。Michigan 的 CSV 等目录入口实际转登录，未读取校内资料。全程没有向院校提出数据申请。真实 41 校的 902 单元仍未验证。

`python -m university.coordination.study verify --out output/dec27/coordination/campus` 已从本地冻结见证重放 44 例共 88 条合成结果，另有无修复基线。新机器先按[运行命令](university/README.md)重建到新目录。原最差组为零的问题保留，[聚合实验](university/coordination/aggregation-protocol.json)另起版本。下一步核验压缩见证，继续检验公开占用、UT 个人空档和独立封存接口。

## 2026-12-27 · UT Austin 路线和统一席位上界

上次已核实的远端提交为 [2286a49](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/2286a49a16df62390f24256b6f2e3e99f24272c3)。本轮从本地原始投影重验 432 份方案，24 组时刻条件、216 对对照，逐号复核 25,920 条模拟分配记录。归档摘要、[失败对照及复跑命令](university/longhorn/README.md)已存。更新的四张进度表共 80,423 条，其中 902 条为真实全校未核验单元，K、N 和 pass_95 均无实测。进度表命令为 `python -m university.progress --xlsx output/research/progress.xlsx` 和 `python -m university.progress --check`。

没有可用的受限校务数据，继续通过公开原始来源检查，缺失的全校需求或资源条件不能取推算值。已提前登记[封存复核流程](university/confirmation/protocol.json)与[分组转配实验](university/coordination/scale-protocol.json)。下一条可直接执行的命令为 `python -m university.longhorn.neuro_run check`。v1b 仍需保留原获配人，检验长空档和最小统一净余量。

## 2026-12-27 · 恢复第十七批本地结果

正式验收仍无已封存全校学期。已重跑 `python -m university.progress --check` 验证 79,983 行。第十七个恢复点的九组资料及 Berkeley 十二方案按白名单纳入。上次暂停前的网页复核保留，开发分支不改主分支。

UT Austin 另批，已从三份本地投影跑完 `python -m university.longhorn.neuro_run verify`，24 组设置、216 次对照和 432 份计划。已修正新测试的槽序及 Excel 导出顺序，合并其他目录、网页和 UT 测试 46 项通过。校方授权、全量请求、教师可用性及共享场地等证据仍缺，局部模拟不得折算。

## 2026-12-26 09:28 UTC · 按用户要求暂停，未完成

暂停前已核对远端 codex/top40-undergrad-scheduling 的 2265ac7db51a280cb2002d5fe913f5b5accb8374，CI 105 通过。下方第十七个恢复点是尚未提交的本地批次，未推送。主分支保持原状。本轮未改变真实验收，902 项尚无法验证。未上传任何受限投影。

1. 先查 `git status -sb -uall`，保留本地未跟踪文件。第十七个恢复点的总表已生成 79,983 行，另一次 `python -m university.progress --check` 因暂停主动中止，恢复时需重跑。已有 79,971 行 Excel 对应上次远端版本。新网页和案例两轮 Chrome 测试通过。仅选择已验收模块提交，勿把研究中的其他模块一起加入。
2. 本机 output/dec26/neuro-01 共 24 个检查点，university/longhorn/neuro_results.json 收录 216 组 432 份模拟分配，72 组达到样本线。生成时逐组独立审计。另开的完整独立回放在 index / meeting_index / 15 后暂停，须重新运行。设置 WFLA_AUSTIN_PRINT、WFLA_AUSTIN_NOTES、WFLA_AUSTIN_HB 分别为 tmp/policies/ut82-fall.jsonl、ut83-notes.jsonl、ut87-hb.jsonl。执行 `python -m university.longhorn.neuro_run verify`。不要覆盖既有检查点。
3. 发现一个测试失败，六测通过。test_neuro.py 第 65 行用申请顺序比较了内部搜索顺序。neuro_pack.Paths 输出 CS、CH 301、Math、BIO、CH 104M、UGS，检查器按班号识别项目。先修正测试，检查 neuro_ledger.py 展示顺序与申请顺序，重新生成 output/research/austin-neuro-v1.xlsx 并核对，当前 Excel 中的槽位说明不准确。执行 `python -m pytest -q university/longhorn`。UT 仿真暂未并入总表。neuro_followup.json 后续搜索仅登记，耗时分析在暂停时停止。
4. 其他未提交工作含 UT P98/P99、ta_guides、Vanderbilt 等，须逐项核对冻结状态。恢复需用户明确指示。没有后台续跑计划。

## 12 月 26 日第十七个恢复点

开发分支 codex/top40-undergrad-scheduling。上一点远端 2265ac7db51a280cb2002d5fe913f5b5accb8374，Actions 105 Windows 和 Linux 通过。本点扩展[复盘界面](university/web/README.md)，并入十二条来源记录。目录主表仍为第十二版。41 校 × 22 个全校情景未验证，禁止沿用仿真替代实际人数与场地许可。

- 本地 `python -m university.web --port 5058`，打开撤班复盘的个人保护，查看 26166 实例。逐项重建原表、批准方案和个人保护方案。23 / 24 是模拟受损恢复，4,684 / 5,128 是同一张局部仿真总表。不同策略的恢复人次不可相加。院校证据页可筛选已证无法保全的 M1500 情形。Chrome 本地断网外链回归两轮，覆盖 41 校、四种屏宽、匿名个人变化、复盘导出和本机工作区隔离。
- 重跑 `python -m pytest -q university/web/test_economics.py university/web/test_run_browser.py university/catalogs/pathways/pittsburgh`。Duke、Georgetown 与 Notre Dame 新材料在 university/census/faculty_detail/extension。UT 第 94 至 97 组核对时在本机另传 WFLA_AUSTIN_HB、WFLA_AUSTIN_PRINT 和 WFLA_AUSTIN_DIGESTS。只读大纲索引与回执不产生限额。
- 另保存在本机的 UT 分配求解代码和输出保留。24 个设置的计算检查点在 output/dec26/neuro-01。已设置三个来源变量时可执行 `python -m university.longhorn.neuro_run verify`，再核对 216 组和[后续登记](university/longhorn/neuro_followup.json)。Berkeley 联动讲课讨论时间、UT 传播学院停用及 41 校材料核验继续。所有原始资料、输出和个人数据留本机。

## 12 月 26 日第十六个恢复点

未完成。前次推送 `cc5d564630852c7cc7c942415f2c8e9d7e5f7905` 已核实远端，工作流 104 两个平台均成功。79,971 行中真实全校 902 项仍无法确认。

- `python -m university.berkeley.days_run verify` 独立核对 24,912 个方案。冻结名单、最低增额与八项个人限制均复核，差异见[方案表](university/berkeley/README.md)。`python -m university.directory --out output/research/directory-v12` 已重建 41 校及 4,332 个目录条目。尚缺 142 条关联材料，真实师资承诺和完整需求也未取得。
- `python -m pytest -q university/web/test_run_browser.py university/policies/test_austin_updates.py` 通过。本机 Chrome 逐校回归与四种宽度通过，含翻页、班号检索、过滤与受限访问。接口仍为本机只读研究视图。
- `python -m pytest -q university/policies/test_austin_tip.py university/policies/test_austin_finals.py`。先期打印版不加跨楼时间时，两种计数方法均得到 369,318,320 个单人六课组合。P91、P92 等强制同修和考试均需核对。按[补充登记](university/longhorn/neuro_evidence.json)下一步处理 C S 312 三个共享时段和其他实体教室的联合分配。单人组合与学生获配人数分开。

## 12 月 26 日第十五个恢复点

未完成。开发分支 `18aca297050d20fedda34dfff08458f8a1fc6949` 已核对，工作流 103 通过。真实全校 902 个单元仍尚无法验证。

- `python -m university.berkeley.retime_run verify` 从 v1 对照复核全部 108 项，104 个有解且人数与负荷的整数界均闭合，4 个留人上界不足。归档 `8b97a8575ddfc6a9ae859b28c6aa0605a88b2c57110b0dc3fb31bf872cd3e755`。按[说明](university/berkeley/README.md)重建工作簿，六张表，测试含独立小例穷举。公开课表与仿真联选的结果不能作为真实验收。
- `python -m university.progress --check` 核对 55,007 行。新增 USC 两批专业、Columbia 年级统计、Penn 辅导规则以及 UT Austin 的晚考和化学实验日期。30 项本地测试已通过。WFLA_AUSTIN_PRINT、WFLA_AUSTIN_NOTES、WFLA_AUSTIN_HB 用本地合规投影。
- v3b 冻结[两门讲课与六个讨论班](university/berkeley/linked.json)。须保留 21874 与 140 的 4 个异楼时段瓶颈、15 分钟转场和原有学生；授课连续性与早晚时段逐人再核。到校日 v2d 四组实验已算首遍，需重新验证。

## 12 月 26 日第十四个恢复点

未完成。开发分支 `a57fb8b21cf6eb6fb337c63c42bb52afdf808f64` 已核对，工作流 102 的 Windows 和 Linux 均通过。真实全校 902 个评测单元的分母和资源仍未确认。

- [UT Austin 逐日场地证据](university/longhorn/README.md)另有独立的分钟复核。当前覆盖 7,806 个本科打印号、38 间传播学院教室。第一遍用静态教室估得 615 个号与其他层级同室相交，加入轮换后两种日历均为 620 个。重复登记和合班不能仅靠时刻区分。P85 的 14 周候选日期仍须用当季课程大纲逐组校对，无法据此断言实际开课。
- `python -m pytest -q university/longhorn university/catalogs/pathways/uva_pairs`。新增登记见 [17 学分路径](university/longhorn/neuro.json)、[场地关闭](university/longhorn/interruption.json)。两者只涉及有条件的公开课表仿真。大纲索引缺项保留，不能当作退班。
- `python -m university.progress --check` 对照 54,834 行。Berkeley 仍待重排两个冲突的讲课时段及核对个人上课日限制。教材、学生资格和实际教学授权的空值仍须独立补证。

## 12 月 26 日第十三个恢复点

未完成。第十一版目录所在开发分支提交 `28a52ac035878be77e6aa995465cd0cf0182ac11` 已核对远端文件树。第 99、100 次工作流均通过。真实全校的 902 项仍无可核验的完整留出数据。

- `python -m university.berkeley.guard_run verify` 复算 12,456 项个人保护结果，另有 37 项本地回归。按 [Berkeley 说明](university/berkeley/README.md) 核对受损口径。95% 目标下的两项保护允许 5,588 人次多上课若干天。已冻结[后续四个试验](university/berkeley/days.json)。
- 进度表为 54,800 行。单个大文件提交曾中断，采用[按固定行数分段存放同一份表](university/ledger_data/README.md)。`python -m university.ledger` 还原本地 `university/progress.jsonl`，SHA-256 为 `ae18563723cda63ca320ea82949138ff0bb299f93449ace3dae12eeba96261ce`。用 `python -m university.progress --check` 从运行源文件独立重建。界面直接核对分段及全表校验值。
- `python -m pytest -q university/policies/test_austin_rotation.py university/policies/test_austin_cns.py` 核对课表与培养路径。当前 180 个化学实验编号的教室轮换在假期后有两种解释。后续单列当季大纲、印刷文本和有日期的占用，未核对的空档不能直接用来换房。

## 12 月 26 日第十二个恢复点

未完成。工作台 `abddf4a3ae94f1ee5831f45d8b35507ef5cbbc6e` 已核对远端。真实需求、席位与资格尚未齐备。

- `python -m university.directory --out output/research/directory-v11` 重建 4,332 行目录和 12,310 行培养依据。Virginia 此次新增 23 个关联、13 个样表、3 个同表四年 ID。目录 ID 与去重学生不能混用。UT Austin、Virginia 及 Chicago 这批 31 项测试通过。
- `python -m pytest -q university/policies/test_austin.py university/policies/test_austin_notes.py` 检查[打印版](university/policies/AUSTIN_PRINT.md)和[学段与合班候选](university/policies/AUSTIN_NOTES.md)。有合法版本时同时设置两个环境变量即可逐班核对。下一步对已知房间和教学标签作有日期的重叠检查。当前不提供实时教学供给承诺。
- [逐人不退化试验](university/berkeley/no_regress.json) 使用本机 `output/dec26/guard-01` 断点，先检查代码和输入哈希。后续发布独立验证入口。

## 12 月 26 日第十一个恢复点

未完成。上一批研究证据与个人保护协议写入 `0a41e36470b8acca79b1e30ea077bfff6d8d5343`。统一台账重建与核对均为 42,262 行，其中正式留出未核验仍有 902 项。

- `python -m university.web --port 5058` 进入[撤班复盘](http://127.0.0.1:5058/#economics)。本地浏览器检查 4 种宽度并逐校检查证据。17 项工作台测试通过。保留原输入并独立重验每个选中的事件，数据均为公开课表仿真。界面不重复添加运行记录。
- `python -m pytest -q university/web` 核对六种方式、目标切换、零受损、错误参数与会话隔离。下一步将个人不退化复核纳入同样的逐人比较。

## 12 月 26 日第十个恢复点

未完成。开发分支 `a21b8b2032ef6e47ddb6aaeb05a6b89d070e005a` 的 Linux 和 Windows 测试通过。41 校的 902 项正式验证仍缺完整需求、权限及可核验教学资源。两项条件实验均不得计为全校成绩。

- `python -m university.berkeley.burden_run verify` 从公开输入逐人复算 12,456 次分配。95% 目标下调剂 762 场降低受损计数，另有 2,409 人次的日峰值高于原最低增额方案。下一步沿用 [两项与九项个人保护](university/berkeley/no_regress.json) 对全部情景作配对复测。
- `python -m university.homewood.portfolio_ledger --xlsx output/research/homewood-portfolio-v8a.xlsx` 重建 17 间的条件下界与见证。七轮联合切割将 637 提高到 647，180 个受损时段恢复目标全部重验。详见[复现步骤及原始资料要求](university/homewood/README.md)。
- `python -m pytest -q university/catalogs/pathways/uva_engineering university/catalogs/pathways/uva_chemical university/census/faculty_detail/extension/test_virginia_link.py` 核对新模板与年级统计。没有用年级人数生成个人真实意愿。

## 12 月 26 日第九个恢复点

未完成。上次已核对的版本为 `e89f85e`。41 校真实分母和 902 项正式验收均未取得授权数据。新增的 ABET 本科年级、Virginia 教育专业、Berkeley 教室占用和机考窗口均是局部证据，GSS 助教资助没有给本科系统增加教师。

- `python -m university.berkeley.headroom_run verify` 复核 [Berkeley 讨论撤销的名额条件](university/berkeley/README.md)。归档 `eb06faeddd422a2be1ca0d86edfde2ef5a77e2917dad9e5e936eac8ca3b9583a` 共有 3,114 个事件和 6,228 个目标。额外申请仍使 552 个 95% 目标无法达到。固定名额成本和名单后，后续同时查验[负荷和改班](university/berkeley/burden.json)与[调时对照](university/berkeley/retime.json)。
- `python -m university.homewood.fleet_ledger --xlsx output/research/homewood-fleet-v8.xlsx` 重建第八轮。当地完整验证依次调用 `fleet_bounds verify` 与 `fleet_trial verify`，按[说明](university/homewood/README.md)使用 `output/dec26/fleet-01` 和 `output/dec26/fleet-trial-01`。归档 `10ecc478ad27197ce2ece6e26394a323ea5c14b383e8876eb189af63ea7c646b`。18 间的完全恢复最低 1,047 座。17 间的 95% 至少 637 座，13 项仍需联合界限，已登记[后续实验](university/homewood/portfolio.json)。只发布汇总。

## 12 月 26 日第八个恢复点

未完成。开发分支 `d1dcf0b` 已核对远端，工作流 96 通过。前述 902 个真实全校单元依然缺少可核验的需求与资源。供给条件在下列两个新实验中独立记录。不得以其结果更改之前的任何失败。

- `python -m university.catalogs.pathways.reach10.coverage --deep` 重建前版与 USC 三学院新增项。累计 4,142 个可关联 ID 及 583 个同表四年 ID。还有 190 个目录 ID 缺本层资料。用 `python -m university.directory --out output/research/directory-v10` 生成工作簿和逐项 JSONL。CMU 两期与 Emory 明细独立保留在 `university/census/faculty_detail/extension/`，禁止跨年相加。
- 已登记的讨论课名额分析和整学期备用室组合分别用 `output/dec26/head-01` 和 `output/dec26/fleet-01` 暂存。不得上传受限排房明细。公开代码、摘要和复核命令随下一批证书更新。

## 12 月 26 日第七个恢复点

仍未完成。41 校 × 22 个真实全校单元缺少完整、核准且对应封存学期的输入，学生分母与通过状态均未验证。沿用开发分支，勿改 main。先用 `git status -sb` 和 `git ls-remote origin refs/heads/codex/top40-undergrad-scheduling` 比较，工作树可能有后续冻结的独立研究文件，勿重置。

- `b805d55` 登记 Berkeley 200 个 ECON 班次的 18 种公开数据仿真假设，`670b5de` 存 54 个完整模拟方案和 18 个等值上界。5 个情景在固定条件下无法达到 95%。`75f1156` 追加 170 班独立日期核对、90 组个人保护与 3,114 组单讨论撤销登记。原课表 3,013 条假设事件逐项对平。`8367a6a` 存个人保护重放和 Homewood 追加量界限。
- [课表和取消试验](university/berkeley/README.md)保留 9,342 个策略结果。取消前人选取每个情景对应的 protected 方案。2,872 次有受损，644 次全局重排达到受损恢复目标，2,228 次原条件下由独立上界判定低于目标。课程资格、全校并行教学和师资权利仍缺。脱敏模拟证书为 `8ea17b7c446527de279efb536d8b1bf5336cc40935b8f5ccecbf2989f8df229b`。重跑使用全新目录，原有模拟编号和旧版本不可拼合。
- [Homewood](university/homewood/README.md)第四至七轮已经按三轮常态起点重放，追加教室数全部 360 项达到下界。分别记录未受损授课原位不动及允许移动时的结果。没有实际学生或校方房间许可。第七轮摘要 `a03f1d3457713dba575ab447874226ad39bfaa35c4d656762aa4acdac37aac6c`。本机受限的文件夹依次为 `output/dec26/continuity-01`、`blocks-01`、`reserve-01`、`color-01`。不能公开这些文件夹。后续仅运行 verify，不能再向既有路径 collect。
- 下一批按 [Homewood 统一备用教室](university/homewood/fleet.json)与 [Berkeley 讨论名额](university/berkeley/headroom.json)的独立预算核算。原资源下结果保持不变。一次取消和停楼不可直接替代正式协议的多种预登记事件。

~~~sh
python -m university.berkeley.econ_run verify
python -m university.berkeley.econ_bound verify
python -m university.berkeley.protect_run verify
python -m university.berkeley.cancel_run verify
python -m university.berkeley.cancel_bounds verify
python -m university.berkeley.cancel_ledger --xlsx output/research/berkeley-cancellations-v2.xlsx
python -m university.homewood.reserve_refine check
python -m university.homewood.color_ledger --xlsx output/research/homewood-minimum-v7.xlsx
python -m pytest -q university/berkeley university/homewood
python -m university.progress --check
~~~

## 12 月 26 日第六个恢复点

代码复现提示。规模试验的登记指纹包括 `university/policies/__init__.py`。运行 89 与 90 引入的读取缓存改变了文件内容，既有登记拒绝该变化。已恢复与 `4b465e9` 字节一致的加载器，保留隔离与同长度文件替换测试。不得改签原登记绕过检查。可用 `python -m pytest -q university/scale university/policies/test_calendar_reload.py` 复核。此修复不新增实验单元。

真实全校仍未通过验证。当前 41 校在同一协议下各有 22 个待核单元，没有一份完整的学校授权名册、需求、审批、教学工时、教室占用和席位使用权可以充当验收输入。早期参考数、匿名外部基准、下列课表投影与模拟排班均须分别解释。

- `516378e` 增加 USC 两轮档案选择，`2114547` 在第三轮结束前登记第四轮，`9bbc59c` 提交第三轮全部 192 组和 732 条策略结果。原始时段逐日重放与运行摘要一致，哈希为 `63542f296f49ea12cc5e47abc11c4e5597aab3b48fc25026a736a6196fcd75b6`。全部 180 组停楼在不动无关项时均有局部恢复上界低于 95%。放开换房条件后需独立核算。
- [第九版目录](university/catalogs/pathways/reach9/README.md)保留 4,332 个原 ID，4,101 个能关联补充资料，559 个有同一份前四年都有具体课号的示例。没有将课程证据当作实际资格。[学生核对](university/census/faculty_detail/extension/cds_more.md)为 41 校 328 项，56 项缺数，保留年版差异。权威完整榜单仍未独立核实。
- 官方 [UniTime 历史基准](https://www.unitime.org/sct_datasets.php)只有匿名请求，发布方预先去除了部分冲突，且无法甄别本科身份。仅可另做求解器结构测试，不得作为任何目标学校或真实本科生结果。

~~~sh
python -m university.catalogs.pathways.reach9.coverage --deep
python -m university.directory --out output/research/directory-v9
python -m university.homewood.recovery_ledger --xlsx output/research/homewood-recovery.xlsx
python -m university.progress --check
python -m university.web --port 5058
~~~

第四轮按 [原注册](university/homewood/bands.json)逐项保留正常方案和关楼起点，未获验证的输出不得入表。先检查本机实验目录和进程，再决定是否使用下列恢复命令。只有相同摘要的原始投影和旧方案才能继续。公开重放见[实验文档](university/homewood/README.md)。

~~~sh
python -m university.homewood.band_trial resume --source tmp/policies/jhu27 --baseline output/dec26/continuity-01 --folder output/dec26/blocks-01
python -m university.homewood.band_trial collect --source tmp/policies/jhu27 --baseline output/dec26/continuity-01 --folder output/dec26/blocks-01 --archive output/dec26/blocks-01.json
~~~

## 12 月 26 日第五个恢复点

[目录汇总第八版](university/catalogs/pathways/reach8/README.md)按固定原目录 4,332 个项目 ID 有 3,912 个证据链接，420 个待补。新发现的停办、硕士和新设项目分别核对。不能把有证据视为可以完成培养要求审查。新入库的 Princeton 另待合并。用于全校验收的真实名册、选课权限、可用工时和房间批准仍不齐。所有留出校期的真实结果继续保留待核。

- `7214e7b`、`92ee493`、`aac4d9c`、`61d0a9f` 依次提交了分组目标、重新联排与固定教学安排的调剂对照。完整人数不变不代表每个学生都保留名额。默认保护原完整者。
- `fcc142e` 启动第一轮 USC 试验，`300d190` 保留 90 份重放记录并启动第二轮，`00cb8b1` 将第一轮接入工作台。[换室与增额档案](university/viterbi/README.md)分为 30 组原容量及 33 组另批容量。两轮只有仿真意义，保护休息的固定名册试验均未产生额外改进。
- 当前 Homewood 仍按第四个恢复点继续。受限基线在 `output/dec26/rooms-01`，检查 `output/dec26/continuity-01` 的全量 192 组后才可归档。初步诊断中相同冲突关系的时间块可压缩，但容量分配不一定能还原为同一教室贯穿整学期的排法。须逐日复核。不得把缺房时段当作未获配学生。

~~~sh
git rev-parse HEAD
git ls-remote origin refs/heads/codex/top40-undergrad-scheduling
python -m university.progress --check
python -m university.catalogs.pathways.reach8.coverage --deep
python -m university.directory --out output/research/directory-v8
python -m university.diagrams.transfer verify
python -m university.diagrams.transfer_ledger --xlsx output/research/group-exchange.xlsx
python -m university.viterbi.run verify
python -m university.viterbi.room_run verify
python -m university.viterbi.ledger --xlsx output/research/usc-ise-v1.xlsx
python -m university.viterbi.room_ledger --xlsx output/research/usc-rooms-v2.xlsx
python -m university.web
~~~

## 12 月 26 日第四个恢复点

提交 `f62cbdc` 记录 192 组固定场地的逐日复核。其 Windows 和 Ubuntu 工作流均因两份 Harvard 汇总 CSV 被忽略而失败。`ab570a7` 逐表核准后补齐两个依赖并通过两端 CI。该提交也提供分层联合排课。提交 `935861e` 保留 [24 个计算单元](university/diagrams/README.md)和原容量下的 [Homewood 重排登记](university/homewood/README.md)。深度组合测试的获配不等于真实全校可行率。需要另核原 95% 与 94.99% 例子中的最差专业以及个人得失。

~~~sh
python -m university.diagrams.run verify
python -m university.diagrams.ledger --xlsx output/research/diagrams-v1.xlsx
python -m university.directory --out output/research/directory-v7
python -m university.catalogs.pathways.reach7.coverage --deep
python -m university.web
~~~

从 `935861e` 启动 Homewood 第三轮，受限输入仍在本机。检查 `output/dec26/homes76.log` 和 `university/homewood/recovery.json`，不要覆盖现有结果。未归档且原进程停止时执行下列恢复命令，完成后将 resume 改为 collect。计时环境会同时记录在研的 campus 目录状态，实际求解代码摘要另行冻结。

~~~sh
python -m university.homewood.continuity resume --source tmp/policies/jhu27 --baseline output/dec26/rooms-01 --folder output/dec26/continuity-01
~~~

## 12 月 26 日第三个恢复点

第 71 批 `9fa0dac` 更新 4,332 个目录标识，第 72 批 `7fd609e` 交付 66 个 Wisconsin 休息保护实验与 68 个旧版 Homewood 压力实验。第 73 批 `f691868` 提供修正口径下的整学期固定教室求解器。所有 192 个事先登记的场地情景已运行并从本地对应表逐日复核，汇总摘要 `4f68f72588187380d77bc61f5676b1e8d83d47b49c408c4a4a4c0f74bca6c6e9`。原预算仍然缺房，额外空间只用于上界构造。下一步在原预算内缩小未放置量与数学下界的差距，并实测停楼后的改动数。下一条指令仅在本机有源材料时可重放。其余指令可在新克隆运行。

~~~sh
python -m university.homewood.semester verify --source tmp/policies/jhu27 --folder output/dec26/rooms-01
python -m pytest -q university/homewood university/catalogs/pathways/harvard
python -m university.madison.rest_trials verify --xlsx output/research/madison-rest.xlsx
python -m university.progress --check
~~~

哈佛专业培养要求和历史申报明细、Michigan 本科年级分母以及 JHU 新生课程保留规则单独接入。真实全校 K、N 仍不可验证。不得使用公开课表推断学生需求。

## 12 月 26 日第二个恢复点

第 68 批 `dfe9d14` 归档 22 次不换班、不换房的调课实验。对应代码 `9c09d2d`。峰值保护均通过，20 次全体学生 P95 下降，教师端 22 次持平。第 69 批 `92b2093` 登记并实现 66 次新增休息保护及改换讲课日实验，临时输出 `output/dec26/rest-01`。已有记录必须先验签，同一目录用 `resume`，先查看是否已生成 `university/madison/rest.jsonl`。第 70 批 `b0efbc8` 登记 Homewood 68 种容量条件，本地只读来源 `tmp/policies/jhu27`，受限整表不公开。后查的院系取消、合列和空间变化需独立复核。旧登记仅为现场资料不完整时的条件模拟。

~~~sh
python -m university.catalogs.pathways.reach6.coverage --deep
python -m university.directory --out output/research/directory-v6
python -m university.madison.day_trials verify --xlsx output/research/madison-days.xlsx
python -m university.homewood.experiment --folder tmp/policies/jhu27 --new output/research/homewood-recheck.json --xlsx output/research/homewood.xlsx
python -m university.web
~~~

Homewood 复建细节见[本地投影说明](university/policies/HOPKINS.md)。全校分母、实际教学许可、外部占用及独立留出学期仍均缺，41 校真实全校通过状态未定。工作台中选择 UW–Madison 首年联选，核对各班与前一版配对变化。任何新接收的院校匿名文件走本地导入，不在仓库提交。

## 12 月 26 日首个恢复点

恢复时本地和远端同为 `8ed4637`，主分支为 `b6983b4`。提交 `8fef7de` 归档 38 次 Wisconsin 首年 FIG 仿真并登记同资源复测。提交 `1fd0008` 是 18 次复测的求解代码，名册、候选生成和逐人分配见 [Madison](university/madison/README.md)。基准 840→880，人数 1,320。缺少实验室和时刻的 22 组留在分母。继续检查统一强度条件的峰值和跨楼 35 分钟时 3 个低于独立上界的组。另见 [USC 时刻冲突](university/policies/USC_PRESSURE.md)和 [BU 注册同组限制](university/census/faculty_detail/extension/bu_teams.md)。所有已看结果只可用于开发回归。

~~~sh
python -m university.catalogs.pathways.reach4.coverage --deep
python -m university.directory --out output/research/directory-v4
python -m university.madison.results --xlsx output/research/madison-fig.xlsx
python -m university.madison.reassign --xlsx output/research/madison-neighbors.xlsx
python -m university.progress --check
~~~

## 恢复与检查

从仓库根目录开始。用 Python 3.12 或 3.13 虚拟环境和 Node 22。下一条最短复核命令是 `python -m university.progress --check`。若本地仍有修改，先核实所属批次，勿用重置或清理覆盖。所有求解命令选用新的输出目录，已封存的文件只重放。

~~~sh
git status -sb
git rev-parse HEAD
git ls-remote origin refs/heads/codex/top40-undergrad-scheduling
python -m pip install -r requirements-dev.txt
python -m university.progress --check
python -m pytest -q
node --test tests/corridor.test.mjs
python -m university.baseline.replay
node university/baseline/verify.cjs
python scenario/replay.py
python -m wfla.room_swap --demo
python -m university.web.smoke
python -m university.campus demo joint --mode balanced --out output/restart/joint
python -m university.campus replay output/restart/joint
python -m university.web --open
~~~

[浏览器复核步骤与回滚](university/web/README.md)。本机页面仅供本地操作。课表导出的复核包可用 `python -m university.web.verify bundle.zip` 重建。班级和人员上传须预先脱敏。真实数据、映射和结果都应留在获授权的本地环境。

## 已验证的研究版本

|代码起点|已执行与保留结果|限制或反例|
|---|---|---|
|dba4155|[历史时间回归](university/baseline/README.md)，289,824 组，全部判定与班号对齐|没有真实学生分母。2027 排名完整名次仍属二手交叉比对|
|ef62691，5d19048|[joint-v1](university/campus/PROTOCOL.md) 与独立逐日审计。90 席最多满足 90/100，94 席仍失败，另增至 95 席才过线|证明适用于明确列出的授权选项|
|e07fcd3，be32e4f，b9dd6b1|[校历迁移](university/trials/README.md)，29 校及后续 12 校。逐一重建常态、21 个规定事故和 1 个额外极端情景的各方法|纯合成。接触结果后均归入开发回归，不能再作独立验收|
|7185fa0，0efdf3b|[全局恢复](university/trials/REMEDIES.md)再测，开发 251/609 与迁移 114/252 同时符合合成联合门槛|部分轻度情景提高总体分数却让新人失配，前次失败保留|
|e5aaf8e|[常态预置](university/trials/readiness.json)并核对 123 个新增需求事件|仅 26 个同时达到联合和新增人群标准，重档 0/41|
|f8f6001，b9dd6b1|[人数规模压力](university/scale/README.md)，同一情景合成名单总数 669,952。紧缺、另加实验室、另改时段分别登记|小型同质课程网络。改时后学生峰值 P95 上升，组合方案 UC Irvine 差一人，未证明容量不足|
|527bc0a|[原预算重算](university/scale/balance.json)，82 份改时试验均可核。组合 UC Irvine 为 28,704/30,204|相对第一轮组合，15,181 人次失配，首选下降，5 校学生峰值 P95 仍为 210|
|8f055af|[逐人保护](university/scale/guard.json)，全部 82 次达到保留第一轮完整者时的上界，共同人群峰值无人恶化。组合 UC Irvine 28,700/30,204|教师峰值 P95 维持 90。组合仍有 10,984 个重叠组低于线，首选损失 45,410 人次|
|8f055af|[需求上界](university/trials/intake.json)，123 起事件的总体及新增人数均达原条件下的上界|原条件下 97 起不能同时达到两项人数指标。独立[资源实验](university/trials/expansion.json)保留这些失败|
|22a7dc4|[授权对照设计](university/trials/expansion.json)，预检 342 个单元、275 个独立输入，另 67 个与同事件的对照完全相同|同一输入共用一份结果。原 123 次结果全部保留，尚无真实可用增量|
|63e8540|[逐项授权实测](university/trials/README.md)，275 份不同输入逐人复核。联合再加验新增组时原方案 26/123，只释放已有余座 65/123，允许增容 104/123|全部是合成实验。少一席对照 0/96。增容后 15 起改班下界超限，Cornell 重档和 Illinois 三档仍缺服务。不可将资源对照覆盖原结果|
|c5fb086|[USC 分班](university/policies/USC.md)工程等 19 个项目，1,436 个不重复班号|缺少逐班资格、房间和保留席位等，不作为可用本科供给|
|963afec，aa05b63|[专业目录工作簿及界面](university/README.md)与分档图、事件复测和增容对照。修正 USC 在读统计和开课抽取同名前缀导致的读表错误|原提交的两套 CI 失败记录保留。补测直接检查前端投影和 USC 班号分母|
|0efdf3b，b9dd6b1，62160c0|[Illinois](university/hybrid/README.md)同组需求的原完整保护、匹配与逐项必修保护|局部公开时刻加假设。先前超限四例仍保留。15 分钟假设下 397/632，未达到算术线|
|81d115f，62160c0|[本机工作台](university/web/README.md)与上次必修保护。回环服务、上传、资源占用、事故、撤销和受污染导出测试|交互预算有上限。未连接真实学生系统|

## 研究重放

以下仅重建公开数据或重放归档。完整逐人复核可能持续较长时间。求解与重放分开执行。封存数据与独立重算不一致时保留原副本，先查输入哈希、学期和代码版本。

~~~sh
python -m university.inventory
python -m university.directory
python -m university.progress --check --xlsx output/research/progress.xlsx
python -m university.pathways
python -m university.census.faculty_detail.extension.margin_report
python -m university.census.faculty_detail.extension.course_report
python -m university.census.faculty_detail.extension.load_report
python -m university.catalogs.pathways.wharton_sections.records
python -m university.catalogs.pathways.union.coverage --deep
python -m university.catalogs.pathways.grainger.records
python -m university.policies.usc_cases
python -m university.policies.term_tables
python -m university.census.faculty_detail.extension.e12 check
python -m university.campus.proofs
python -m university.trials.archive --workers 2
python -m university.trials.remedies verify --retain
python -m university.trials.remedies verify --transfer --retain
python -m university.trials.readiness report
python -m university.trials.intake verify
python -m university.trials.intake report
python -m university.trials.expansion verify
python -m university.trials.expansion report
python -m university.hybrid.run report
python -m university.hybrid.continuity report --strict
python -m university.scale.report
python -m university.scale.redesign_report
python -m university.scale.balance_report
python -m university.scale.balance_report --guard
~~~

## 正式验证仍缺的条件

[统一台账](university/ledger_data/README.md)中的 real_full 均为待核验。按排名不大于 40 并含并列确定的 41 校共 902 个学校与场景位置，尚无完整、经授权的独立留出学期。N、K、硬违规及 pass_95 为空。不存在可据以宣称达标或失败的真实整校比例。

1. 逐校补齐适用届别的本科专业分母、方向、学制、跨院规则、年级交叉与实际开班。公开声明专业、工资全时当量、在册人数不能替代选课请求、教师时段或名额。榜单及目录的范围差异见[覆盖说明](university/README.md)。
2. 使用[匿名输入模板](university/exchange/README.md)接收全体独立需求、资格与备选、已有占用、保留席位、可用教师合同、教室设备、例外与通勤。先核实校区、学期、遗漏及授权，再登记每校各个规定事件的真实强度与时限。不得把输入文件自报状态当作确认。
3. 归档新增试验仍须保留原有结果。已暴露单元只能复测。正式检验应另封存学期，在同一解中复核全员分班、时间、共享资源、学习进度、师生负荷、直接受损组和新增人群。
4. 当前研究缺口包括大规模多院系异质选课、低覆盖组、重度新增、部分恢复无解或受扰动上限限制、学生峰值升高和无观测工作量。新版本先冻结处理方式，再全量运行相同面板和独立重算。只保留可公开的聚合事实、程序与仿真证书。

## 12 月 26 日调课与教室压力更新

已完整归档 66 次休息保护实验及 68 项 Homewood 逐时段上界检查，分别对应原代码 `92b2093` 与 `9fa0dac`。复核命令如下。

~~~sh
python -m university.madison.rest_trials verify --xlsx output/research/madison-rest.xlsx
python -m university.madison.weekday_cut
python -m university.homewood.experiment --xlsx output/research/homewood.xlsx
python -m university.progress --check
~~~

第一版 Homewood 登记后补得计算机系撤班及跨列冲突，须按 [192 种新条件](university/homewood/adjusted.json)独立重算。新旧口径均无法据此确认实际缺房数。现有 FIG 岗位和讲课候选组合下，教师 P95 下界已经等于原值，重复相同搜索无法达成双降。
