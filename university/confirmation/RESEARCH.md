# 哪些公开资料足以检验本科全校排课

## Charter

本轮核查截至 2026 年 12 月 27 日。按[预登记](protocol.json)和[原评测协议](../campus/preregistration.json)，逐校逐学期问三个问题。

1. 能否从同一校区边界及学期中核对完整本科需求、资格、零需求和未成功请求？
2. 能否对同一份课表重建所有共享师资、场地、席位、历史变更和联选决定？
3. 公开论文或教务页面能否提供新的、从未用于调参的联合验收实例？

以含并列的[2027 版暂定名单](../baseline/ranking.json)为范围。名单采用两个二手名次表逐校核对，原发布方的完整列表尚未独立核实。院系、专业和历史学期样本不外推。抽查范围包括校方原页、论文原文或全文提取的定位段落、论文所述数据可得性和机构边界。未穷尽所有未索引材料或进入受限系统。本表记录本轮内部证据复查，未经校方背书。

## Canonical sources

- [逐校来源目录](../provenance/ATLAS.md)保留 41 校 202 个不同地址的 203 项观察，每个网址的单位、位置、时点与范围可在[来源工作簿](../provenance/campus-atlas.xlsx)核查。Michigan LARC 一页支撑两项观察。
- [IPEDS 统计口径](../census/README.md)、[班次和师资边界](../provenance/TEACHING.md)、[教室调度权限](../provenance/ROOM_SCOPE.md)和[选课量定义](../provenance/MEASUREMENTS.md)分别限定可用的数字。
- 下表按论文或注册处原页单列对象。论文中提到有校内数据，不足以证明本项目获得同一数据或可公开再发布。
- [本地运行规范](README.md)和[原始输入校验器](../campus/audit.py)规定怎样复查实际交付。签名接口采用 [PyCA 的 Ed25519 校验](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/)。

## Findings ledger

