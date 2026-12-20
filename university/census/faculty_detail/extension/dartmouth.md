# Dartmouth 的教师归属、年级与声明专业

[学院 2025 Fact Card](https://www.dartmouth.edu/oir/data-reporting/factbook/fall_2025_factcard.pdf)和[公开注册统计](https://www.dartmouth.edu/oir/data-reporting/factbook/enrollment.html)提供三种分母。每个原始选项和 PDF 链接见 `dartmouth.json` 的 `sources`。校内多个季度的人次不可直接替换秋季人数。

## 各学院教师

`facts.card.faculty` 的列次序是 tenure、tenure track、non-tenure-track、合计，单位为人数。2025 版数据卡未在该栏单独列出普查日。按各学院图形位置读取，核对每栏图例百分比，再对照校级图。

| 学院 | 长聘 | 长聘轨道 | 非长聘轨道 | 合计 |
|---|---:|---:|---:|---:|
| Arts & Sciences | 337 | 107 | 222 | 666 |
| Guarini | — | — | — | 9 |
| Geisel | 63 | 42 | 91 | 196 |
| Thayer | 36 | 19 | 40 | 95 |
| Tuck | 40 | 15 | 30 | 85 |
| 校级 | 476 | 183 | 392 | 1,051 |

Guarini 图只有合计和 100% 非长聘轨道，未另印三个数字。原表三个空格均存空值，只有跨院校验时将 9 计入非长聘轨道。Guarini 长聘和长聘轨道归入 Arts & Sciences。Geisel 排除校外工资单人员。这里没有课程指派或教师授课时数，不可据此推测本科可用师资。

## 两个独立的注册分布

`facts.classes.levels` 取 Fall Summary 的 2017–26 本科年级表。五行分别加总核对每年总人数。2025 秋与数据卡 4,653 人相同。2026 秋为 1,186、1,197、848、1,162、420 人，合计 4,813 人，与上方按学院汇总的本科列相同。最后一组明确保留五年级及以上。前四组不限定入学后已过的实际年数。

`facts[分部].departments[单位].fields[专业]` 依次保存 2020–26 秋声明专业的原始数字。公开 Tableau 的全校 PDF 有页面截断，所以对 Trends: UG Majors 的 Academic Division 逐项取数，保留所有部门和专业。按年份标题、单位与专业列、部门小计、分部合计、筛选总计读取整表。缺少任一控制行即停止。4 分部下有 44 条部门归属行、63 条专业行，441 格中 394 格有观察值，另 47 格在源表未印出数值，以 null 保留。每层核对只加有数值的分项，全空时总计仍应为空。专业名称原样保留，包括原表的缩写与星号。这里的 63 个标签覆盖七年，2026 秋有数值的只有 53 项。

- 2025 秋四分部之和 2,297，与数据卡按主专业确定分部的总数、四个占比一致。数据卡另列的五项专业明确按多专业重复计算。五项与表内同名行之差全为 0。不能单凭数值相同判断整个表中学生是否去重。
- 2026 秋的四分部合计分别为 259、292、939、884，共 2,374，与年级合计相差 −2,439。差额保留在 `controls`，不可直接解释成未申报人数。Bachelor of Engineering 另表 72 人与同表总数核对，未和工程科学专业相加。
- 这两张公开表不包含年级与专业的交叉，也没有个人的共同选课。应用时需要合成联合分布并标识假设，不能将这份资料列为全校排课通过证据。

## 复核

```sh
python -m university.census.faculty_detail.extension.dartmouth check
python -m university.census.faculty_detail.extension.dartmouth replay
python -m pytest university/census/faculty_detail/extension/test_dartmouth.py
```

本地核验不联网。在线核验需 PyMuPDF，重读 6 个校方来源。公开仪表板重新导出通常改变原始文件哈希，逐表所选数值哈希需一致。
