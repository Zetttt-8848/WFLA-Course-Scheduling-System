# Rice 202710 公开课程表

[Rice Course Schedule](https://courses.rice.edu/courses/!SWKSCAT.cat) 的初始搜索页面在 2026-12-20 UTC 列出 97 个科目。切换至 Fall Semester 2026 后为 95 个。逐一查询 97 个科目，AMCI 与 HEBR 明确返回零结果，其余 95 个与切换后菜单逐项一致。零结果只说明此时公开查询无记录。范围是 202710 学期，包括不同校区、学段和培养层次，不含 202711 的独立 Fall Quadmester。

| 本次见到的记录 | 数量 |
|---|---:|
| 课程代码 | 1,964 |
| CRN 班号 | 4,917 |
| Part of Term 标签 | 51 |
| 多段上课记录的 CRN | 182 |
| 含未知时间占位的时段行 | 5,319 |
| 有星期及起止时刻的行 | 2,512 |
| 所有时段均有周时刻的 CRN | 2,110 |

按官方 `CLAS` 和 `FINL` 分开课堂与期末考试，只纳入前者。一个 CRN 的多个时段必须整体处理，不能只取首行。例如 [CMOR 列表](https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=QUERY&p_term=202710&p_subj=CMOR) 的 13100 号班周一与周三 13:00–13:50，另有周三 18:00–18:50。只有星期、空白时刻或没有会议记录的班次仍为 unknown。周内时刻不保证每周都有课，不合并表面相同但可能分处不同日期的行。

[主学期校历](https://registrar.rice.edu/calendars/fall-semester-2026) 与 [Part of Term](https://registrar.rice.edu/students/part_term) 适用范围不同，主表未补入逐班起止日期。公开页面明确把[课堂地点](https://registrar.rice.edu/students/class_meeting_locations)留给 ESTHER 的授权用户，本次未请求任何受限页面。学生层次、权限、教师可用性、席位或实际在课状态均不从课程号或出现时段推断。真实全校本科生获配率尚无法验证。

## 本地查阅

仅依赖 Python 标准库。公开字段位于 `rice-fall/sections-001.jsonl`，列顺序、查询 URL、响应 SHA-256、读取时间、动态菜单结果和分片校验值见 `rice-fall/index.json`。响应摘要指原始网络字节，动态菜单核对另存可见代码列表，未上传原网页或教师信息。

```bash
python -m university.policies.rice_data
python -m pytest university/policies/test_rice_data.py -q
```

```python
from university.policies.rice_data import meetings, sections
print([r for r in meetings() if r["ref"] == "13100"])
print(sum(1 for s in sections() if s["part_of_term"] == "Full Term"))
```

## 可选的新版本采集

如需联网重采，Python 需 beautifulsoup4，动态菜单校验需要 Node.js、Playwright 及 Chromium。可用 `CHROME_PATH` 指定已安装的 Chrome 可执行文件。请在有权限访问的公开页面执行，使用全新缓存与新输出路径，版本号换成真实日期。下方命令为示例。运行时不需要登录。出现授权、拒绝访问或限速时采集器停止。

```bash
python -m pip install beautifulsoup4
npm install --prefix tmp/rice-tools playwright
npx --prefix tmp/rice-tools playwright install chromium
# PowerShell
$env:NODE_PATH=(Resolve-Path tmp/rice-tools/node_modules).Path
# bash
# export NODE_PATH="$PWD/tmp/rice-tools/node_modules"
python -m university.policies.rice tmp/rice-cache
node university/policies/rice_menu.cjs tmp/rice-cache
python -m university.policies.rice_data --cache tmp/rice-cache --dest tmp/rice-new --version 2026-12-20
```

初始学期可能已经变化。新版本必须重新比较动态学期菜单与返回科目，若两者不一致则拒绝导出。重跑时切勿用这份快照的固定数字替换新核对结果。测试中用于解析 HTML 的单个用例在未安装 beautifulsoup4 时会跳过。
