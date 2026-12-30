# UT Austin 2026 秋季期末时段复核

**Public-source check.** Seven official syllabus links cover 30 unresolved registration numbers. Two syllabi account for all 1,692 simulated positions that remained on hold in this subset. Public evidence does not establish institutional feasibility.

**复查结果**　保留原来 30 个注册号的待核状态。涉及 1,692 个尚未恢复的模拟人次中，1,408 个与生物课缺失考试结束时间关联，284 个与微积分考试缺失确切时段关联。两组都没有证据表明学生被学校实际拒绝。

## 研究问题与边界

本次查证于 2026 年 12 月 29 日 UTC 进行。P92 是[公开期末规则](../../../policies/AUSTIN_FINALS.md)的资料编号。复查对象为该规则中课程、学期、注册号和大纲链接已经列明，但考试时段不完整或互相矛盾的全部记录。

- **Q1**　是否能从原始大纲、修订版或按班公布的结果恢复一致的日期和起止时刻？
- **Q2**　这些缺口涉及哪些已排课人次？手头已有的其他课程时段是否足以确认冲突？

优先查对同学期同一注册号的教务处实际分配，其次为直接对应的大纲。课程模板只用于交叉检查。分别检验星期错误、时点缺失、文件修订、班号错配及常规模板与课程文件不一致。保留相同文件的不同链接，同时按文件摘要去重。没有套用其他班的考试时间，没有修改求解器、清除原有约束或重跑实验。

## 校方来源与查证边界

