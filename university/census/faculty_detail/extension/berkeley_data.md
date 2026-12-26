# Berkeley DATA · 共享实验登记与上课时刻分离

本批按校方 2026 春、秋讲课页和 Associated Sections 双向关系核对。取回的聚合人数仅代表网页截面。相同登记号出现在两门讲课的面板时只计一次。

|课程|001 到场，登记 / 上限|002 在线，登记 / 上限|共享实验登记，登记 / 上限|讲课人数之和 − 共享实验人数|
|---|---:|---:|---:|---:|
|春 DATA C8|[588 / 600](https://classes.berkeley.edu/content/2026-spring-data-c8-001-lec-001)|[820 / 900](https://classes.berkeley.edu/content/2026-spring-data-c8-002-lec-002)|[1,408 / 1,500](https://classes.berkeley.edu/content/2026-spring-data-c8-999l-lab-999l)|0|
|秋 DATA C8|[651 / 600](https://classes.berkeley.edu/content/2026-fall-data-c8-001-lec-001)|[792 / 750](https://classes.berkeley.edu/content/2026-fall-data-c8-002-lec-002)|[1,443 / 1,400](https://classes.berkeley.edu/content/2026-fall-data-c8-999l-lab-999l)|0|
|秋 DATA C88C|[452 / 400](https://classes.berkeley.edu/content/2026-fall-data-c88c-001-lec-001)|[120 / 100](https://classes.berkeley.edu/content/2026-fall-data-c88c-002-lec-002)|[572 / 500](https://classes.berkeley.edu/content/2026-fall-data-c88c-999l-lab-999l)|0|

秋 C8 两个讲课上限合计 1,350，比 999L 低 50。两讲课剩余分别是 −51、−42，999L 剩余 −43。002 仍显示一个需许可的预留位。秋 C88C 两讲课和实验登记均超过网页上限。保留所有原数，不能把网页上限看成历史物理房间容量或当前可注册人数。秋 C8 的 Also offered as 链接还指向 [STAT C8](https://classes.berkeley.edu/content/2026-fall-stat-c8-001-lec-001) 讲课 20818 及其关联实验 20819。两者均为零登记及零上限，不产生额外供给，未判断是否正式取消。

## 注册限制与排课含义

* 春 C8 线下 001 的初始席位保留给在校第 1–2 学期的新一年级学生。秋 C8 初始保留给当秋新入学者，不能直接等同于一年级，无法由这些条件推出实际登记者的年级。两期的 002 均允许按时在线或观看录播，首周不能在 001 通常时段进场。两个模式均保留标称上课时段，C8 仍禁止时间冲突。
* 秋 C88C 允许注册时的时间冲突。对 CS、EECS、ECE 专业或计划修计算机高阶课的人，校方建议优先选 CS 61A。这个建议不作为专业硬禁令。网页说明注册已关闭，参加了 CS 61A 第一次期中的学生可能例外，不能凭该条件认定可入班。
* 三组均要求先登记共同的 999 实验，再另行选择到场的小班实验。春 C8 的小班时长两小时，秋 C8 本次没从同一字段确认时长。两期 C8 可能在周三中午起、周四或周五上午。秋 C88C 列周二至周五。无真实小班名单、分时容量、上课时段及实际到场数。999L 作为登记标记保留，禁止作为已排妥的时段或课堂房间。

## 接口

`registration_options()` 产生 6 个讲课模式。每个仅引用一次同一组的实验登记号。字段 `actual_lab`、`effective_capacity`、`eligible` 均留空，`schedule_complete` 为假。星期 MTWRFSU，时刻为从本地午夜起算的分钟。日期仅代表班次页面列示范围，包含复习周。期末按常规、替代考试的顺序记录，秋季仅保留公布的考试周星期。替代考试另需符合指定条件。

`review(lecture_number, ...)` 按春秋、公示初始批次条件、到场与在线、专业建议检查。没有命中阻断条件不能视为获准。专业和年级输入只用于审阅假设情景。`progress_rows()` 按课程及学期返回三条参考记录。

`facts` 和 `sources` 各 20 项，公开讲课和实验页各有对应关联面板，STAT C8 只查讲课与其面板。网页原始摘要、选取字段摘要和日期分别保存。联网重读需 BeautifulSoup，校方更改网页时应区分注册事实变动与模板差异。

```
python -B -m university.census.faculty_detail.extension.berkeley_data check
python -B -m university.census.faculty_detail.extension.berkeley_data replay
python -B -m pytest university/census/faculty_detail/extension/test_berkeley_data.py -q
```
