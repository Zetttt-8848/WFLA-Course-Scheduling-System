"""Page-level interpretations. Section IDs are public syllabus links, never person identifiers."""

from . import MISSING

# No entry implies a physical seat, authority to skip an assessment or inferred classroom.
# Clauses in the four HTML documents were checked in the rendered public view.
# Dates record the visible "Last updated" field. A mutable page has no PDF fingerprint.
WEB = {
    "8ybzocju5": ("2026-12-26", "课程分组、期末考试时间"),
    "cgr7dn4uy": ("2026-12-25", "学期日程、出勤、反思作业"),
    "ktyuddkos": ("2026-12-26", "学期日程、课程要求、作业表"),
    "lvqfg6sff": ("2026-12-26", "暂定日程、课程要求、期末考试时间"),
}
TITLES = {
    "interval": "大纲有完整考试时段",
    "untimed": "有考试，时段未定",
    "tentative": "有备选日期，时段未定",
    "replacement": "无综合期末，有替代考试",
    "contradiction": "是否有综合期末存在矛盾",
    "in_class": "课内考核，只给周区间",
    "absent": "原索引无链接",
    "paper": "论文或项目交付",
    "presentation": "无笔试，展示安排待核",
    "project": "项目交付，无另设考试",
    "no_exam": "明确不参加期末时段",
}
LECTURES = {
    "unspecified": "要求参与，次数未明",
    "recording_note": "要求参加一次，录像可用性待核",
    "choice": "日程给出两日选择，参加形式待核",
    "access": "参与或查阅后反思，未限定场次",
    "heading": "只见栏目标题",
    "no_clause_found": "未找到具体讲座条款",
}
# Course, checking pages, assessment type, lecture rule, source observation in Chinese.
GROUPS = (
    (("17399111", "17399112", "17399113"), "C S 312", (3,), "interval", None,
     "12 月 10 日 09:00–11:00，另列 12 月 14 日 09:00–11:00 的可选重考。"),
    (("17370633", "17370634"), "CH 301", (2,), "replacement", None,
     "最多两次替代机会，具体时段需教务处安排。"),
    (("17370481",), "CH 301", (4, 5, 9), "replacement", None,
     "最多两次可选替代考试，日期、时刻、地点待定。"),
    (("17759353",), "CH 301", (1, 5, 6, 7, 10), "contradiction", None,
     "注册号吻合，页眉写作 301M。第 5、7 页称可选替代考试，第 6 页却列综合期末。"),
    (("17399059",), "M 408C", (2,), "interval", None, "12 月 12 日 13:00–15:00。"),
    (("17371830",), "M 408C", (6, 10), "interval", None, "12 月 11 日 15:30–17:30。"),
    (("17375055",), "M 408C", (4,), "interval", None, "12 月 14 日 08:00–10:00，表中待定项为地点。"),
    (("17415937",), "M 408C", (3, 5), "untimed", None, "有考试评分，指向后续公布的时段。"),
    (("17371836",), "M 408C", (2, 6), "untimed", None, "大纲标为待公布，日历只标校级考试日。"),
    (("8ybzocju5",), "M 408C", (), "untimed", None,
     "标题列 58450，分组内明确列出本次使用的 58455。考试栏链接至校方通表。"),
    (("17384941",), "BIO 311C", (3,), "interval", None, "按原注册讲课组，12 月 11 日 08:00–10:00。"),
    (("17807389",), "BIO 311C", (3,), "interval", None, "按原注册讲课组，12 月 12 日 15:30–17:30。"),
    (("17384465",), "BIO 311C", (4,), "interval", None, "按中午讲课组，12 月 12 日 15:30–17:30。"),
    (("17364335",), "BIO 311C", (3, 5), "untimed", None, "期末计分。考试说明和重要日期页未给出完整时段。"),
    (("17371846", "17807353"), "BIO 311C", (2, 3), "tentative", None,
     "候选日期为 12 月 10 或 11 日，明确待后续通知。"),
    (("17795206", "17795212", "17795224", "17795225"), "CH 104M", (5, 9), "in_class", None,
     "A 组文件列 12 月 1–4 日课内测验 45 分钟。未确认各班组别与准确起点。"),
    ((MISSING,), "CH 104M", (), "absent", None,
     "52660 仅见印刷记录，按班查询未返回课程匹配。没有沿用相邻班的文件。"),
    (("17372020",), "UGS 302", (1, 10, 11), "paper", "recording_note",
     "日程写作项目草稿于 12 月 12 日 23:59 截止。讲座缺席时提及往年上传录像的做法。"),
    (("17368180",), "UGS 302", (2, 7), "paper", "unspecified",
     "12 月 3 日交修订项目。要求参加讲座，未在该条款明确次数。"),
    (("cgr7dn4uy",), "UGS 302", (), "paper", "choice",
     "12 月 10 日 23:59 交论文。第 4 次校内活动在 9 月 29、30 日间选择。"),
    (("ktyuddkos",), "UGS 302", (), "presentation", "heading",
     "论文日程列 12 月 7 日，作业表列 12 月 9 日。另有 12 月 11 日展示条目，时段与形式未定。"),
    (("lvqfg6sff",), "UGS 302", (), "project", "access",
     "暂列 12 月 10 日书面交付，期末时段开始时截止。具体时刻待核。"),
    (("17395102",), "UGS 303", (10, 12), "no_exam", "no_clause_found",
     "明确 12 月 3 日之后无考核，不参加学校分配的期末时段。"),
)
INDEX = {key: (subject, pages, kind, lecture, fact)
         for keys, subject, pages, kind, lecture, fact in GROUPS for key in keys}