- **F1**　[教务处秋季时段表](https://registrar.utexas.edu/schedules/269/finals)列出常规考试的两小时安排和院系统一考试的三小时安排。按授课时段得到的常规模板不能确认某个班采取哪种考试。
- **F2**　[教师期末安排说明](https://registrar.utexas.edu/faculty/finals)区分是否举行考试、院系申报、正式分配和具体考场。安排可能更新。
- **F3**　两个入口都指向[按班查询](https://utdirect.utexas.edu/apps/registrar/course_schedule/final_exam/nlogon/)。本次网页检查和直接请求均得到日期转换错误页面，直接请求的 HTTP 状态为 200。没有取得任何班次的正式分配。该错误不表示免考。
- **F4**　检索接口额度用尽后，改查校方网站和原始公开 PDF。7 个链接全部有文件，按 SHA-256 对应 5 份不同内容。核对原文、页码和 8 处关键页面局部。未取得可替代当前记录的同班新版。下表为逐份链接及其核查页，TR 表示周二和周四，MWF 表示周一、三、五，均为校区当地时间。

| 课程与原始大纲 | 复查页码 | 注册号数量 | 印刷首节 | 默认时段，仅供比对 |
|---|---:|---:|---|---|
| [M 408N · 17415943](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17415943/) | 1、4、6 | 2 | TR 14:00 | 12-12 08:00–10:00 |
| [M 408N · 17415946](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17415946/) | 1、4、6 | 2 | TR 15:30 | 12-12 13:00–15:00 |
| [M 408C · 17365981](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17365981/) | 2、3 | 2 | MWF 10:00 | 12-10 15:30–17:30 |
| [BIO 311C · 17363246](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17363246/) | 3、7 | 6 | TR 09:30 | 12-14 08:00–10:00 |
| [BIO 311C · 17364716](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364716/) | 9、10 | 6 | MWF 09:00 | 12-14 10:30–12:30 |
| [BIO 311C · 17364719](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364719/) | 9、10 | 6 | MWF 11:00 | 12-11 08:00–10:00 |
| [BIO 311C · 17364720](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364720/) | 9、10 | 6 | MWF 12:00 | 12-12 15:30–17:30 |

| 大纲编号 | 原先涉及 | 已恢复 | 待恢复 | 无合格替代时段 | 有替代但未获服务 |
|---|---:|---:|---:|---:|---:|
| 17415943 | 0 | 0 | 0 | 0 | 0 |
| 17415946 | 0 | 0 | 0 | 0 | 0 |
| 17365981 | 284 | 0 | 284 | 284 | 0 |
| 17363246 | 1,432 | 24 | 1,408 | 1,306 | 102 |
| 17364716 | 424 | 424 | 0 | 0 | 0 |
| 17364719 | 204 | 204 | 0 | 0 | 0 |
| 17364720 | 0 | 0 | 0 | 0 | 0 |
| 合计 | 2,344 | 652 | 1,692 | 1,590 | 102 |

## 原始证据如何判定

- **F5**　两份 M 408N 大纲第 4 页都把 12 月 12 日 15:30–17:30 写作星期五。2026 年该日为星期六，第 6 页同时出现 2026 和 2025 年的学期标识。常规模板给出两个不同的起点，不能据此纠正原文。共 4 个注册号。
- **F6**　M 408C 第 2、3 页将第六次考试列为期末，暂列 12 月 10 日，具体时段由校方指定。即使允许剔除一次最低考试分数，也无法据此推定允许缺考。共 2 个注册号。
- **F7**　BIO 311C 的 17363246 第 3、7 页均给出 12 月 14 日星期一 08:00 开始。该起点与常规模板一致，但缺乏独立确认的结束时间。共 6 个注册号。
- **F8**　另 3 个生物课链接指向内容相同的文件。第 9、10 页称 12 月 10 日有统一考试，具体时段、地点待公布，课程文件提及两小时。校方当日有四个统一考试窗口，不能推定实际是哪一个，也不能自行把课程考试时长改作三小时。共 18 个注册号。
- **F9**　按课程名称搜索还会出现[两个其他班号 58375/58380](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17386634/)以及[另两个班号 58500/58505](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17371983/)。它们没有覆盖待查的 58510/58515，均未用于补全。

## 对既有模拟结果的影响

**F10**　上面第二张表按原始大纲列出[早期已排课方案](../RESULTS.md)与[事件后方案](../events/RESULTS.md)中同一位置的变化。24 组条件和 216 个样本保留全部 12,960 个重复位置，其中 4,248 个原先完整。把同一人次的所有待核原因一起保留。2,344 个涉及 P92 的位置各自只命中一份该类大纲，其中 204 个兼有活动票务限制，102 个兼有课程时刻修订。这两批均已恢复。待恢复的 1,692 个位置在原来的触发记录中均只带 P92 标记。该关联无法证明补足一份文件就会恢复相同数量的服务。

**F11**　原方案的个人负荷和时段限制下，1,590 个待恢复位置找不到完整的替代组合，102 个存在替代组合但受共享计算机课容量约束。复核仅引用[原有的容量证明](../events/RESULTS.md)，没有将纸面上的时段推断为可用座位。

| 待恢复关联 | 其他五门的重复课程数 | P92、P99 有完整时段 | 这两份资料未覆盖 | 其中有已知同日考试的人次 |
|---|---:|---:|---:|---:|
| BIO 311C 17363246 | 7,040 | 1,510 | 5,530 | 0 |
| M 408C 17365981 | 1,420 | 284 | 1,136 | 284 |

**F12**　生物课这组的已知时段中没有与所列日期相同的考试，仍有 5,530 门次在该口径下没有完整记录。微积分这组选中的 [C S 312 考试大纲第 3 页](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17399112/)给出 12 月 10 日 09:00–11:00。微积分时刻未知，同日尚不能确认重叠。未覆盖也可能表示课程无该类考试，需要逐门查证。

## 结论、限制与复核

优先核实 17363246 的实际终点，以及 17365981 的确切日期、时段与地点。若未来获得同班权威记录，应在新版本中保留原始决策和新证据再单独对照。所有人次数都是开发模拟中的重复位置。实际学生需求、注册资格、席位与全校验收值均未知。

[匿名对应表与文件摘要](evidence.json)只保留项目既有的顺序编号、课程时间和来源元数据。公开核查重算 216 × 7 行，包括零涉及行，核对两版原始时段标记及配对分母。[本地复查程序](sources.py)还要求原始三份[课程投影](../README.md)、7 份按文档编号命名的 PDF 和 PyMuPDF。它验证精确摘要、关键原文与课程归属，不尝试登录或传送资料。CSV 使用新的本地文件路径。

~~~sh
python -m university.longhorn.neuro_follow.exam_audit
python -m university.longhorn.neuro_follow.exam_audit --csv paired-exam-evidence.csv
python -m university.longhorn.neuro_follow.exam_audit --source-dir path/to/local-pdfs
python -m pytest -q university/longhorn/neuro_follow/exam_audit
~~~