|记录|原始材料与定位|本次可核内容|对问题的影响|
|---|---|---|---|
|E1|[Yale 分班统计](https://registrar.yale.edu/registration/discussionlab-sections/understanding-discussionlab-section-statistics)，查看步骤第 3 项，以及[课程需求说明](https://registrar.yale.edu/registration/yale-college-registration/understanding-course-demand-statistics)|分班上限、注册、候补和余位有不同字段，分班报告需要校内登录。需求趋势可按状态筛选。|Q1。网页说明能核口径，不能恢复逐生未满足组合。|
|E2|[Duke Access](https://registrar.duke.edu/data-reporting/analytics/duke-access/)，工作簿清单与权限说明|院系和工作人员权限有别。毕业时的学术计划和修课人数有不同报表。|Q1、Q2。无法从工作簿说明恢复同学期的安排和工时。|
|E3|[Wharton Course Match](https://mba-inside.wharton.upenn.edu/course-match/)，MBA 注册与历史清算记录|MBA 的历史价格和程序可用于比较分配机制。|Q1、Q3。不能用 MBA 竞价代替 Penn 本科请求。|
|E4|[Berkeley Academic Senate，2025 年 7 月备忘录](https://academic-senate.berkeley.edu/sites/default/files/aepe_enrollmentcapacitymemo_july2025.pdf)，第 5 页注释、第 10–11 页筛选和附表|2024–25 全年 2,650 门本科课程中，有 930 门被列作紧张，245 门反复紧张。拒绝按班和学期去重，排除成功进入候补或注册者。|Q1。观察到未成交请求的一个部分，不能将不同班的数字相加当作独立学生人数。|
|E5|[ITC 2019 案例论文](https://doi.org/10.1007/s10951-023-00801-w)，第 3、4.2 节|Purdue 为秋季 2019 课表使用秋季 2018 的注册信息。房间冲突、转场、跨班约束可以用于模型对照。|Q2、Q3。历史注册可校准仿真，不能恢复新学期真实初始请求。|
|E6|[MPP-ITC2019](https://doi.org/10.3390/app162311877)，第 3.2、4.1、4.2 节和表 3|36 个实例中有 8 个没有学生。教师并非显式实体，事故和需求增长经过生成。|Q2、Q3。可用于扰动研究，无法验证某个目标校的师资权限与历史事故。|
|E7|[Undergraduate Course Allocation through Competitive Markets](https://arxiv.org/pdf/2412.05691)，第 3.1 节|2019 春一所匿名私立大学，6,023 名本科生，756 门课。偏好由注册记录估计，建模容量可能高于目录容量。|Q1、Q2、Q3。不能自行推断校名或把研究容量视为授权。|
|E8|[FIU 课程注册预测](https://doi.org/10.32473/flairs.37.1.135584)，Dataset 部分|2014 夏至 2022 春的计算机本科选课历史，经研究筛选。|Q1、Q3。跨期院系样本，不覆盖同一学期全部本科需求。|
|E9|[Harvard 课程分配工作论文](https://www.semanticscholar.org/paper/7b3e97262ff0022ed6e88ac9d82794d0c960dd6a)，所查 2009 版第 4 节和附录 B|实证对象为 2005–06 学年商学院 MBA 二年级选修课。附录另有构造样本。|Q1、Q3。对象和学历层次均不匹配。|
|E10|[Northwestern 分配研究](https://doi.org/10.4230/LIPIcs.FORC.2023.8)，第 5 节及表 1|硕士生问卷、变体和其他合成数据分别列出。|Q1、Q3。不能替代本科教务记录。|
|E11|[US Merchant Marine Academy 排课研究](https://arxiv.org/pdf/1612.08777)，第 1.2、4.2 节|2016–17 学年第 2 学段，模型假设已开足班。|Q2、Q3。学校范围不同，无法直接验证班额不足的情景。|
|E12|[Quest 选课研究](https://doi.org/10.1609/aaai.v28i2.19025)，正文第 2907–2908 页|加拿大院校为 2014 春季实施课程分配，研究内另有假设例。|Q3。不能据此生成美国目标校的通过记录。|

## Scope filter

选课、排课与最小变更重排的文献可以说明模型和实验设计。采用时保持其可检验的边界。E5、E6 支持把冲突、班级联动和资源扰动放在一起测试。E1、E4 表明登记、候补和未能登记需分别存储。任何一类记录都没有单独给出同一个人的全部课程组合。E7 的容量修订和 E11 的开足班假设不能成为本项目的基准条件。

## Object filter

逐校核对机构、校区、学历、学期、分母、席位权限、资源排他性与事件时间。E3、E8–E12 至少一项对象不符。E7 的匿名机构不得映射到名单中某校。E1、E2 只有报表定义与权限证据。E4 的选择条件偏向持续紧张课程，未给出原始学生间的共选连接。E5、E6 已用于方法开发。未来即使获得同一案例的更多材料，也不能将开发案例改列独立留出集。

## Conclusions

- **Q1 未闭合**。E1、E2、E4、E7 支持识别不同登记状态，仍无法核实同校完整初始请求。没有独立分母时，N、K、通过状态均留空。
- **Q2 未闭合**。E2、E5、E6 和逐校场地、教师核对支持部分硬约束。没有同一学期的完整占用、任教授权、教室设备及资格例外，暂不能核实全校资源。
- **Q3 未取得合格新实例**。E1–E12 和 41 校来源审计均未提供本项目可核验的联合材料。只对本轮实际核查的来源作此判断。未查到不能推断资料不存在或大学本身排不出来。

## Next steps / Risks

复现时先运行 `python -m university.confirmation matrix`。当前 41 所学校各有 22 个必测单元，全部未验证。后续新证据按原页、校区和版本关联，优先核实 E4 类拒绝数据是否能与同学期班额和跨班去重人数对齐。未链接的计数只作容量边界或仿真校准。真实学期需独立保管人及观察者验证授权、封存、时间与资源，再由本机按原始表回放。封存后发现漏项或调整算法，原批次进入回归，保留失败记录，另取独立学期。
