# Boston University 工程学院本科专业与年转入转出

[UPO AY 2020–21 年报](https://www.bu.edu/eng/files/2022/09/2020-21-UPO-Annual-Report-WEB.pdf#page=11)给出 2011–12 至 2020–21。PDF 第 11–17 页对应印刷第 8–14 页。留存的是汇总数、选取校验和及来源，代码仅在内存读取官方 PDF。年报没有逐人课表或转入学生修课名单。

- `rows("2020-21")` 返回图 3.1–3.5 的 Fall Mid-Semester I **本科人数**。专业顺序为生医 538、计算机工程 343、电气 129、机械 542、未定 73，合计 1,625。ECE 472 是两专业小计，只作控制。图 3.3 文本层先列电气再列计算机，以两年正文数字核向。2011–12 图 3.4 另有 20 及 10 两项，合为旧航空及制造两个项目 30 人，不按专业猜分。自 2012–13 只列机械。本组 51 个非合计格逐年复核，未定者单列。
- `movement(year)` 提供表 2.2、2.3 与图 2.4、2.5、2.7 的**学年**流量。外校进入、BU 内 SEP 及其他转院分别保留。图未印出的 SEP 保持空，表有明示零。离开 BU 的 withdrawals 包括转学和学业原因等，与在 BU 内转离工程学院分列。十年逐年校验进、出、净值。2020–21 转入 89（外校 59、校内 30），转出或离校 80（校内 61、离校 19），净 +9。流量跨秋春，不从秋季在册数中重复增减。EK 103、125、210、301、307 是校方提到的低年级容量规划例，实际课程需求、分学期和落位均未知。
- **2019–20 来源冲突。** 表 2.2 列外校 64、校内其他 86，图 2.4 对应系列标签次序相反。两者总数均 150。`in_table` 与 `in_chart` 分存，`in_agreed` 两格空，避免拿不确定的来源细分校准。该学年校内转入合计仍未知。
- `endpoints()` 是图 3.6 的 2021 届新生 408 与高年级毕业班 453 两个分母及整百分点，毕业班未定项没标数。两个阶段人数不同，不倒推个人改专业路径或精确人数。专业边缘、跨院流量、阶段分布三者不可相乘补出交叉表，更不应外推到当代全校。

运行离线复核和小测时无需联网，`replay` 另需 PyMuPDF 和官网可达。只有发布的相同选定统计才通过。独立进度接口为 `progress_rows()`。

```powershell
python -B -m university.census.faculty_detail.extension.bu_engineering check
python -B -m university.census.faculty_detail.extension.bu_engineering replay
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_bu_engineering.py
```
