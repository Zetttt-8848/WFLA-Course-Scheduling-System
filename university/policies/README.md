# 本科排课规则与教学日历

本目录把 2026 秋季本科常规教学的公开资料整理为按学校域名索引的离线配置。可按本地日期核对停课、调课与部分日界限，并追溯每所学校的时段样本。它不掌握学生需求、实际房间或授课人资源，不据此判定全校达标。无需在本地保存学校网页或教师姓名。

## 运行

在仓库根目录执行。日期查询仅使用 Python 3.10+ 标准库。工作簿导出另需项目使用的 openpyxl。

~~~sh
python -m university.policies
python -m university.policies --school upenn.edu --days RF --first 2026-11-23 --last 2026-11-29
python -m university.policies --school cmu.edu --days MTWRF --session Mini-2 --start 09:00 --end 09:50
python -m university.policies --xlsx output/teaching-calendars.xlsx
python -m pytest university/policies -q
~~~

宾大在感恩节前的周二与周三分别执行周四、周五课表。第二条命令返回 11 月 24 日、25 日。直接按实际星期循环会排错两天。来源为 [Penn Academic Calendar](https://almanac.upenn.edu/penn-academic-calendar) 的 2026 Fall Term。

~~~python
from university.policies import load_profiles, teaching_dates

profiles = load_profiles()
p = profiles["cornell.edu"]
dates = teaching_dates(p, "TR", start="09:05", end="09:55", session="7 week 1")
~~~

将返回的 ISO 日期作为**实际日期**，不能再按原来的星期字母删去补课日。若输出为空，调用方须判定候选不可开，不能当作完全空闲的课程。传入 exclude 可增加单门课已获批准的停课日期。另行补课还需逐次核准并与所有资源重新比对。

## 字段及边界

- profiles.json 是可离线重算的逐校人工核对表。school_id 使用机构域名，scope 说明所选校区或学院及学期解释。term、version 区分适用学期与数据快照。system 沿用基线分类，具体校历名称和例外以 scope 和来源为准。
- 每条事实的 source 在本校 sources 下定位网址、表或页、版本、提取日期和转换说明。具体班次或模板另依 label、星期、时间定位。calendar.last_source 只在末日来自另一条校历公告时出现。来源页可更新，生成的统计针对随库事实快照。
- calendar.first 与 last 是常规授课日，均含当天。整日停课区间 breaks 也含首尾。若公布的是放假和复课时点，仅将中间完整停课日列入 breaks。overrides 用 follows 替代当天星期，顺序 MTWRFSU 为周一至周日。windows 限制部分日的允许范围，start_exclusive 指严格晚于开始界限。只有同时给定 start、end 才检查该范围。实际日期必须另外核足课次与分钟。
- subterms 的 instruction 为确认的授课边界。session 可以包含考试，approximate 表示仅约略范围。后两类不自动生成教学日期。未确认本科末次授课日的学校保留 null，如芝加哥大学。不得用学期终止日或复习期前一天代替，只有另行取得班次日期后才宜显式指定。
- template 为标准时段的例子，observed 为公开开课资料中的时段。每行是单条时段，非去重后的班次、课程或人数。非标准例外、系列课、合班、另选的实验和跨列编号都要由校方确认。模板与公开时段比对只计算本校星期集合及起止分钟完全相同的条目。即使资料年份、适用范围或提取完整度不同也可能碰巧相同，严禁将未匹配数量解释为违规数。
- rules 的 confirmed 表示限定范围内的明文规则，guidance 是建议，historical 指旧版文件，uncertain 是待确认项。学院、课型、教学楼及假期例外须逐项核对。除日历中明列的规则外，文字说明和模板并不自动成为排课硬约束。
- coverage 中的计数是整理的条数。未核实全校总数、实际参测班次保留 null。gaps 中的缺口需通过校方授权的补充记录核对。无公开停课日期、短学段或模板的记录也不能当作校方从未设置这些规则。

## 独立核对

[CMU 官方校历](https://www.cmu.edu/hub/calendar/docs/2627-academic-calendar.pdf) 第 1 至 3 页列明常规学期日间五个工作日各 13 次，两个 Mini 分别 34 和 31 天。测试从日期重建这些计数，另核对 Democracy Day 晚课。测试还使用 [UNC 注册处秋季日程](https://registrar.unc.edu/registrar-calendar-fall/) 的 42 个 MWF、28 个 TR 课段，以及 [UCSD 校历](https://blink.ucsd.edu/instructors/resources/academic/calendars/2026.html) 的 49 个教学日。

学校名单从版本化基线独立读取以核对域名集合。新增学校时需登记本校范围、主历、独立来源、样本与缺口，并重跑上述检查。
