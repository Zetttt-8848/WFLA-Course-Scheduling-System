# UC San Diego · 2026 秋季本科数学课表

[数学系 10 月 21 日修订表](https://math.ucsd.edu/sites/math.ucsd.edu/files/uploads/students/undergraduate/schedule-of-classes/FA26-MATH-Undergrad-Courses-10-21-26.pdf)共 13 页。2026-12-26 核对公开检索中的 PDF 文本及分页面表格索引。院系表题明确为本科课程，没有用课号猜年级。索引显示约上月抓取，实际版本以表头为准。未能建立直连站点规则页面的 TLS 连接，未更改安全设置。不发布整表、姓名、课程说明或原文。公开[汇总与校验值](torrey-math.json)、本地工具及检查方法。仅研究这个版本，不推断它是最终开班结果。

## 对齐结果

| 对象 | 记录 |
|---|---:|
| 课号 / 按课号和 Display Code 首段分组 | 45 / 80 |
| 含 Display Code 的组件 | 422 |
| LE / DI / SE / LA / IT | 76 / 340 / 3 / 2 / 1 |
| 有唯一八位数字 ID / 有周时刻 | 420 / 419 |
| 未标增撤 / 新增 / 取消 | 380 / 27 / 15 |
| 有时间、地点、ID 且未标取消 | 401 |
| 其中有楼室 / 远程 RCLAS | 389 / 12 |
| 同一版中另列 MI 日期 / 扣除撤班后 | 52 / 50 |

逐页先核数字 ID、完整 Display Code、星期和上午下午，再以分页面表格对齐从文本层脱离的短代码、楼室和增撤。保留前导零，星期四写 R。MI 单列在对应讲课组，不重复每周加课。MI 仅记录具体日期和时钟，场地仍待定。常规周时刻按[校历](https://blink.ucsd.edu/instructors/resources/academic/calendars/2026.htm)从 9 月 24 日至 12 月 4 日投影，扣除 11 月 11、26、27 日。候选教学日期不能证明某次课实际举行。

- 第 2 页 010A 的 004 组取消、005 新增。同一时刻换了讲课地点和登记号，整组各有 7 个组件，另各 2 项 MI。无自动换班依据。第 3 页 010B 的 003-007-DI 与 003-008-DI 有周时刻但未列数字 ID。保留空值并隔离。
- 第 6、9、10、12 页分别标记 2、1、1、4 个单独取消的 DI。第 10 页 152 讲课时刻已列但室号待定，讨论时间 TBA。第 13 页 189 实验与 197 的 IT 也没有可用周时刻。空时刻不能直接解释为异步。
- [TSS 选课说明](https://students.ucsd.edu/my-tritonlink/tools/tool-help/booking.html)说明有必选联动的课程按实际 event package 选课。静态表没有这些登记关联。`options` 只是便于复核的同课同前缀组合，取一个主要组件和每个出现的其他类型各一项，不补全缺失班号。333 个候选中 324 个已知常规时刻不重叠，9 个待核。未检查 MI 与其他课、教师、占用、个别许可或配额，不能将 324 称为正式可选组合数。

## 名义室容与占用异常

[注册教室属性表](https://facilities.ucsd.edu/NA/ClassroomAttributes/Default.htm?view=ClassroomAttributes)见先前 `offerings.rooms("ucsd.edu")` 的 139 间。参照[数学系教师的教室索引](https://mathweb.ucsd.edu/~gptesler/assigningseats.html)和[Mandeville 旧版楼名对照](https://philosophy.ucsd.edu/_files/courses/17spring/phil108sp17.pdf#page=1)。按楼室标签匹配，另为 CTL 0125、MOS 0113/0114、PODEM 133、MANDE B-104/B-202 明列拼写差别。401 个组件中 299 个对应 54 个有名义容量的房间，其中 24 处调整过房号写法。其余未使用同楼平均值或往年限额代填。LEDDN AUD 未并入其他空间。室容不能作为学期班额。

[数学系场地说明](https://math.ucsd.edu/rooms)另涵盖 84 项对应的教学空间。APM 6414 的 30 项遇到该页标示的基础影音设备尚未安装情况。另 39 项所在教室明标摄像和麦克风，HSS 4025 的 15 项只确认列在目录。页面未注明秋季的生效范围，使用须正式预约，不能凭空白时段判空闲。

第 9 页 103A 的 001-002-DI 和 002-001-DI 分别为 00001773、00001774。同为 PODEM 1A22、周四 18:00–18:50。[分组核查](torrey_math.py)发现 10 个共同投影日。需核对是否有合班、换班或更新的场地安排。不能直接判为真实冲突。

## 本地重算与限制

在有权使用该 PDF 时保存本地副本。工具不发出网络请求，也不写出教师和自由文本。仅写入不存在的目标文件。原生 PDF 读取需另装 PyMuPDF。已复算完整的公开索引数值投影，并把所有行转换成合成表格文本测试解析回读。原 PDF 的本地排版提取尚未实测，排版差别可能导致核对失败。

```powershell
python -m university.policies.torrey_math_source tmp/approved.pdf tmp/math-rows.csv
python -m university.policies.torrey_math --csv tmp/math-rows.csv
$env:WFLA_UCSD_MATH_CSV = (Resolve-Path tmp/math-rows.csv).Path
python -m pytest university/policies/test_torrey_math.py -q
```

手工复核 CSV 时使用以下字段，UTF-8 编码。保留课号开头的零，不加 MATH 前缀。`id` 只取 Sect. ID 的八位数字，缺失留空。时钟用 24 小时 HH:MM，`days` 使用 MTWRF。楼和室分开，保留原表拼写和前导零，包括 REMOTE 与 RCLAS。无时刻时清空时刻、楼室和星期，`missing` 填 TBA 或 TBD。有时刻但无室号时楼室留空。页号为组件所在页，MI 不另写入常规组件表。核对时按字段元组排序并比对 SHA-256，任一内容差异须回查。若为新版表，不能应用旧版增撤和考试日期。

```text
page,course,id,display_code,days,start,end,building,room,missing
```

```python
from university.policies import torrey_math as m
path = "tmp/math-rows.csv"
assert m.audit(path) == m.summary()
rows = list(m.sections(path,screened=True))
candidates = list(m.options(path))
one_off = list(m.dated_meetings(path))
pairs = list(m.coincident(path))
```

`python -m university.policies.torrey_math` 仅查看冻结汇总。若有获准的源文件，可设置 `WFLA_UCSD_MATH_PDF` 再运行测试，额外检查排版提取与每条 MI。
