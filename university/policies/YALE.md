# Yale College 2026 秋季本科目录时段

2026-12-20 检查 [Yale College 2026–27 课程目录](https://catalog.yale.edu/ycps/courses/)列出的全部 122 个学科页面。这里的观察单位是目录标题和随附时刻。没有查到对应的注册班号，不能把目录课程数当成开班数。16 页没有标准课程块，不能据此宣称这些学科没有课程。也不能推算学校完整学额、实际招生、预留、时段占用或学生选课方案。

| 离线复核步骤 | 数量 |
|---|---:|
| 122 页中的原始课程块 | 2,555 |
| 排除仅春季的普通标题 | 888 |
| 排除含 and 的复合标题，暂不拆出连续教学安排 | 77 |
| 排除未识别的课号标题，含方括号条目 | 34 |
| 保留单式秋季或双学期标题 | 1,556 |
| 合并同一组课号的跨列后 | 1,087 |
| 其中跨学科代码的组 | 362 |
| 仅秋季标记 a | 905 |
| 其中有明确星期和时间的组 | 704 |
| 后者共计目录时段 | 714 |
| 标记 a or b，按双学期另列 | 182 |

[旧版校刊的课程标记说明](https://bulletin.yale.edu/sites/default/files/ycps-2023-2024.pdf)用于解读小写后缀，时刻全部来自本期。双学期中有 6 组仅列一套具体时刻，保留原值，不纳入秋季时段。HTBA、空值和仅春季时段都不补齐。多个时段只保留同一标题下的关联，可能含放映或讨论等，未据此决定学生是否必须同时参加。课堂首末日期不借用学期边界。

按[本期目录释义](https://catalog.yale.edu/ycps/key-to-course-listings/)，标题中的多个学科代码表示各相应院系专业的课程计入关系，L 表示科学实验课。按完整课号集合归并，若两个集合共享课号却不完全相同，或不同院系标注的时刻不一致，解析器停止并要求复核。不能将这些课程变为多个独立容量池，也不能推断学生能重复计分、免除先修或满足任意毕业要求。例如 [CPSC 4550](https://catalog.yale.edu/ycps/courses/cpsc/) 和 [ECON 4425](https://catalog.yale.edu/ycps/courses/econ/) 的 MW 14:35–15:50 只计一次。

## 注册与资格

[注册处](https://registrar.yale.edu/registration/yale-college-registration/how-yale-college-students-register-for-classes)要求有指定配套讨论或实验班的课程在注册时同时选择相关组件。[分班与候补说明](https://catalog.yale.edu/departmental_academic_support/registration_add_drop/waitlisting/)允许部分小班在注册期候补，增退选期不能按此候补。收到空位通知后有 24 小时认领。目录标题本身不能证明具体的联选关系，故不生成班对。学期注册页面随时间改版，未把现有春季日期当作秋季窗口。

[yale-rules.json](yale-rules.json)收录 12 个计算机与经济学条目的部分明确条件。保留原课程号，不自动转换旧号。one_of_each 每组任选一个且各组都要满足，options 每条完整路径可单独满足。CPSC 4880 的先修组合留待人工确认。所有标记都仅供核查，无警告不代表可以选课。

```bash
python -m university.policies.yale
python -m pytest university/policies/test_yale.py -q
```

```python
from university.policies.yale import grouped, meetings, review, progress_rows
print([x for x in meetings() if "ECON 4425" in x["codes"]])
print(review("ECON 1111", year=3, qualifications=["ECON 1116"]))
print(list(progress_rows()))
```

按目录 slug 从 [yale-fall.json](yale-fall.json) 找到原页面。各行依次为课程块序号（从 1 起）、课号组合、时刻标记。联网更新需要 requests 和 beautifulsoup4，先运行 `python -m university.policies.yale_source 新目录`，再运行 `python -m university.policies.yale_source 新目录 --pack 新快照.json`。单线程限速采集公开课号与时间字段，遇到改版须重检。资格条件与规则须另行人工复核。
