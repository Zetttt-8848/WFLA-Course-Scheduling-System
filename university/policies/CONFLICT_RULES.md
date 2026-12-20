# 本科课程发生时间冲突时，注册系统会怎样处理

`conflict_rules.json` 版本日期 2026-12-20，面向秋季本科排课审查。41 校共 49 条记录，列出 55 个可回查的官方网址。通过 Exa 和网页检索定位注册处、课程目录、学院规定及候补操作说明，人工核对文字后按适用范围拆分。43 条未查到明确的适用学期。已注明生效年份或更新时间的记录也须在正式使用前确认版本。

40 所学校的公开材料涉及上课时间冲突。27 条规定或例外程序、11 条注册系统操作、8 条候补说明、1 条分班结果、1 条院系建议分别记录。最后 1 条为 Georgetown 的缺口。其[联选说明](https://registrar.georgetown.edu/registration/registration-resources/linked-classes/)要求特定组件同时修读，尚不足以确认秋季本科时间冲突规则。没有将暑期或法学院条款套用至此。

## 如何核验

```python
from university.policies.conflict_rules import records, review

for card in records("umich.edu"):
    print(card["scope"], card["layer"], card["note"], card["sources"])

result = review("cmu.edu", 9, class_code="4", nonstandard=True, business_days=5)
print(result["hard_conflict"], result["cards"][0]["checks"])
```

输入为两节必须出席的课在**同一当地日期**的已知交叠分钟数。先依据教学日期、停课和补课安排确定两课确实相遇，再用较早的结束时刻减较晚的开始时刻，负值按零处理。仅端点相接时没有时间交叠，仍应另查[场地转移](TRAVEL.md)。不要把未知时段或日期传成零。多次相遇应逐次检查，不能跨周累加套用单次阈值。

同校材料可能针对不同学院、程序或阶段，函数将各条并列返回，调用方需对照 `scope`、`edition` 和 `locator` 判断适用性。额外输入只用于假设情景，未传值视为未知。正数重叠始终保留 `hard_conflict=True`，不会更改求解器的可行域。没有教师、学生或个案申请记录。即使所有已知检查均通过，`eligibility_verified` 与 `seat_available` 仍为空。有关考试的说明仅供查阅，检查函数只处理课堂时段。

## 相似措辞下的不同条件

| 学校 | 明文规定 | 复核方式 |
|---|---|---|
| [CMU](https://www.cmu.edu/hub/registrar/registration/ctc-faq.html) | 本科申请限校方认定的 class 4 或 5。非标准排课交叠小于 10 分钟是可能受理的例子，毕业最后一年主修必需且没有替代课另有可能 | `class_code` 用校方代码。9 分钟与 10 分钟分别检查，不能仅凭时长排除所有例外 |
| [Brown](https://college.brown.edu/design-your-education/explore-open-curriculum/course-selection/registering-courses) | 必到时段交叠超过 10 分钟通常遭拒 | 10 分钟仍需申请，11 分钟提示通常遭拒 |
| [Penn College](https://www.college.upenn.edu/advising-resources/policies-and-procedures/policies-governing-courses-and-registration/courseload) | 不超过 15 分钟可在双方教师书面许可后提出请求。灵活安排的工作室或实验课另查 | `flexible_lab` 只表示可灵活安排个人时段的实验或工作室课。提前两工作日是建议，CMU 提前五工作日是要求 |
| [Harvard College](https://registrar.fas.harvard.edu/enrollment) | 课程豁免与毕业年级学生申请是两条不同路径 | `senior=False` 仅排除后一种情形 |
| [Michigan 注册处](https://ro.umich.edu/registration/registration-terms-tips)、[LSA](https://lsa.umich.edu/lsa/academics/lsa-academic-policies-and-procedures/registration.html)、[Economics](https://lsa.umich.edu/econ/undergraduates/faq.html) | 自助系统允许勾选，学院与经济系另有要求 | `irregular` 指至少一门课没有经常性固定课时。不可自动视为教师已同意 |
| [Berkeley](https://www.registrar.berkeley.edu/enrollment/how-to-enroll-in-classes/) | 至少一班设置允许时间冲突才可能通过自助检查 | `either_allows` 指两课任一有该设置，仍有确认、候补与院系要求 |
| [Stanford](https://studentservices.stanford.edu/my-academics/enroll-classes/how-do-i-enroll/enroll-class)、[Columbia](https://registrar.columbia.edu/content/add-or-drop-class)、[UW–Madison](https://kb.wisc.edu/registrar/15002) | 各自涉及递补前拦截、转入后解决、允许进入候补 | 加入候补、转入与最终保留分别核实 |

`business_days` 由调用方依相应学校日历计算。CMU 相对加课截止日，Penn 相对选课期末。程序没有假定工作日与授课日等价。候补优先、先修、开放时点、席位和其他注册许可仍须独立核查。

```bash
python -m university.policies.conflict_rules
python -m pytest university/policies/test_conflict_rules.py -q
```
