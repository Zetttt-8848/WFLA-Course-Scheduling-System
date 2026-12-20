# UC Irvine · EASE 分组路径与注册样本

[学校 EASE 说明](https://undergraduate.bio.uci.edu/get-involved/ease-initiative/) 面向获邀并获选的一年级生物科学学生，每组最多 30 人，生物与化学课程有优先注册，配每周 50 分钟研讨。本页未标对应入学届。以下把所列课号与 2026–27 [生物科学目录](https://catalogue.uci.edu/allcourses/bio_sci/) 及 [化学目录](https://catalogue.uci.edu/allcourses/chem/) 的学分交叉核对。每行仅限项目内组合。

|学季|项目课号与目录学分|已列部分合计|
|---|---|---:|
|秋|BIO SCI 2A (2)、93 (3)、90L (3)、CHEM 1A (4)、BIO SCI 2D (1)|13|
|冬|BIO SCI 94 (3)、CHEM 1B (4)、BIO SCI 2D (1)|8|
|春|CHEM 1C (4)、1LC (3)、BIO SCI 2D (1)|8|

秋季另外选一门，名称、学分未给。2D 可计学分三次，1C 与 1LC 的共修字段互相提及，未尝试覆盖全部替代、先修、豁免和资格条件。限额为项目分组上限，不能代替教室容量、具体班次保留席位或人数。课程组未含全年完整课表和具体上课时间，不能当作独立的求解成功。

## 两项历史证据

* [PLOS ONE 2019 原文](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0213827) 页 5–7 及表 1 共 907 名一年级生物科学学生，519 人未入项目，388 人入项目，分为 16 组，均值 24.25 人。文中约数为每组 25 人，参与率写 42.7%，按表计为 42.77839%，按一位小数为 42.8%。文中多数参与者一年共修五门，同组共享讲授及讨论，未提供恰好五门的人数，也未在该处明确入学年份。第一季涉及预备化学课。不可把 388 人套在上表秋季五门课上。
* [UCI 学位论文](https://escholarship.org/content/qt0tb169p9/qt0tb169p9.pdf) PDF 页 86–89，注 10 与第 3.3、3.4 节。2016 和 2017 秋两届共 1,970 名生物科学学生，合并了参与者与未参与者。参与要求包括被分组、登记每周研讨和修读一年级生物与化学。文中名义组约 30 人，Bio 93 秋、Bio 94 冬。登记数据来自注册处和项目方。缺可核实的逐届参与人数，与上一样本可能重叠，禁止相加。

两项均限一年级观察，未另列旁听资格和研究生同室人数。仅保存公开汇总，不读取任何名单或个人成绩。

## 复核

```
python -B -m university.census.faculty_detail.extension.irvine_ease check
python -B -m university.census.faculty_detail.extension.irvine_ease replay
python -B -m university.census.faculty_detail.extension.irvine_ease compare --program program.txt --thesis thesis.txt
python -B -m pytest university/census/faculty_detail/extension/test_irvine_ease.py -q
```

离线检查同时核对不同证据层，不把样本期与目录年合并。联网 replay 只自动重读两份目录和 PLOS 论文。程序直接请求学校说明与学位论文得到 HTTP 403，二者由公开索引文本人工核对，原件摘要为 null。可选 compare 接受各自的 UTF-8 摘录，项目课程表按网页行顺序，论文使用上列页，可独立提供任意一份。网页索引摘录均已实际通过比对。
