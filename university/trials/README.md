# 跨校校历与共享资源实验

[预登记](registry.json)先于本轮运行。[来源版本](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/e07fcd3f67ca38503774967c25c18d5ff46954d7)锁定输入生成、时限、求解器、随机种子与评测协议。所有 _policy-grid-v1_ 数据均为合成压力测试。每校按其日期和可查的时段模板建立一个小型共享系统，按 IPEDS 规模选择 64、96 或 128 个虚拟学生。选择四个专业名称作标签，学年分布、课程组合、通勤、教室与师资均为假设。published 也是生成的对照。不能据此判断哪所学校比较容易排课。

## 开发组

29 个学校配置分别运行 6 个常态方案，固定 balanced-1-1 作为突发事件起点。不得改选表现更好的版本。每个配置另有 21 个规定事件和 1 个极端全停用事件，各比较三种策略。在 2,088 条方法记录中，1,760 条得到可独立核验的课表，均为零硬违规。其余 328 条无可交付解，K 与硬违规数留空。不会把已排学生的部分课表计为完整获配。所有真实验收栏均为空。

| 常态方法 | 在各自样本达到整校算术线与预算的配置数 / 共 29 |
|---|---:|
| published 固定教学安排 | 10 |
| coverage 联合最大化完整分班 | 28 |
| decomposed 先排教学资源再配学生 | 19 |
| balanced-1-1、balanced-2-1、balanced-1-2 各自 | 各 28 |

Illinois 的平衡方案为 72/128，有一个设计流 0/32。不能用其他学校的结果抵消。在两个非默认平衡权重下各有一项只找到可行解，未证明多目标最优。

| 规定突发场景 29 × 21 | 同时满足样本覆盖、恢复、变动与时限 / 609 | 受损组达到恢复线 / 有受损者的 460 | 无可交付方案 |
|---|---:|---:|---:|
| none 撤下受损安排 | 95 | 0 | 137 |
| local 冻结无关区域 | 177 | 58 | 52 |
| global 全局协调 | 250 | 130 | 52 |

受损组恢复线只考核该组限时恢复人数。被判无受损者的 149 个事件不以 100% 恢复计分。每种可交付修复都未使原本完整且未受损的人丢失完整安排。52 个没有全局方案的规定事件涉及取消班次或多事件叠加。另列的 29 个极端事件均无可交付方案。历史失败仍保存在逐校档案。

## 复核

~~~sh
python -m university.trials.archive --split development --workers 2
python -m university.progress --check --xlsx output/research/progress.xlsx
python -m pytest -q university/trials
~~~

首条命令不调用优化器。根据生成器重建完整输入，核对每校冻结人群、种子、源提交和方法预算，解码压缩分班，重新计算课程、席位、人员和全部个体结果。逐一重建事故前的完整获配者、事故冲击、新增需求和可调整范围，再核验恢复数字及明细哈希。第二条命令检查整张进度表与档案索引是否一致，输出不同证据类别的筛选页。档案以 Git 版本作追踪依据，哈希用于发现内容差异，不能证明计时设备或原始信息的真实性。

全量重新求解请在已锁定提交的独立干净副本中安装依赖，使用一个新目录。保留旧档案。墙钟时间、峰值内存、多解时的选择以及是否达到超时上限可能受设备影响。新一轮测量不覆盖原记录。

~~~sh
python -m university.trials.run --split development --out output/new-policy-run
~~~

在含核验器的当前分支中，可指向上述新目录并另存核验结果。源版本、方法或预算变化需单独登记。

~~~sh
python -m university.trials.archive --split development --from-runs output/new-policy-run --directory output/new-policy-archive --workers 2
~~~

## 迁移组

[迁移登记](transfer.json)规定未参与此面板调参的 12 所学校均须使用原生成器，随后在相同初始课表上另测具备限时保留候选功能的全局恢复方法。两次使用同一份输入，同一实际受损组，单列新增与丢失的成功单元。规模测试是独立的合成课程网络。比较这里的 12 校旨在考察同一求解器应用于不同校历，没有留出任何真实整校学期。

在冻结的 e07fcd3 运行 `python -m university.trials.run --split transfer --out output/new-transfer`。归档使用上节相同命令，将 split 置为 transfer。带有已复验初始课表的版本可运行 `python -m university.trials.remedies run --transfer --retain --out output/retained-transfer`。
