# Berkeley 经济学本科 2026–27 两条路径

[结构化口径与来源](berkeley_econ_paths.json)把入专业、完成专业与示例课程序列分开。按校方两份 2026 年 4 月手册、两个申请页面、[政策](https://econ.berkeley.edu/undergraduate/admissions/policies)、[核心课指南](https://econ.berkeley.edu/undergraduate/program/choosing-your-econ-core-courses)与[专业要求](https://econ.berkeley.edu/undergrad/current/major-requirements)核对。每个来源附地址、读取日、文件与选值摘要。网页规则只取指定字段。未保存申请材料或任何个人信息。

## 按入学途径

|条件|[新生](https://econ.berkeley.edu/undergraduate/admissions/first-years)|[转学](https://econ.berkeley.edu/undergraduate/admissions/transfer)|
|---|---|---|
|申请前置|六门，含三个核心组中的两组|五门，含其中一组|
|申请时间|第五学期与达到 80 个高中后单位之前两种窗口取较晚者。示例在第四学期申请|2026 年政策要求进校第一学期申请。校方所述按申请专业直接入读变化始于 2027 秋|
|入学时准备|[新生手册第 1 页](https://econ.berkeley.edu/sites/default/files/2026-04/26-27%20Freshman%20Student%20Advising%20Handout.pdf#page=1)列出微积分两个学期的示例|[转学手册第 1 页](https://econ.berkeley.edu/sites/default/files/2026-04/26-27%20Transfer%20Student%20Advising%20Handout.pdf#page=1)建议事先完成全年微积分与相当于 ECON 1 的导论|
|联选样例|第三学期统计与微观或宏观，第四学期再选一个核心组|[第 2 页](https://econ.berkeley.edu/sites/default/files/2026-04/26-27%20Transfer%20Student%20Advising%20Handout.pdf#page=2)第一学期统计与微观或宏观，第二学期微观或宏观加计量，第三与第四学期分别三门与两门高阶选修|

各组的具体替代课号见 `pathways()`。每组有多种选择。首次注册、学期序号和自然学期三者不能互相推算。统计组把 STAT C140 与 DATA C140 作为查询标签，不能重复计划。录取表用 STAT 131A，学位网页写作 STAT C131A，示例中还有 STAT 140 简写。保留三个来源的拼法，不自动认定互认、合班或实际开设。[转学说明](https://econ.berkeley.edu/undergraduate/admissions/transfer)对 STAT 88 明示 C8 先修或同修，保留原标识，未推广到全部统计课。

两条路径都要求在本校完成至少一门数学或统计前置、申请所需核心，并满足本校各前置至少 C 等条件。政策对受疫情影响的旧学期、重修、考试或转学等值另有规定。仅提取部分规则，不作入专业审批。ECON 101A 的 MATH 53 要求见手册。指南列出的数学准备与建议顺序也单独保存，不能据此断言选课系统会阻止登记。

## 专业内外与公开登记

- 完成经济学专业均需三组核心和五门高阶选修。双专业或同时攻读学位最多重叠两门高阶课，另有最多两门专业外高阶课的限制，含 UGBA 101B 和校外转入等。官方经济学交叉列课在系内计。不得把这两个上限合为一个上限。
- 2026 年 10 月 28 日更新的清单含 60 个系内条目与 26 组系外条目，排除停用清单。ECON 128 标明 2027 春才开始，未列为秋季班次。11 个系内条目有其他列名。别名只用作课程规则，不产生额外座位。部分互斥学分和先后限制逐项存入 `degree`。
- `course_rows()` 与[2026 秋正式登记选值](berkeley_econ_current.md)按精确课号连接 27 个讲授，分别有 2 门导论 930 人次、6 门核心 1,892 人次、18 门清单选修 2,476 人次。ECON C3 的 133 人次未在这些组中匹配，仍保留。该分组衡量课程层面的登记，不辨识选课者专业、年级、真实同选、是否通过或能否计入个人学分。未把讨论班重复计入。

```powershell
python -B -m university.census.faculty_detail.extension.berkeley_econ_paths check
python -B -m university.census.faculty_detail.extension.berkeley_econ_paths replay
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_berkeley_econ_paths.py
```

离线检验使用标准库。重读七个校方来源另需 BeautifulSoup 和 PyMuPDF。
