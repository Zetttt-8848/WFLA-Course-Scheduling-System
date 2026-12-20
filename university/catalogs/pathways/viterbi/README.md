# USC Viterbi | 2025–26 本科工程培养图

[校方本科手册](https://viterbiundergrad.usc.edu/wp-content/uploads/2025/08/USC-Viterbi-Student-Undergraduate-Handbook.pdf)共 57 页。逐页检索同时有独立 FALL、SPRING 及学年表头的页面，共 20 页，全部提取。使用 PDF 页号，通常比印刷页号大 2。按[专业与方向对照](panels.py)关联 26 个既有目录 ID。样表适用期为 2025–26，不能视为 2026 入学者的学位要求或 2026 秋真实选课。

|口径|数量|解释|
|---|---:|---|
|四年图|22|按起点及方向分别计图，同专业可有多图|
|方向片段|10|第 28、31、35 页，只录所印学期，不拼接主图|
|有学年和学期的块|219|另有一个两格表头不清的区域|
|可见课程格|1,089|693 格有课号，396 格为通识、选修或其他位置|
|完整课号标签|234|保留大小写和后缀差异，不保证 234 门独立课程|
|有学分的格|1,088|含 12 个区间和标为可选的格，不能直接相加为毕业总量|
|每年均有课号|21 张图，15 个目录 ID|第 48 页 ECE 第四年只列选修类别和毕业设计|
|带小字课号|485 格|含 5 格明写共修，2 格同时明写先修|

## 可直接使用的字段

* [paths.jsonl](data/paths.jsonl)每行是一张独立方案。id 是版本、PDF 页、面板三元组。program_id 和 unit_ids 来自既有招生目录。同页先上后下、左后右，按面板逐列再自上而下。col、row 均从 1 起，第 28 页先读机械方向再读分子细胞方向。terms 年级来自表头，season 取 fall、spring 或 null。
* kind 为 single、one_of、menu、mixed_choice、slash_review 或 placeholder。codes 是该格主标签上的字面课号，补全了明确的同系省略，例如 CSCI 310、353、356、360。斜杠语义未推断。mixed_choice 包含课号与分类替代。slot 保留选修、通识等类型，marker 保留星号和井号，units 以字符串或 null 编码。color 只描述纸面填色，不能独立判断是否必修。
* annotation_codes 是小字明列的课号，unexpanded_number 标出含有省略号段的情况。括号未找到通用图例，parentheses 和 or_in_annotation 只是信号。只有明确出现先修或共修字样才生成 explicit_prereq、explicit_coreq。另有[手册备注与规则](data/coverage.json)的 details，包括第 27 页 BISC 320L 先修以及第 40、43、46、49、52 页的部分规则。未证明所有替代、学分折算或跨院修课权。
* 计算机类的 entry_cs 代表路径起点，非首学期承诺。第 41 页下图标题未写起点，按第一格的 CSCI 102L 标记。第 42 页两条起点课都列于一年级春季。第 45 页要求 CECS 在第 5 学期开始前选择方向。还单列了[院系计算机科学网页](https://www.cs.usc.edu/academic-programs/undergrad/computer-science/)未标年的成绩和重修条件，需核对个人适用的目录年。第 35 页 Construction 的名称对照另据[系级说明](https://cee.usc.edu/academics/undergraduate-programs/civil-engineering/bsce-construction/)。

## 需复核的印刷差异

* 第 28 页机械方向的 AME 201 和 BME 210 上方明确标了二年级春季。相邻 MATH 245 与 PHYS 152L 的上方没有明确学期，保留在同一未分期块，不参加单季查询。该页电气方向第三门模拟方向课，主图写 BME 302，侧栏写 BME 202，不能自动选用其一。
* 第 42 页下图四年级春季 GE B 没有可读学分。第 51 页二年级秋季照录 CHEM 150aL，和页下要求表所列 105aL 不同。课程前后缀也有不一致，例如第 39 页 CSCI 102 与第 40 页 102L。未将变体强行合并。
* 提取器在固定响应 SHA-256 的版本中按文字层、最终可见填充与表头坐标定位，跳过覆盖的旧字和与底色同色的数字。例如第 39 页 GE C 格里只有白色的 4 可见，底层还有红色 6。第 31 页也有旧版隐藏页脚，版次以封面和可见页脚为准。未发布手册原文、图片、原始文件或个人信息。

## 查询与复现

```python
from university.catalogs.pathways.viterbi.records import load_paths, term_options

path = next(p for p in load_paths() if p["page"] == 39 and p["entry_cs"] == "103")
options = list(term_options(1, "fall", program_id=path["program_id"]))
assert {p["entry_cs"] for p in options} == {"102", "103"}
```

同一个 path_id 内的课程可按该季组合研究。同专业的不同起点、方向以及单格内的候选不能同时当成必修。前两项仅需标准库，第三项需 PyMuPDF（本次 1.28.2）。重建时检查原始源版本，原始 PDF 仅供本机复核，重建须写到新目录。

```sh
python -B -m university.catalogs.pathways.viterbi.records
python -B -m unittest university.catalogs.pathways.viterbi.test_viterbi
python -B -m university.catalogs.pathways.viterbi.records --fetch --out tmp/catalogs/viterbi-review
```
