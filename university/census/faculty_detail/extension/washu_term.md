# WashU 2026 秋季两个注册截点

[注册处第 4 周](https://registrar.washu.edu/app/uploads/2026/09/Fall-2026-4th-Week-Enrollment.pdf)和[第 10 周](https://registrar.washu.edu/app/uploads/2026/11/Fall-2026-10th-week-enrollment.pdf)页 1 给出注册类型与全校控制数，页 2–3 给出各学院明细。两表分别标注 9 月 23 日与 11 月 4 日编制，日期不作逐项登记生效日使用。[校方来源及机器可读数据](washu_term.json)另含[工程学院第 4 周独立公布的本科数](https://engineering.washu.edu/about/enrollment-data.html) 1,492，与注册处的 1,489 学士项目和 3 非学位合计相等。

|口径|第 4 周|第 10 周|净差|
|---|---:|---:|---:|
|本科人数|8,184|8,168|−16|
|其中全读|7,498|7,489|−9|
|其中兼读|686|679|−7|
|本科 FTE|7,726.4|7,715.1|−11.3|
|学士学位项目|7,647|7,637|−10|
|副学士学位项目|92|87|−5|
|证书项目|174|172|−2|
|非学位|271|272|+1|
|其中工程学院各类本科合计|1,492|1,491|−1|

两时点学院与项目标签按相同顺序逐项核对。各时点 13 行覆盖 Arts & Sciences、Olin、Sam Fox 两个学院、McKelvey、Continuing & Professional Studies、Inter-University Exchange。全读与兼读分别守恒，FTE 只保留校方一位小数，分项和与控制数的残差单独报告。例如第 10 周 13 行 FTE 之和比控制数少 0.1，不分配到具体单位。FTE 表示学生注册等值，不是教师岗位或每周授课负荷。没有配对的个人记录，净差不能解释为退课人数或个人去向。

`rows(4)`、`rows(10)` 各只返回本科明细，`changes()` 按学院、下属单位和学位类型返回第 10 周减第 4 周。FTE 按十进制字符串存储，人数为整数。标准库离线核验，重读还需 PyMuPDF 和 BeautifulSoup。

```powershell
python -B -m university.census.faculty_detail.extension.washu_term replay
python -B -m pytest -q -p no:cacheprovider university/census/faculty_detail/extension/test_washu_term.py
```
