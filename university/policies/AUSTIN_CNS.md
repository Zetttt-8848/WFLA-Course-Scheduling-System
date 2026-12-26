# UT Austin · CS 本科样表与当季排程 P84

[College of Natural Sciences 专业页](https://cns.utexas.edu/academics/departments-schools/computer-science)列出 2026–28 的 [BS Option 1 四年示例](https://cns.utexas.edu/sites/default/files/uploads/degree-plans/ut-bs-computer-science-option1-4-yr-plan-26-28-catalog.pdf)及另 8 个方向。2026-12-26 按各 PDF 正文的学年、学期、课号和学分人工校对并规范化。保留 9 个方向共 74 学期，其中 36 秋、36 春、2 夏。355 个推荐项含 185 个单课或择一项、2 个合修项和 168 个类别。无具体课号的类别不擅配课。四年图的年级指学习进度，不能替代注册处按累计学分划定的年级。

[事实表](austin_cns_plans.json)保留每份来源 URL 和 SHA-256、专业目录链接、`program_ids` 候选、学期及具体学分行的一基页码和行号。联办专业两个目录条目不能重复计人。`mode` 为 `one` 时只取一个备选，`all` 时整组取，`category` 需要正式允许的候选清单。保留 `condition` 对应的选修、专题、荣誉标记及脚注，不能无条件视作要求。课程号码只做字面匹配，不按后缀、主题或同课线索自动替换。综合本硕方向只使用本科样表，不把未来研究生学分当成本科时段。

## 与 P82 打印版对照

秋季建议共出现 52 个不同字面课号或专题标签，44 个有同码本科级班次，涉及 1,092 个不同注册号。未匹配 `E 316P`、`LIN 313`、`MAN 101H`、`M 408D AP-H`、`M 427 AP-H` 和 3 个 NSC 109 具体专题。后者不并入无专题后缀的所有班号。学校可能另有后续版本，不能据此断定停开。三个学期每项都有对应印刷班号且不含未决条件项，分别是 Business Honors + CS 第二年秋及 Neuroscience + CS 第一、第三年秋。其余学期需补充类别清单或条件匹配。所有匹配都未验证个人资格、时段可行或空余名额。

[Neuroscience + CS 第一学期样表](https://cns.utexas.edu/sites/default/files/uploads/degree-plans/ut-bs-computer-science-neuro-4-yr-plan-26-28-catalog.pdf)为 17 学分，建议 C S 312、M 408C 或 408N、CH 301、CH 104M、BIO 311C、UGS 302 或 303。这一组在 P82 有 703 个不重复注册号。次学期原图 13–17 学分，逐项相加为 17，留有按需修读的 M 408S。两种数字都保留。另一个冲突是 [BS Option 1 checklist](https://cns.utexas.edu/sites/default/files/uploads/degree-checklists/ut-bs-computer-science-option1-degree-checklist-26-28-catalog.pdf) 链接虽含 26–28，PDF 印刷年份为 2024–26，排除其要求。

## 复核

```sh
python -m university.policies.austin_cns
python -m pytest -q university/policies/test_austin_cns.py
```

```python
from university.policies import austin, austin_cns as cns

plan = cns.term("neuroscience", 1)
rows = austin.sections("local-austin.jsonl")  # P82 本地投影
print(cns.match_summary(rows))
choices = next(b for b in cns.matches(rows) if b["plan"] == "neuroscience" and b["year"] == 1)
```

按 [P82](AUSTIN_PRINT.md) 设置 `WFLA_AUSTIN_PRINT` 后可启用全量匹配测试。另可在获准保存的原文件目录调用 `cns.verify_folder(folder)` 核验 9 份源文件哈希及 355 个学分行，使用 PyMuPDF 1.28.2。项目不保存原 PDF、姓名或个体记录，不将推荐路径当作真实选课请求。
