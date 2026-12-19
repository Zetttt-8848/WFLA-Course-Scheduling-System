# Udine 公开课表修复实验

一间教室临时停用，或一位教师在某节课无法到场。只移动直接受影响的课次够用吗？允许调整当天其他课次后，改动多少课、损失多少原有排课质量？

在六份公开课表上人为设置 144 次单节停用。直接法在 92 例中可行，扩展法在 138 例中给出通过复核的候选。**新增可行的 46 例，原竞赛的 UD2 软约束惩罚全部上升**，中位数增加 8 分，范围为 1 至 243 分。另外 6 例经两种方法均判定无解。这是给定约束和样本的计算结果，不能估算学校现场的停用概率、实际复课时间或师生接受度。

- [实验协议](protocol.md)在主实验求解前写定，未向外部平台注册。
- [分组结果](summary.md)给出实例、停用类型、状态和扰动范围。[主实验逐例记录](results.json)保留每一步变更。
- [事后探索](stability.md)只在已改时的课次间尝试空闲房间，记录[单独保存](stability.json)。这一探索没有回填主实验。

## 复现

从仓库根目录运行。第一条命令下载原始文本，后续命令使用本地缓存。核对、重放、事后探索只使用 Python 标准库和仓库代码。重新求解需要项目安装的 OR-Tools。

```sh
python -m benchmarks.udine --fetch --check
python -m benchmarks.udine --replay benchmarks/udine/results.json
python -m benchmarks.udine --out output/udine
python -m benchmarks.udine --replay output/udine/results.json
python -m benchmarks.udine.stability --out output/udine-stability
python -m pytest -q tests/test_udine.py
```

- 默认缓存为 `tmp/research-public`，可用 `--cache PATH` 改写。只有显式指定 `--fetch` 才会联网。获取器只接收与 [21 个 SHA-256 摘要](checksums.json)一致的文本，已有文件不匹配就停止。若上游镜像不可用，可把相同字节的文件按 `comp02.ctt`、`comp02.ectt`、`comp02.sol` 等名称放入缓存。仓库不分发原始数据、原解或第三方求解器。
- `--replay` 应重建 144 个案例、92 个直接法候选和 138 个扩展法候选。程序重新穷举每例直接法的所有合法位置，逐项核对课次改动、四项指标、停用和全周 UD2 得分。重放能验证候选可行性，扩展法的最优或无解状态仍须借助求解器验证。
- `--out` 要求新的输出目录。主实验写出 `results.json`、`paired.csv`、`summary.md` 和当次协议。重新求解不会覆盖仓库结果。事后探索总是从本目录归档的主实验出发，写出 `stability.json` 和 `stability.md`。
- 仓库保存最终引擎的完整一轮结果，没有逐例选优。开发时初版引擎也跑过全部案例。加入教师停用的时间松弛步骤后再次完整运行，随后为记录目标房间序号完整重跑。后两轮各例状态、扰动指标和软分相同。相较初版，四个案例的扩展法软分有变化，其中 `comp07-10-teacher` 的人课时和位移也有变化。总体可行数、最优数及表中的总体中位数不变。相同目标下可有不同分配，按秒的预算也受机器负载影响。

## 数据和检查

[ITC 2007](https://doi.org/10.1287/ijoc.1090.0320) 第三赛道使用基于课程组的大学排课问题。Di Gaspero、McCollum 和 Schaerf 的[技术报告 *Curriculum-based Course Timetabling (Track 3)*](https://www.eeecs.qub.ac.uk/itc2007/curriculmcourse/report/curriculumtechreport.pdf)定义课次、时段、冲突和原始软分规则。课表来自 Udine 同一系列，六份实例共享学校背景。每份按课次顺序等距抽取 12 节，因此是按课次选点，教师、教室、时段都没有独立均匀抽样。

| 文件 | 来源与使用方式 |
|---|---|
| `.ctt` | [Tomáš Müller 的 CPSolver ITC 2007 镜像](https://github.com/tomas-muller/cpsolver-itc2007/tree/a253a5a45a5b148d5a8981c3fd0af5ecf9ae4b06/data/ctt)提供赛题格式的课程、教室、课程组和禁排数据。 |
| `.ectt` | [Udine IOLab 的公开版本](https://github.com/iolab-uniud/cb-ctt/tree/9cb3eb63040241fd1954ba49abcaba64461702f6)用于交叉核对。仅投影 UD2 共有字段，忽略扩展格式的每日课次范围、附加课程标记、楼栋和房间限制。两份数据的共有字段必须完全一致。 |
| `.sol` | [TU Berlin 公布的课表和分数](https://page.math.tu-berlin.de/~lach/itcSolutions.html)末表中的 Comp01 至 Comp07，选取 ITC 2007 版本（如 [Comp02](https://page.math.tu-berlin.de/~lach/downloads/sol_comp02_itc2007.sol)）。读取时补回教室代码前缀 `r`。这些解在来源处标为可行。 |

Udine 数据署名为 © 2026 Sara Ceschia, Francesca Da Ros, Luca Di Gaspero and Andrea Schaerf，*Revisiting Local Search for Curriculum-Based Course Timetabling*，Computers & Operations Research，依[作者仓库](https://github.com/iolab-uniud/cb-ctt/tree/9cb3eb63040241fd1954ba49abcaba64461702f6#citation)所列文献与 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 许可注明。此处的字段投影和注入停用属本项目的处理。固定下载地址见 [sources.py](sources.py)。

[独立检查器](checker.py)先核对原始课次总量、周内日与节次、课程禁排、同一教室占用、同一教师或课程组的冲突。原解的竞赛软分必须依次复算为 13、43、76、38、314、41、19。软分为缺座人数之和，加上缺少教学日数的 5 倍、课程组内孤立课次数的 2 倍，以及每门课首个教室之外的额外教室数。孤立指该课程组当天相邻两侧均无课。原赛题把座位不足计作软惩罚。修复实验要求座位充足，故 comp01 因原表已有 4 节超容量而在注入前排除。

## 怎样读逐例记录

案例名含实例、从 1 开始的抽样序号、停用类型。其余索引均从 0 开始。`index` 指课表按日、节、课程代码、房间代码升序排列后的课次序号。`moves` 中 `shift` 是新节次减旧节次，`room_index` 是目标教室在所有房间代码升序表中的位置。`direct_options` 为独立枚举的合法时段和教室组合数。无解和未知的指标用 JSON 空值或 CSV 空字段表示。

在 `comp02-02-room` 中，直接法没有合法位置。扩展法调整两节课的房间，不改时间，涉及 304 人课时，UD2 惩罚增加 2 分。另一个极端是 `comp05-05-teacher`，扩展法最优候选改时 11 节，涉及 1,620 人课时，惩罚增加 243 分，其中课程组孤立项贡献 242 分。四项目标优先减少改时、改动、人课时和位移，未优化原竞赛软分。这些例子说明即使候选合规，仍须人工判断调整代价是否可以接受。
