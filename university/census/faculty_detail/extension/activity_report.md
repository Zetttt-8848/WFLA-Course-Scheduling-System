# 教学工作量与共选分母汇编

```
python -B -m university.census.faculty_detail.extension.activity_report --check
python -B -m university.census.faculty_detail.extension.activity_report
python -B -m pytest university/census/faculty_detail/extension/test_activity_report.py -q
```

默认生成 `output/research/census_activity.xlsx`，可用 `--output` 指定路径。`as_sheets()` 离线返回同样的列和行，按工作表名索引。生成前按七批校验器逐一核对源数据、摘要及选取字段。22 张筛选表含 1,011 行数据和核对项，另有 12 行说明、43 条来源记录。多个记录可对应同一原件的不同页，来源记录数不等于独立文献数。

|工作表范围|使用方法|
|---|---|
|[MIT](mit_ocw.md)|学生选课人数保留确数和区间。课堂、组件及分班有交叉，同一课号的课内周分钟只在课堂表累计一次。|
|[UNC 年度工作量](unc_activity.md)、[本科指导](unc_supervision.md)|计划按表号筛选。教学量和指导按分项、汇总及单位路径筛选。不要把上下级相加。核对表的 workplans 是人数，其余跨表差一般为百分点。|
|[Northwestern](northwestern.md)|跨院按开课行与归属列选。经济系人次与开设数按学季、课号汇总，学季总值每行重复展示，不能逐行求和。|
|[Cornell](cornell_cohort.md)|选择一种人数范围。组合统计为匿名对数及推算界，不提供可识别课号或个人。2020 秋三个分母的课程数据重叠。|
|[Brown](brown_overlap.md)|按课程核对毕业专业变量。保留分母不一致，未推断共同学生数。|
|[UC Irvine](irvine_ease.md)|项目分组按学季检索，项目合计、上限及额外选课数是同一学季重复显示的值。历史样本不可移植为当前分组人数。|

日期均为来源查阅日 UTC 或原文所指学期。除注明为原文百分数的列外，不重新归一。工作簿保留确定的零值。原表横线、未报告、缺少佐证和不适用的值留空，具体原因见说明与各批文档。测试重新读取全部单元、冻结位置、筛选范围和超链接。
