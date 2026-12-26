# P90a · UT Austin 2026 秋 CH 104M 活动与场地

12 月 26 日核对校方 [52515 大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17385597/)、[53185 大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17795452/)、[53305 大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17795487/)。三个文件的 SHA-256 均为模块 `DIGEST_A`。本批只把这三份作为直接核实样本，按字节相同只解读一次。使用 [2 月印刷版](AUSTIN_PRINT.md)、[轮换场地](AUSTIN_ROTATION.md) 与 [学期大纲索引](AUSTIN_HB.md) 三层交叉核对。保留课程日期和资源事实，不提供大纲正文、个人、成绩或参与记录。

- 150 个印刷号中 140 个也在学期索引，构成 70 对互补首站。其余 10 个恰为周五 16 时的五对，状态待核。每对供复核空间轮换，无共同招生分母证据。
- 同为周五 11 时的 53185、53305 首站分别为 WEL 5.146 和 2.110，但指向同一 A 组内容。其第 1、5 页没有注册号到组别的映射。绝不能按文件标签或首站给每人分 A/B 组，也不能用 A 组反推 B 组日历。
- 第 4 页按每班 20 人、四人协作小组设计。Dry 需 WEL 2.110 及研究生助教或本科助教，Wet 需对应五楼实验室与研究生助教。具体五楼房号取对应注册号的印刷附注。人数是课程设计值，硬性班额、同室许可容量、当期余位、助教数与个人资格仍未获得。
- 第 5、9 页按 A 组给出 15 个周窗口。第 1 周导入，第 2、4、6、9、11 周 Dry，下一周各为 Wet。第 8 周写作，第 13 周无实验，第 14 周感恩节假期，第 15 周有 45 分钟考核。第 8、15 周仍缺实际到课时刻或地点。第 13 周只能排除常规实验。不能把 [P85](AUSTIN_ROTATION.md) 全程单双周投影直接当作出勤实况。实验 10 次共 1,200 分钟，不含导入、写作和考核。
- 第 15–16 页说明两类实验均须出勤。普通补作每种至多一次，缺课后三日内申请并等待审批。与其他课程或考试冲突不符合所列条件。Wet 补作排在隔周的周一，Dry 依相关助教办公时段，均无公开具体时刻。`makeup` 只处理所列必要条件，紧急或特殊安排需另行确认。不能用于排课冲突自动豁免。

## 复核

```python
from university.policies import austin, austin_hb, austin_chemistry as lab
profiles = {p["unique"]: p for p in lab.profiles(
    austin.sections("ut82-fall.jsonl"), austin_hb.sections("ut87-hb.jsonl"))}
p = profiles["53305"]
windows = list(lab.windows("A"))
scenario = list(lab.candidates(p, assume_group="A"))
decision = lab.check_session(p, "2026-10-30", "wet", site="WEL 5.146",
                             start="11:00", end="13:00", role="graduate_ta",
                             assume_group="A")
```

`profiles` 需要未经筛选的两份本地事实投影。`check_session` 适用于常规课，`conditional_match` 仅代表所传组别、时段、场地与角色在假设下相容。缺分组或缺角色时返回 `unknown`，有明确矛盾时返回 `mismatch`。`candidates` 保留所有窗口，只有 `lab_required` 为真的行是校历指定实验，日期为把原星期映射到窗口的条件投影。若持有合法副本，可用 `verify_directory` 比对三个以文档号命名的 PDF。

```powershell
python -m university.policies.austin_chemistry
python -m pytest -q university/policies/test_austin_chemistry.py
```

完整联表测试需先把 `WFLA_AUSTIN_PRINT` 与 `WFLA_AUSTIN_HB` 指向两份已核版次的本地投影。
