# 弗吉尼亚大学教育与人类发展学院本科培养与实习约束

2026-12-26 核对校方公开页。原专业目录的 8 条 B.S.Ed. 都有对应项目要求，7 条有专业课程号，6 条有学期样例，5 条有显式年级与课号，0 条为同一份一至四年级完整课号样例。按原始专业 ID 去重。未取得开课、定员、校外点位或学生注册数据。

## 教师培养

[幼教](https://education.virginia.edu/academics/programs/early-childhood-education-bsed-bachelor-science-education)、[小学](https://education.virginia.edu/academics/programs/elementary-education-bsed-bachelor-science-education)、[英语作为第二语言](https://education.virginia.edu/academics/programs/english-second-language-bsed-bachelor-science-education)、[中学](https://education.virginia.edu/academics/programs/secondary-education-bsed-bachelor-science-education)、[特殊教育](https://education.virginia.edu/academics/programs/special-education-bsed-bachelor-science-education) 各自公开三、四年级秋春四学期表，页面未注明适用入学届别。20 个学期、98 个原始课号位置中 33 个能读到学分。含并列备选，不可整列求和。其余学分保持空值。

- `records.load_paths()` 保留校方顺序，`records.teaching_options('secondary')` 将四年级的教学法、研讨课与实习按同一领域联结，不能把数学方向的教学法同英语方向的实习拼在一起。对应教资内容领域另有 7 类，保留为独立补充条件。
- 默认三年级入项，发展课与特殊学习者课程均待修。五项目按上述顺序分别形成 2、1、24、16、1 个有限组合。仅在校方明确许可的学期间移动课程。已满足两项时传 `still_due=()`，总数降至 9。经批准但未列明课号的替代课只标记。二年级入项传 `entry_year=2`，将 EDIS 2800 放入专业首学期单独返回，季节保留未知。
- 四年级秋季 Internship I 为 6 学分，约 8 月中到 11 月底。英语作为第二语言及中学教育每周 2 天，其他三项每周 3 天。`branches.allowed_day_sets(plan, 'MTWRF')` 依假设的五天周分别生成 10 个候选集合。未给具体星期，未换算课时。
- 春季 Internship II 为 12 学分，约 1 月第一周到 4 月底，按实习教师工作日出勤。保留方案内明列课程。`branches.check_window` 仅核查末学期额外课程和三、四年级秋春境外学习限制。[校内转入指导](https://education.virginia.edu/admission/undergraduate-admission/admission-current-uva-undergrads) 还给出数学和数据素养不得复用同一门课、自然科学跨两系等条件。具体批准名单、考试通过和点位分配仍需另核。

## 其他项目

[言语沟通障碍](https://education.virginia.edu/academics/programs/speech-communication-disorders-bsed-bachelor-science-education) 本科要求与 [2026–27 转学指南](https://education.virginia.edu/documents/bsedspeechcommunicationdisorderstransferguide2026-2027) 单独列源。后者针对 VCCS 健康科学副学士。学年版本按高中后首个社区学院学期确定。`branches.speech_core_variants(records.speech_transfer())` 按推荐窗口枚举 7 门 21 学分核心课的 4 种相对学期组合，核对 EDHS 4150 的 3 门先修。秋春按原表，三年级转入为目标，未推定各学期必属哪个本科年级。每学期至少 12 学分，尚须补足其他课程。校方分列 21 核心、两组至少各 12、写作 3、选修 15，直接相加为 63。PSYC 4110 同时出现于发展菜单与写作示例中，是否可重用留待核对。保留毕业 120、转入后至少 60 两个口径，不能据此宣布学分冲突或自动抵扣。

[青年与社会创新](https://education.virginia.edu/academics/programs/youth-social-innovation-bsed-bachelor-science-education) 有 5 个方向的 12 项选课示例、末年秋春连续两门结业课与需预批的约 135 小时实践。未把方向示例放入特定学期。[运动机能学](https://education.virginia.edu/academics/programs/kinesiology-bsed-bachelor-science-education) 以项目名与学院关联 120 学分及升学建议。只计项目证据，不计专业课号。8 项均以正式本科目录及后续审批为准。

## 离线复核与重新提取

~~~powershell
python -B -m university.catalogs.pathways.uva_education.records
python -B -m unittest university.catalogs.pathways.uva_education.test_education
~~~

`data/sources.json` 含 10 个校方网址、核对日及定位信息。公共搜索索引可查看正文，本次未获取原始字节，原文哈希留空。网页行号仅指该次索引视图。PDF 页首以首个内容行标，跨页重复页眉附在前一页末行。发布数据仅存结构化事实。`data/coverage.json` 存归一化文件及本地目录映射指纹，不能替代原始来源校验。

若有本地合法取得的同版公开片段，可以按每行 `[key,{"url":url,"rows":[[索引行号,页码或null,文本],...]}]` 写为 UTF-8 JSONL，保留所用章节的原始行号。以 `--raw 文件 --out 新目录 --reviewed YYYY-MM-DD` 运行 records 重新提取。课程行与学期由解析器读取，部分条件、领域映射和转学菜单由人工核对编码。页面更版、行号偏移或语义变化需要重新审读。此仓库不附全文，离线验收仅审查已发布的结构化数据、目录映射与规则。
