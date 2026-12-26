# Berkeley 2026 秋同列课号和实际组件核对

2026-12-26 按[冻结的院系课表](BERKELEY.md)中 96 个不同课号查询院系课程页。95 门从对应页的 **Class Schedule (Fall 2026)** 区块核对，[EE 98](https://www2.eecs.berkeley.edu/Courses/EE98/) 仅取得校方页面约两个月前的检索索引，标为 `indexed_only`。课程页与院表可能出自同一排课系统，两次相符不代表独立机构背书，更不能推断实际开班或到课。

`berkeley_joint.json` 只保存标准化的课号、时间、地点、互见代码和定位信息。每条 `sources` 的 `#` 后为该页面在当季列表中从 1 开始的显示行次，属于本次复核索引。相同标签、相同时空的重复显示行汇到同一条记录，保留每个页内定位。可将 `source` 中的 `{code}` 替换为 `#` 前的标签访问对应页面。无教师姓名、链接表单或受限的课程描述。

- 142 个显示行去重为 108 种标签。与 775 个 CCN 交叉核验时，将课程页的 CS、EE、EECS 对应到院表的 COMPSCI、ELENG、EECS，班号去前导零。未打印班号时只把 1 号列作候选。对每个已对齐键再核对整组星期、时刻和地点，不按原行顺序推断。142 个 CCN 能对齐，含 4 个两边都没有时间的条目。显示行数恰等于对齐 CCN 数，两种计量不能互换。
- 33 个标签同时列多个课号或班号，32 个可对到全部院表键。[CS 194](https://www2.eecs.berkeley.edu/Courses/CS194/) 中同列的 198-152 在院表未匹配，保持空值，不造新 CCN。194-244、194-245、294-244、294-245 为一个四成员标签。
- [EE 117B](https://www2.eecs.berkeley.edu/Courses/EE117B/) 和 [EE 217B](https://www2.eecs.berkeley.edu/Courses/EE217B/) 都逐行标出实验班，例如 102 班在周五 13:00–15:59 和 17:00–19:59 两次。不能仅据实验班标签将两门讲授判为合班。同理，[EECS 151](https://www2.eecs.berkeley.edu/Courses/EECS151/) 的讲授同列不推出讨论班也同列。

## 同室同刻的 152 对逐项解释

从[房间核对](BERKELEY_SPACE.md)的逐时段无序对重新计算，优先采用与具体组件对应的证据。

| 程序标签 | 对数 | 可复核到的事实 |
| --- | ---: | --- |
| `listed_together` | 37 | 双方组件在同一个当季显示标签 |
| `other_components_listed_together` | 97 | 这两门的其他组件有同列记录 |
| `catalog_alias_only` | 5 | 仅课程目录注明互见，例如 [CS C249A](https://www2.eecs.berkeley.edu/Courses/CSC249A/) 与 [EE C249A](https://www2.eecs.berkeley.edu/Courses/EEC249A/) |
| `same_course_only` | 1 | 同课号不同班，无对应同列依据 |
| `room_clock_only` | 12 | 只有相同的教室和星期时刻 |

没有任何一种标签可单独证明共享席位数、授课教师身份或所有联选组合。若实验按同列授课计一次房间占用，应登记为条件假设并另外检验独立班次解释。`coverage()` 保留每个课号的全部原班号和可对齐班号。`listings()` 提供显示行、房间、关联 CCN 和来源网址。`pair_audit()` 只在原 152 对上分列依据。所有直接证据不覆盖个人登记信息。

~~~sh
python -B -m university.policies.berkeley_joint
python -B -m pytest -q university/policies/test_berkeley_joint.py
~~~
