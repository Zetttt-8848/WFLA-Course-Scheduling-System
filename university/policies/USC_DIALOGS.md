# USC 2026 秋季 · 逐班日期核对

原班表公开时刻和显示名额分母。这里另外核对公开 **View More** 所显示的 session、授课起止、登记及退课节点、假期和考试周。班号与日期的关联来自该班的面板。按班号精确联结，未查看的班号保留未知。旧版 `usc.sections("campus")` 原样保留。

## CSCI 首批

[计算机科学公开班表](https://classes.usc.edu/term/20263/catalogue/program/CSCI/school/ENGV) 中 102、103、104、170、201、270 六门全部 47 个班号，逐行核对均为 001。全部自 8 月 24 日至 12 月 4 日，9 月 11 日为加课与改为 P/NP 的截止日，无 W 退课截止 10 月 9 日，带 W 退课截止 11 月 13 日。感恩节停课 11 月 25–29 日，考试周 12 月 9–16 日。与[注册处 9 月 16 日版](https://arr.usc.edu/wp-content/uploads/schedule-of-classes-session-codes_fall.pdf)同名的九个日期字段全部一致。改 P/NP 仅面板提供，不能从表中互证。面板只列了感恩节长假，因此还需核对[教学日历](https://arr.usc.edu/registration-calendar/)，另扣劳动节、秋假和 11 月 11 日。

45 个班号时刻完整。30028、30029 的 Quiz 仍为 TBA。30027 的周二 19:00–20:50 依校历可投影到 15 个日期，无法据此推算实际测验次数或专注时长。47 个面板的 syllabus 区均显示获取失败，外部网站仍可能有材料。CSCI 102、103、104 和 EE 109 另见[课程网站及具体测验安排](USC_CASES.md)。课程页相关课号的链接不能证明先修课的逻辑关系，也没有核实个人免修或配对许可。

## 离线使用

```python
from university.policies import usc_dialogs
rows = {r["section"]: r for r in usc_dialogs.observations("cs")}
assert rows["30027"]["session"] == "001"
slots = list(usc_dialogs.meetings("cs"))
```

`observations` 保留原记录，附班号日期、检索时刻、目录引用、PDF 交叉检查。每个班号只有一条。 `meetings` 按时段展平，保留无时刻行。仅当 001 的时窗与两份资料吻合且有完整星期起止时，才附 `calendar_dates` 候选授课日。 `attendance_dates`、`actual_focus_minutes`、`link_logic`、`seat_available` 均留空。 `progress_rows` 可单批读取。批次参数对应同名 JSON。代码中预置的其他批次仅在相应文件存在时可用。

## 复核和单独更新

默认仅使用标准库读本地事实。公开来源的结构和日期可能变化。在线复核是可选步骤，须先审阅站点当日条款、robots 与用途授权，使用本地 Playwright 和 Chrome。可设置 `CHROME_PATH`。不访问账号、受限教室、内部接口或原始教学资料，不读取师生身份或逐班注册人数。原网页和教学材料的权利仍属原权利人。仅保留短事实和核查链接。按顺序单次展开，每次等至少五秒，若受限或结构不同则停下待核。始终使用空的新目录，禁止覆盖发布文件。

```text
python -m university.policies.usc_dialogs --batch cs
node university/policies/usc_detail_source.cjs tmp/policies/recheck-cs CSCI
python -m university.policies.usc_dialogs --batch cs --capture tmp/policies/recheck-cs --output tmp/policies/recheck-cs.json
python -m pytest university/policies/test_usc_dialogs.py -q
```

如需要重新核对第二批，用程序参数 `ENGR MATH EE` 和批次 `core`。写作课用 `WRIT` 和批次 `writing`。每个批次要求原目录全部核对且班号顺序一致。找不到日期字段、发现不在白名单中的数据或少一个班号均不发布。
