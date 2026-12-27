# Georgetown 主校区的关联课及经济学助教分母

## 课程关联

[注册处联选说明](https://registrar.georgetown.edu/registration/registration-resources/linked-classes/)没有标明学期。[课号规则](https://registrar.georgetown.edu/course-renumbering-project/course-numbering-system/)下，本次只取 1000–3999 段，公开名单 55 个中保留 38 个，排除 17 个。与[已核对的 2026–27 目录](../../../catalogs/pathways/georgetown/README.md)按完整课号做精确匹配。仅将连字符规范为空格，不按课程名称猜测。

|核对项|结果|
|---|---:|
|保留课号中在目录有引用|33 / 38|
|学位页中有至少一条引用|69 / 76|
|页与课号的不同组合|348|
|匹配课程表格单元的组合|106|
|只有页面文本引用的组合|242|
|落在学位或校区有原始矛盾页面的组合|11|
|学位页缺唯一专业 ID 的组合|44|
|消除多个学位页引用同表后，不同表、行和课号的组合|103|
|表内同时出现 ECON 1001、1002 的页面|9|

一条引用可能是共用通识要求、备选、抵扣、排除或先修。11 和 44 两项是分别核对的标识，不能另加到总量。索引 `course_rows()` 每个联选课号一行，含全部 `catalog_refs` 及其 `cells`、`context`，保留学位页来源 URL、表与行坐标、学位和校区冲突及未匹配专业 ID。原表中某格包含多个课号时，`cell_credit` 只代表原格，不能赋给每门课。38 个课号都不带假设性年级和人数，五个无引用的课号保留。未进入需要登录的 MyAccess，未取得当期讲授和附班的 CRN 对。

## 注册、候补与容量

- 关联班须一次登记两个五位 CRN。退选时一并退，有空位才可申请换班。无成绩的附班不会出现在成绩单或 MyDegree，仅靠这些记录会漏掉时段。
- 校方仅给非讲授讨论或习题班设置候补。候补成功保障对应讲授班席位。说明写明讨论或习题班总席位等于讲授总席位。此规则未直接推广为全校所有实验课的容量等式。
- `paired_capacity(lectures, groups)` 只适用于一个同课程、同学期的完整讨论或习题班集合，各子班都已确认仅对应一个主班。传入两个字典，键为互异的五位字符串，前者的值为讲授席位，后者的值为一对主班号和该子班席位。未匹配、未定容量和不能确认唯一父班时不可用。分主班取两侧容量较小者再求和，得到忽略时刻、资格、师资等因素的理想配对数。总量相等也可能有分配不匹配。测试使用纯合成 6+4 和 4+6 的固定分区，十个总席位中最多配成八对，未宣称 Georgetown 存在该问题。

## 经济学原理与担任助教的学生

[经济学 AB 要求](https://econ.georgetown.edu/major/)列出微观 ECON 1001 与宏观 1002，两门原理可由组合 1003 替代，组合路线须另外补一门选修。已修任一门或有该门 AP、IB 抵学分则不可走组合路线。故同时在目录表里出现 1001 和 1002 不能证明同一学期同时修读，亦不保证这两门都产生注册请求。

[经济系招聘页](https://econ.georgetown.edu/application-for-a-ta-position/)直读正文指向 **2027 春**，早期检索摘要仍为 2026 秋。使用 2026-12-26 重读时的正文。原文将微观与宏观原理合在一起统计，通常学期聘 15–20 名本科助教，每人预计每周 6–8 小时，含讨论或习题、批改和答疑。没有逐门人数、当前实际人数或逐人工作量。不得把区间重复分配给两门课，或再套用到组合 1003。申请学期不等于历史均值的测量学期。

`progress_rows()` 仅提供目录与一般性助教两行参考。在线重读三份校方 HTML 需要 BeautifulSoup，目录交叉用离线已冻结的数据。任一原表变更触发核对。

```powershell
python -B -m university.census.faculty_detail.extension.hoya_links check
python -B -m university.census.faculty_detail.extension.hoya_links replay
python -B -m pytest -p no:cacheprovider -q university/census/faculty_detail/extension/test_hoya_links.py
```
