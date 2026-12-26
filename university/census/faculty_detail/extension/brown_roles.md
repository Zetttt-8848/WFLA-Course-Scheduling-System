# Brown CS 秋季 2026 的助教招聘与本科课表

将三张**校方招聘列表**同[已核周课表](../../../policies/BROWN.md)按学期、完整课号和后缀对应。保留周课表上 11 个本科号段和 31 个本研混合号段，逐一对应 42 个 CRN。只将 2000 段计入排除项。各类名单在页面上明确写 Fall 2026。[招聘首页](https://cs.brown.edu/courses/ta/hiring/)另有 Spring 2027 的申请时间，不覆盖各职位的原始学期。首页明确本科生及硕士生都能申请三类，博士生另有渠道，故不可据岗位名称认定实际参与者均为本科生。

| 校方名单 | 总条目 | 排除纯研究生 | 余下招聘标签 | 挂接本科课号 | 挂接混合课号 |
|---|---:|---:|---:|---:|---:|
| [普通 UTA](https://cs.brown.edu/courses/ta/hiring/courses-hiring-utas/) | 37 | 4 | 33 | 10 | 25 |
| [负责人 HTA](https://cs.brown.edu/courses/ta/hiring/courses-hiring-htas/) | 41 | 5 | 36 | 10 | 29 |
| [联合 UTA/STA](https://cs.brown.edu/courses/ta/hiring/courses-hiring-stas/) | 9 | 0 | 9 | 7 | 2 |

联列课号可以共同指向一个招聘标签。例如两张普通 UTA 分别写 0320 和 1340，而 HTA 名单把它们列为 0320/1340。保留这一层级，既不拆分或累加人员，也不推断同一教员或共享实际课位。三类合计 78 个标签连接 83 条课号关系。折回 42 个 CRN，9 个有三类、26 个有普通和负责人、4 个只有负责人、3 个无明示匹配。缺项为 CSCI0111-E、CSCI1690、CSCI1953-C，无明示匹配仍可能另有助教。未将 0111 的三类招聘转给 0111-E。招聘没有给出落实的人员数量、实际每周工时、可用时段或每节课的安排。

## 工时与教学角色

- [普通 UTA 工作说明](https://cs.brown.edu/courses/ta/pubs/uta-missive.html)在学期内给出每周不超过 10 小时的指引。也说明超时应如实记录，并称多数人每周另有至少两小时答疑。它不构成实际负荷的精确统计，亦未对每人强制扣除两小时。
- [联合 UTA/STA 规则](https://responsible.cs.brown.edu/sta-program.html)给出每周至多 15 小时，两类工作预期大约各半。不能自动给出 7.5 小时可调实验容量，也不能将一个联合岗位当作独立两人。
- [负责人职责](https://cs.brown.edu/degrees/undergrad/jobs/hta/)未给出此处可核的固定班次工时，保持空缺。以上指引未单独指明学期。[0111 与 0111E 实验条件计算](brown_labs.md)仅为假设每个实验有两位普通 UTA 的压力场景。

## 复现

`notices()` 保留每个原标签一行及其一到两个同届课号。规范化例子 `cs1952A → CSCI1952-A`，不近似配对。`by_crn()` 每条时段课表一行，`hiring_labels` 只列明确对应的原标签。`coverage()` 返回互斥计数。前两者的未知字段均为 null。`progress_rows()` 每类职位一行历史参考。校方将招聘页更新到其他学期会触发复核，不能自动用新名单替换旧名额。在线重放需 BeautifulSoup。

```powershell
python -B -m university.census.faculty_detail.extension.brown_roles check
python -B -m university.census.faculty_detail.extension.brown_roles replay
python -B -m pytest -p no:cacheprovider -q university/census/faculty_detail/extension/test_brown_roles.py
```
