# 公开班次与假设请求的联选仿真

所有研究均限定于选中的本科课程，证据类型 public_simulation。登记见[实验设计](registry.json)和[预先冻结的输入摘要](inputs.json)，另有[Illinois 第三学期面板](../illinois/README.md)。学校网页和采集版本分别见[Atlanta](../policies/ATLANTA.md)、[Rice 跨列](../policies/RICE_CASES.md)、[Rice 保留名额](../policies/RICE_RESERVATIONS.md)。没有学生真实组合、跨院师资合同、完整占用或逐人授权信息。班级和师资条件的缺口均不能据此关闭。

## Georgia Tech

[物理学院的 Physics 与 Applied Physics 学士示例](https://physics.gatech.edu/undergraduate/course-schedule)在大一秋季把 MATH 1551、1553 同列为两个 2 学分项目。仅此交集纳入需求，占示例 15 学分中的 4 学分。另一条微积分路径未混入。两个专业的分配比例为模拟假设。按[数学系规则](https://math.gatech.edu/node/99)同时选择相同字母的讲课和 Studio。只保留课程表内时段明确、讲课和 Studio 都有 AV 目录 Seating 的配对，得到 21 对、28 个不同班次。MATH 1553 J 按当期课表保留 MWF 和三个周五选择，未按一般性上课频率修改。不能将这个子集视为学校全部班次。

实际房间和时刻固定，面板用公布座位作为乐观上限，再测试 75% 的假设可用量。课程上限和日期未知，统一采用主学期教学日期。低、中、高三组分别按最紧课程的教室联选上限的 80%、100%、120% 向上取整。跨楼时间取 15 或 30 分钟。给定三个讲课岗位和六个 Studio 岗位，按开始时刻、既有安排和可用性列出两个人选。全部为虚构岗位。固定基准中的授课者也由同一算法指定，不能当作原校教师课表。

## Rice

基于 [Operations Research BS](https://ga.rice.edu/programs-study/departments-programs/engineering/computational-applied-mathematics-operations-research/operations-research-bs/)、[Mechanical Engineering BSME](https://ga.rice.edu/programs-study/departments-programs/engineering/mechanical-engineering/mechanical-engineering-bsme/) 和 [Computational and Applied Mathematics BA](https://ga.rice.edu/programs-study/departments-programs/engineering/computational-applied-mathematics-operations-research/computational-applied-mathematics-ba/) 表中的实际课号，逐项保留官网页、原表编号和行号。登记的 4 种双课组合和年级假设仅供试验。各课同学期修读、资格核准、人数及优先资格分布均未由校方证实。

- CMOR 220 的 9 个班都有相同时刻的第一段和另一个必选段。假定第一段为一间 153 席的共同讲课。第二段分别占用本班上限和共同上限，每人只在第二段扣减一次共同名额。9 个实际班号及各自第二时段保留。假设 4 位实验助教和 4 间教学空间，轮换备选岗位。
- CMOR 420 只纳入本科号。共同上限 40，模拟 CMOR 520 已占 10 或 20 席，不生成研究生需求。COMP 140 的 4 个班均为 72 席，其中保留 60、59、60、60 席。只有明确带 FA26 标签的合成请求能获得这些名额，年级不赋予资格。每个班保留公布的上限，未观测的其他占用、保留量和释放规则仍是缺口。
- 本次观察无法获知真实房间，全部岗位和教室都依照实验登记假设提供，共用同一虚拟教学点。负荷强度只区分教学活动，未按专业、课号或分数推断难度。单日峰值单位为强度分钟。

## 复现

~~~sh
python -m university.hybrid.run verify
python -m university.hybrid.run report
python -m university.hybrid.run run --out output/repeat-linked
~~~

verify 从原始结构化课表与输入规则重建各个已归档实验，再核对逐人分班、必需组件和时间地点。report 额外生成 output/research/public-simulations.xlsx，列出完整人数、分组、共同样本的负荷与原完整获配者失配人数。run 从干净的冻结版本开始单独重跑 Rice 和 Georgia Tech，保留本机环境和时间。单个方法失败时不使用其他版本替代。归档工具只接收对应运行目录与同一版本的可复核输入。

## 第一轮核验

Georgia Tech 最高需求 140 人时三种方法均分配 116 人。额外扣减假设可用容量后，116 人中只能满足 87 人。Rice 的 195 人基本情景均达到 195 人，增加本研合班的外部占用后则均为 185 人。此时 18500 < 18525，不能按显示的近似百分数通过。没有保留席位资格时降至 184 人。有关师资、席位及学生偏好的设定仍须校方验证。

Illinois 的两个基线见 [第三学期设定](../illinois/README.md)。在 10 分钟跨楼假设下，基本情景两个方法均满足 446/632，但放开调时后 74 名原完整者失配。在 15 分钟假设下，调时从 306 增至 397。独立的[原获配者保护试验](continuity.json)预先规定全部六组重新求解，原完整者均须保持完整。两种参照都保留，未减分母，未增加时段或容量。命令为 `python -m university.hybrid.continuity run --out output/repeat-continuity`。

第一轮逐人保护用 0efdf3b 运行。12 个方法单元中 base 和 tight 的两种模式均超过 12 万条路径上限，4 个未知结果均保留。其余 8 个有效结果覆盖 light、surge、ceiling、travel15，原完整者均未失配。最后一组原 306 人全保留，新增 91 人，改时 3 班。部分结果仅证明可行。使用 `python -m university.hybrid.continuity report` 复核，重建两套共同人群比较。后续[课包计数匹配](matched.json)使用相同预算和全部原场景，各命令加 `--matched`。

### 按既有课包匹配

b9dd6b1 在相同的六个情景重新生成两种策略，共 12 份可独立校验的分配，原完整者均保住完整课包。原先四个路径超限单元的独立新结果在基本和紧缺情景分别为 446/632、325/632。二者都达到各自的组件容量上界。改变转场时间的情景从 306 升至 397，改时 2 班，仍低于 95%。仅轻量情景两臂达到样本线。

稳定模式的基本情景保住全部原班，与不保护时损失 74 人形成对照。均衡模式仍有重要退化。基本情景仅得到可行解，首个有效候选耗时 119.43 秒，最后解码已超过 120 秒。632 人的分配记录均有变动，原本不完整的学生中有 51 人比原方案少获必修。紧缺情景有 47 人少获必修。保护全套课包不足以保护每位学生的必修进度。不能用该结果作舒适度改善结论。运行 `python -m university.hybrid.continuity report --matched` 检查全部记录。

### 每项必修的获配下限

[同一输入的第三轮](mandatory.json)在保护完整者外，对每人每项必修设下限。核对上次的分配和输入摘要后，原本部分获配者也不得少得已经获得的必修数量。只允许在该请求事先许可的组合中换课。独立核查所有人数和资源。若两个必修分别缺 186 和 61 席，至少损失 247 个必修单位，但可能只影响 186 人。课程有多个必选组件时只用最紧的一项。若完整者人数、毕业年级人数、必修总量达到各自上界，原课表同时实现零调班、零换课，按当前优先级已无改进空间。

`python -m university.hybrid.continuity run --strict --out output/repeat-requests` 重跑各臂。开发集和限额不变。保护可能降低能达到的最高完整人数，不能用来缩减分母或替代自由调度的对照。

62160c0 的 12 份课表经逐人重建，零硬违规，零原完整者失配，零既有必修项损失。基本、轻量、增长、紧缺、高容量的两臂均证明原方案在上述目标次序下已最优，分别为 446/632、418/421、472/843、325/632、567/632。只有轻量达到样本线。相较上一轮均衡模式，基本与紧缺各自的必修获配减少人数由 51 和 47 降至 0。

15 分钟转场的两种方案均有 397/632 人完整获配，原 306 人全部保持，必修从 1,465 增至 1,578 项。改动 2 个班，113 人分配不同。稳定方案完成全部目标，均衡方案仅在前五级证明最优，首选优化超时。两种方案全体学生峰值最大值均从 220 升至 240，未通过无退化检查。原完整人群的峰值在稳定方案有 22 人下降且无人上升，均衡方案恰好相反。不能按方法名称断定均衡方案更舒适。用 `python -m university.hybrid.continuity report --strict` 复核 444 行分组及 240 行配对指标。
