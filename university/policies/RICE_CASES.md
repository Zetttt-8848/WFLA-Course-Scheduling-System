# Rice 逐班上课日期、授权与跨列上限

本模块与 [202710 公开课表](RICE.md) 单独版本化。样本以科目为单位，先纳入该科目所有公开时刻明确的 CRN，再沿官方 **Cross-listed Courses** 补入直接关联班号。逐 CRN 检查课程标识、时段一致、互相列出同一组全部成员且合班上限一致。任一项不符则停止导出。**Other Sections of This Course** 只表示同课程的其他班次，不能据此合并资源或强制联选。时间未知的课程仍保留在原始开课快照中。

| 主科目 | 定时主班 | 跨列补录 | 含补录的时段行 | 闭合共享组 | 主班限制列表明列 Undergraduate | 主班登记合计 / 逐班分母和 |
|---|---:|---:|---:|---:|---:|---:|
| CMOR | 40 | 11 | 60 | 13 | 24 | 694 / 1,252 |
| ECON | 47 | 7 | 66 | 9 | 31 | 1,100 / 2,502 |

这两行来自 2026-12-20 UTC 读取的 [Rice 公开课程表](https://courses.rice.edu/courses/!SWKSCAT.cat)。行内只合计不同主班的 Section Enrolled 和 Section Max Enrollment。分母可能重复计算同一个容量池。分子是登记记录总和，不能推算独立学生、潜在需求或满意率。每个已发布合计至少涉及 10 个班且分子至少为 10，未保存任何逐班人数或逐人信息。供校准的原始班次集合见 `primary`。在有合班的情形下，Group Max 还须另行生效。

## 读数

- [CMOR 420](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=12970) 与 [CMOR 520](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=13099) 单班上限各为 40，两班共享上限也为 40。单独求解后简单相加会多出 40 个虚构席位。[校方说明](https://registrar.rice.edu/facstaff/cross_list_courses)区分跨列、等效课及不同的容量约束。
- [CMOR 220 的 13100 号班](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=13100) 的单班上限是 17。九个班共享 153。主讲和附加时段都须保留。**共享容量不等于全部时段相同**。本模块不自动合并空间或教师占用。
- [CMOR 500 的 12964 号班](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=12964) 有 0 与教师授权标记。按原值和标记保留，不能把 0 当作房间容量，也不能默认申请人有授权。
- [课程与开课规则](https://registrar.rice.edu/facstaff/catalog-rules)可用于核对注册术语。程序保留限制存在性和明确的层次允许列表。没有解析到 Undergraduate 的记录返回空值，不能等同于学生被拒绝。院系、培养层次、先修、配额与授权均需另查。

```python
from university.policies.rice_cases import meetings, summarize
print(summarize("CMOR"))
print([(r["ref"], r["section_max"], r["group_max"])
       for r in meetings("CMOR") if r["group_id"] == "12970+13099"])
```

`meetings` 逐时段返回主班和补录班。跨集合合并时按 `ref/index` 去重。不同集合的合计不得再相加。只按实际共享组计上限，且需服从各班自身上限。`level_list`、`flags`、`mode` 和 `type` 为辅助判断字段。`first/last` 来自各 CRN 的真实会议日期窗口。教室和可用余量未知。未经授权无法验证全校本科分配。

## 复算和重采

```bash
python -m university.policies.rice_cases
python -m pytest university/policies/test_rice_cases.py -q
```

如需新版本，在完成 [RICE.md](RICE.md) 的主表采集、安装和菜单核对后执行下列命令。发布器同时与仓库中锁定的 202710 主表交叉核对，基线变化时先独立复查。浏览器只访问公开 CRN 页面。未登录、未请求个人课表或受限预约信息。缓存中不写逐班登记人数。动态关联编号从公开渲染的跨列表读取，详情中的 SHA-256 是网页初始响应字节的摘要。服务器显示的登记更新时间按 `as_of` 原值保留。另行核对的上限保留 `cap_source`。

```bash
node university/policies/rice_sections.cjs tmp/rice-cache CMOR ECON
node university/policies/rice_sections.cjs tmp/rice-cache --linked CMOR ECON
python -m university.policies.rice_totals tmp/rice-cache CMOR
python -m university.policies.rice_cases --cache tmp/rice-cache/verified --subject CMOR --dest tmp/rice-cases --version 2026-12-20
python -m university.policies.rice_cases --cache tmp/rice-cache/verified --subject ECON --dest tmp/rice-cases --version 2026-12-20
```

完整连续抓取可在内存中产生一个科目的总量。发生中断并续采时，若要形成可核对的同批次汇总，请用 `rice_totals` 重新逐项核对该科目所有定时主班。CLI 使用实际采集日期作为版本参数。所有数字限于快照和样本，不对后续时点作保证。
