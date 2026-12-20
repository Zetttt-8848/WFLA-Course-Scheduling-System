# UCLA 校级入学途径与工资全时当量

本批只使用 Academic Planning and Budget 的两个公开仪表板，均保留全校默认范围。没有进入内部仪表板，也不报告院系或个人记录。原始数据的 URL、访问日期、字节数、文件和筛选结果 SHA-256 均记录于 `ucla_profile.json` 的 `sources`。

## 秋季第三周人数

[APB Enrollment](https://apb.ucla.edu/campus-statistics/enrollment) 取自校内学生系统。按 PDF 页内行列坐标、年份和学期读取 2019 至 2026 年秋季数据。每季的 13 个原始数字含全校合计，另有四组的总数、新入及继续在读或返校数。`facts.enrollment` 保存 8 × 13 个观察值。校验每组三项及四组与全校总数。

- 2026 秋本科 33,764 人。Freshman 路线有 25,252 人，其中新入 6,834、其余 18,418。Transfer 路线 8,512 人，其中新入 4,077、其余 4,435。不能用前一组代表一年级。
- 研究生 13,302 人，实习和住院人员 1,459 人，四组共 48,525 人。全校人数不能作本科选课分母。
- `differences.apb_minus_ucop` 与 `uc.json` 的 UC 系统汇总对照。2024、2025 秋本科分别少 4 和 1 人，含实习住院人员总数分别少 9 和 4 人，差异原因待核。`apb_minus_cds` 与 `cds.json` 对照，2025 秋本科人数相等，全体较 CDS 多 1,580 人，排除实习住院人员后总数相同。仅为数值核对，不推断群体完全相同。

## 十月工资全时当量

[APB Workforce](https://apb.ucla.edu/campus-statistics/workforce) 默认展示 FTE。CSV 只提取 Academic - Non-Student 部分，按 PDF 数表逐年逐类验证显示值。2022 至 2026 年 5 × 8 格，`facts.workforce` 以十进制字符串保存原始精度，`printed` 保存对应整数显示。CSV 的 All 对应非学生学术岗位小计，含博士后和医学实习住院等七类，不能作为教师总数。七类和减小计独立保存到小数点后九位。最大绝对差为 0.000000001 FTE。PDF 各项分别取整，因此从原数核对小计。

2026 年 10 月阶梯职系与同类教师、临床教师、其他教师及讲师各约为 1,899.94、1,980.19、563.04、446.63 FTE。[校方方法说明](https://apb.ucla.edu/file/7a4cbcc2-131f-4477-a8cf-3cc2cb3ecd90)按聘任比例分摊，个人跨聘合计上限 1。自 2026 年 10 月由工资所属期改为会计入账期，前后年度直接同比会混入口径变化。工资 FTE 不等于人员数或授课量，不与 UCOP 的其他职系划分或 CDS 授课人员相加。没有师生选课、教师可用性或实际课时信息。

## 复核

```sh
python -m university.census.faculty_detail.extension.ucla_profile check
python -m university.census.faculty_detail.extension.ucla_profile replay
python -m pytest university/census/faculty_detail/extension/test_ucla_profile.py
```

离线检查读取已存校级数字与两个历史对照表。在线重读需 PyMuPDF。校方动态导出 PDF 页码、排序、年份或筛选变化时按失败处理，重新检查口径后另存新版本。
