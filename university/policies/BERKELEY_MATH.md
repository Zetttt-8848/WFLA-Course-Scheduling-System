# Berkeley 数学系秋季开课与教室核对

2026-12-26 复核[数学系当季公开表](https://math.berkeley.edu/courses/course-offerings/fall-2026)。按课号、班别、组件、课号链接、星期、钟点、地点和 CCN 选取字段，去除人员、课程名称和说明。[本地事实](berkeley-math.json)保留原响应 SHA-256、UTC 检索时刻。两次读取的摘要和逐行投影相同。程序可从获准的本地 HTML 比对，无网络请求。

- `sections()` 对应院表全部 76 条 CCN，51 个课号，67 个 LEC、6 个 GRP、2 个 SEM 和 1 个 LAB。每行 `row` 从 1 计。104 第十班的原班别为 `10`，未改作 `010`。185 普通班由 002 起，未补 001。所有时刻保留公开的 :29、:59 结尾。院表未列出全部讨论班。
- 依据[校方课程编号说明](https://graduate.catalog.berkeley.edu/policies/units-courses)，18 条属本科低阶编号，39 条本科高阶，19 条研究生编号。H 是荣誉课标志，C 标示交叉列名。保留 H104、H113、H185、C218A 的完整代码。这些字段不能确定选课者的年级、准入资格或合班容量。
- `indexed()` 另核对 12 条 Class Search 的公开历史索引。按班号、课程、班别、组件、星期、起止与地点逐项相符后保留历史上限、候补上限、学分和部分预留类别信号。各行 `source` 指向相应校方页面。搜索引擎标示约 5 个月前索引，未读取登录后状态。`none` 仅指该索引标注无预留。类别示例不推出原始配额、开放余量或保证入班。
- 这 12 个讲课班历史限额相加 4,112，不能读成学生数。表列 8 月 26 日至 12 月 11 日，去除复习周和教学假日后共 456 个候选上课日次。其他 64 个 CCN 起止日、课次都留空。未对未取得限额的班级使用室容填补。

## 注册条件与容量

[数学系登记规则](https://math.berkeley.edu/courses/enrollment)列出 3、10A、10B、16A、16B、51、52、53、54、55、56、110、113 须登记讲授和对应讨论之一。秋表 15 个主班命中，未将 H113 当作 113。讲授及所选讨论均有位才可能从候补转正。同课已有一班的登记会妨碍另一讲授班的候补转正。时间冲突包括考试，系里不批冲突豁免。自动候补还受登记冻结和 20.5 学分上限影响。换至已满的讨论可能使整门课进入候补。

同页把 104、110、113、128A、185 列为第一阶段核心课预留范围，涉及数学、应用数学、指定转学与部分工程项目。高阶选修另有专业预留，荣誉、研讨、定向活动以及具体预留组须逐班再核。研究生课虽允许本科申请，要求学术状态良好、课程成绩及审批等条件。一般路径要求 104、110、113、185 中至少两门，一门不低于 B、另一门不低于 A。存在个案审查，保留未知。政策网页未标确切学期。

`rooms()` 对 38 个房间沿用 [EECS 的多来源房间核查](BERKELEY_SPACE.md)，并在同版 [ODAC 目录](https://odac.berkeley.edu/wayfinding/campus-buildings)查找其他房间。[数学系 Evans 设备表](https://math.berkeley.edu/resources/rooms)另核 732、736、740、891、939。房间 732 容量 27，椅子 28，736 容量 30，椅子 31。按容量列保留名义值。校方要求另查预约。

35 间、73 个 CCN 有可采用的名义容量。Wheeler 102、204 的标准容量高于标示上限，隔离，Gateway B1026 缺上限。`concurrent()` 在上述数学课之间、数学与 [EECS 的 775 个班号](BERKELEY.md)之间按房间原名、共同星期和时段交集核对，检出 0 个重叠对。它没有核对缺项、教师、其他院系或实际占用，不能推断教室空闲或全校无冲突。

```powershell
python -B -m university.policies.berkeley_math
python -B -m pytest -q university/policies/test_berkeley_math.py
# 仅在取得获准的原 HTML 后运行，需 Beautiful Soup 4
python -B -m university.policies.berkeley_math --html tmp/math-offerings.html
```
