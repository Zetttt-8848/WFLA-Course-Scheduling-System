# 三校在读和师资分布

[margins.json](margins.json) 收录 27 张表、1,426 个有值单元和 834 个空白或未分列单元。每项以 source_keys 关联[来源索引](margin_sources.json)。排课仿真可在总体、对象、期别一致时比较相关分项。任何一个原表都不能给出个人请求、教师课时或可同时实现的学生与教师联合分布。

- 每个表有 school_id、term、measure、scope、dimensions、columns 和 rows。每行数组与列名一一对应。空格保留 null，并由 coverage.unavailable 标注行列。未列出的专业、年级或职级不补零。total、All 与小计用于核对，不能与其分项叠加。
- usable_as_observed_margin 仅表示可以在原有范围内核对已见分项。它不保证目录完整、个人资格成立或合成需求有效。值为 false 的表整体暂停用于校准。
- 学生数值按校方统计。各校注册处主专业、第二专业、专业登记、学校合计和入学身份分开。人员表保留原校分类和期别，不用组织归属推定实际任教班次或职级工时。

## MIT

主专业、第二专业和合并表的历史链接、HTML 第一表哈希及联合项目处理见[注册处统计说明](README.md)和 [mit_enrollment.json](mit_enrollment.json)。每个专业代码附原表行号、院系及重复列示位置。年度各列中的破折号没有补成零。@first_year 是仅有合计的一年级，@undesignated_sophomores 是未定专业的二年级。二者均放在独立行，没有分摊给任何专业。

|秋季|去重后主专业明细|一年级|未定二年级|独立本科|第二专业登记|校方总登记|总登记减独立本科|
|---|---:|---:|---:|---:|---:|---:|---:|
|2024|3,427|1,099|9|4,535|379|4,914|379|
|2025|3,396|1,155|10|4,561|400|4,961|400|
|2026|3,329|1,131|6|4,466|379|4,845|379|

函数 mit_balance(2026) 同时保留各类明细之和、重复行被排除的登记数、按年级的原表总数与可见专业分项之差。该年合办项目重复列示的主、第二专业分别为 279 和 24 次登记。第二专业 379 比独立本科总数少 4,087，代表两个统计量的算术差。全体第二专业登记与第一专业的逐人对应关系未知。第二专业表仅给二至四年级，2026 秋二年级合计未列数值，整列仍为 null。

[MIT Facts，2025 年 10 月](https://facts.mit.edu/employees/faculty/) 披露学院教授人数。七行直接相加 1,246，Computing 的 159 位都与其他学院共享。与 Engineering 共享 146、Humanities 等 7、Science 3、Architecture and Planning 2、Management 1。扣除共享后有 1,087 位，与教授、副教授、助理教授三行之和相符。更宽的 Instructional Staff 2,118 另含讲师及其他教学岗位。该页为人工核读，未锁定源文件，不能用 2025 年人数代表 2026 秋可用工时。

## Illinois Urbana-Champaign

[Siebel 学院](https://siebelschool.illinois.edu/about/facts-and-rankings)只读取两张本科在读表中 2024 至 2026 秋的列。CS 与 CS+X 共有 17 行，X+DS 共有 7 行。没有使用相邻的毕业、授予学位或研究生表。没有专业与年级的联合统计，也没有可用于去重的跨项目登记关系。

|秋季|CS 与 CS+X 可见合计|X+DS 可见合计|X+DS 原表总数|差额|
|---|---:|---:|---:|---:|
|2024|2,716|743|743|0|
|2025|2,535|1,089|1,089|0|
|2026|2,528|1,253|1,287|34|

2024 年的 X+DS 仍有两处破折号。2026 年差额 34 不分摊到现有专业，也不虚构一个专业。该表暂停用于校准。

[DAIR Employee](https://dair.illinois.edu/access-data/employee/) 公共视图按三个财政年度和 Home Department 筛选。按 Rank/Classification 对照同一部门原表的 Faculty 分类，所有七个样本部门和全校的三年统计均通过。另按 College/Administrative Unit 分组核对全校人数。Graduate Assistants 可能包括其他助理，不当作教学助理。

|Home Department|FY 2024–25|FY 2025–26|FY 2026–27|
|---|---:|---:|---:|
|Siebel School of Computing and Data Science|137|145|149|
|Mathematics|101|105|94|
|Economics|37|40|40|
|Electrical and Computer Engineering|132|124|115|
|Physics|104|106|89|
|Statistics|40|40|41|
|Chemistry|97|97|87|
|全校单独读取|3,914|3,986|3,897|

这些是原表 Faculty 人数。该分组包含 Postdoc，2026–27 财年 Siebel 149 人内含 8 位。该财年仍在进行。不能把院系列和财年原表合计转换成特定专业本科教师人数。职级未列时保留空白。

## Cornell

[Student enrollment](https://irp.cornell.edu/university-factbook/student-enrollment) 与 [Quick Facts](https://irp.cornell.edu/university-factbook) 均为 2026 秋。Ithaca 含 Cornell Tech，排除 Weill Cornell Medicine 和 in absentia。16,073 名本科生按首次入学 3,647、转入 580、续读 11,676、特殊非学位 170 核对。校内 15,756 和离开 Ithaca 学习 317 为另一种切分，不把入学类别当成年级。当前没有两表间的交叉关系。

[Faculty and staff](https://irp.cornell.edu/university-factbook/employees) 以 2026 年 11 月 1 日为截点。按 tenure 或主要学术任命归入学院。Professorial Faculty 1,690，RTE Faculty 1,284，合计 2,974。后者含研究、教学或推广类。排除 Weill Cornell Medicine、非常任访问类等原表明确排除的岗位。用公共 CSV 和 PDF 对照职级、聘任类别，全职与兼职另列。公共默认的学院明细同时含一般员工，不能据此分配各系教师。

## 复现与核查

标准库校验重算 MIT 统计，核对数据与索引的摘要。workbook 另需 openpyxl，默认输出 output/research/margins.xlsx。统一进度记录由本模块的 progress_rows() 独立生成。

~~~sh
python -B -m university.census.margins check
python -B -m unittest university.census.test_margins
python -B -m university.census.margins workbook
~~~

复抓 Illinois 和 Cornell 需 PyMuPDF 1.28.2。重放 22 个原件，缓存约 0.76 MB。Cornell 三个 Tableau PDF 生成时原始字节会变，同时锁定逐页排序文字规范化后的摘要。若连规范化文字也变化，程序停止。另有 MIT 注册处 9 页沿用独立重取命令，MIT Facts 需人工复核。动态网页改版或学期滚动后不要直接替换摘要。

~~~sh
python -B -m university.census.margins replay --cache tmp/census/margins
python -B -m university.census.mit
~~~
