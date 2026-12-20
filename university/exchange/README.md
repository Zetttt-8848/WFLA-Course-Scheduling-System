# 本地匿名表格入口

先在获得授权的本地环境去除个人信息。用离线随机代号替代所有学号、教工号、姓名、邮箱与联系方式，映射表另行保存。先筛除极小交叉群体和敏感标签的可识别风险。程序会拒绝常见身份字段和联系方式，但不能识别所有个人信息，不提供匿名化保证。学校数据与排课输出不得提交到代码仓库。

## 从空表或样例开始

在已安装项目依赖的仓库根目录执行。所有输出使用新文件，避免覆盖原有输入。

~~~sh
python -m university.exchange template --sample blank --out output/private/blank.xlsx
python -m university.exchange template --sample linked --out output/private/example.xlsx
python -m university.exchange check output/private/example.xlsx
python -m university.exchange convert output/private/example.xlsx --out output/private/input.json
python -m university.exchange seal output/private/example.xlsx --out output/private/frozen.json
python -m university.exchange solve output/private/example.xlsx --mode balanced --out output/private/decision
python -m university.campus replay output/private/decision
~~~

可选样例有 joint、linked 与 comfort。linked 由两个目录课号共享一间 30 席实体讲堂，另有实验和 5 个保留名额。34 个模拟学生仍全部进入分母。导入与原生 JSON 使用相同的求解器和独立复核器。

## 填表口径

- 第 01 张填写学校、学期、证据种类、在册人数与校历。第 02 张分行列每次课的本地起止时刻、星期或单一日期、专业学段和跳过日期。第 03 张记录有向楼间转场分钟，两向分别列出。
- 第 04 至 06 张为课程、教师与教室。联选组件按真实课号登记。教师仅出现一次，qualified 列含其全部可教课程或课程与组件编号。任职统计和教师工时分开，使用合同允许的总授课分钟及分日、分周上限。
- 第 07 至 09 张为班次、许可组合与额外容量池。每行许可组合是同一时刻、地点、教学团队与人数上限的一种选择。occupied 为既有占用，outside 仅为额外占用。已知保留类别记录在 reserves，不按年级猜测资格。第 12 张为固定安排对照。不可变更的班次另有 locked。
- 第 10 张每个原始人员记录一个 row_key。第 11 张每个选课请求一行，row_key 和 student_id 同时匹配。双专业记录在一个数组里。完全相同的重复会列入核对数，矛盾重复会被拒绝。无需求需明确空请求、零最低学分及 no_demand_reason。其余信息不完整者仍在分母。标为 incomplete 的人员不得凭部分资料记成功。
- 工作簿中的绿色栏为 JSON，示意见填写说明。第 13 张用于保留机器可读的原始依据、空值与可选字段。表格与 JSON 互转时重新比较输入指纹，无法无损表达时请保留原 JSON。导入限 48 MiB，不读取宏、公式、外部链接或自行声明的教学历史。格式详情见 [列字典](workbook.py) 与 [联合模型](../campus/README.md)。

check 的 unaccounted 是在册数减已交付的不同个人记录数。它不等同于缺课人数。未知在册数保留空值。输入字段的真实性、校方批准的例外、全校名单完整度、资源开放情况和独立学期均需另行核对。任何本地导入都不会触发真实全校认证。

## 导入联选组合

`python -m university.exchange template --sample registration --out output/private/registration.xlsx` 生成具备跨列、组合资格和分组学分的可用样例。保持 exchange-1 表头不变。04 表的 extra 对象可列 registration_sets 和 additional_components，10 表的 extra 可列 atomic_requests，09 表的 extra 可列 max_offered。详见[各字段与复核说明](../campus/README.md)。整组规则在 Excel 往返、求解、重新分班和独立复核时保留。
