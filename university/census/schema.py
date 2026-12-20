"""Selections from Fall 2024 IPEDS. Code labels come from the pinned dictionaries."""
from __future__ import annotations

from typing import NamedTuple


class Measure(NamedTuple):
    table: str
    code: int | None
    column: str
    label: str
    unit: str = "headcount"


KEYS = {
    "HD2024": None, "FLAGS2024": None, "DRVEF2024": None, "DRVHR2024": None,
    "EF2024A": "EFALEVEL", "EF2024A_DIST": "EFDELEV", "EF2024CP": "EFCIPLEV",
    "S2024_OC": "STAFFCAT", "S2024_SIS": "FACSTAT", "EAP2024": "EAPCAT",
}

# The professional-only law, dentistry and medicine rows (suffix 16) are excluded.
FIELDS = {
    1: ("13.0000", "Education"),
    2: ("14.0000", "Engineering"),
    3: ("26.0000", "Biological Sciences/Life Sciences"),
    4: ("27.0000", "Mathematics"),
    5: ("40.0000", "Physical Sciences"),
    6: ("52.0000", "Business Management and Administrative Services"),
}
LEVELS = {
    "undergraduates": (2, "本科合计"),
    "full_time": (22, "全日制本科"),
    "part_time": (42, "非全日制本科"),
    "seeking": (3, "攻读学位或证书"),
    "first_time": (4, "攻读学位或证书，首次入学"),
    "transfer_in": (19, "攻读学位或证书，转入"),
    "continuing": (20, "攻读学位或证书，续读"),
    "non_seeking": (11, "非学位或证书生"),
}
STATUS = {
    0: "全部全职教学人员",
    10: "有 faculty 身份",
    20: "有 faculty 身份且已获终身教职",
    30: "有 faculty 身份且在终身教职轨道",
    40: "有 faculty 身份且不在终身教职轨道或无此制度",
    50: "无 faculty 身份",
}
RANKS = {
    "all_ranks": ("SISTOTL", "全部职级"),
    "professors": ("SISPROF", "教授"),
    "associate_professors": ("SISASCP", "副教授"),
    "assistant_professors": ("SISASTP", "助理教授"),
    "instructors": ("SISINST", "Instructor"),
    "lecturers": ("SISLECT", "Lecturer"),
    "no_academic_rank": ("SISNORK", "无学术职级"),
}
# DRVEF gives explicit values even for cells omitted in the sparse EF2024A.
# Never infer an unobserved zero from omission alone.
ENROLLMENT = {
    "students_total": ("ENRTOT", 1, "在读合计"),
    "students_full_time": ("ENRFT", 21, "全日制合计"),
    "students_part_time": ("ENRPT", 41, "非全日制合计"),
    "undergraduates": ("EFUG", 2, "本科合计"),
    "undergraduates_full_time": ("EFUGFT", 22, "全日制本科"),
    "undergraduates_part_time": ("EFUGPT", 42, "非全日制本科"),
    "graduates": ("EFGRAD", 12, "研究生合计"),
    "graduates_full_time": ("EFGRADFT", 32, "全日制研究生"),
    "graduates_part_time": ("EFGRADPT", 52, "非全日制研究生"),
    "first_time": ("EFUG1ST", 4, "本科攻读学位或证书，首次入学"),
    "transfer_in": ("EFUGTRN", 19, "本科攻读学位或证书，转入"),
    "continuing": ("EFUGCNT", 20, "本科攻读学位或证书，续读"),
    "non_seeking": ("EFUGNDG", 11, "本科非学位或证书生"),
}
OCCUPATIONS = {
    "instructional_total": (1210, "教学人员合计"),
    "instructional_full_time": (2210, "全职教学人员"),
    "instructional_part_time": (3210, "兼职教学人员"),
    "graduate_assistants": (4400, "研究生助理合计"),
    "teaching_assistants": (4410, "研究生教学助理"),
    "research_assistants": (4420, "研究生研究助理"),
    "other_assistants": (4490, "其他研究生助理"),
}
MEASURES = {
    **{k: Measure("DRVEF2024", None, col, label)
       for k, (col, _, label) in ENROLLMENT.items()},
    "students_fte": Measure("DRVEF2024", None, "FTE", "全校秋季学生当量", "FTE"),
    "seeking": Measure("EF2024A", 3, "EFTOTLT", "本科攻读学位或证书"),
    "distance_only": Measure("EF2024A_DIST", 2, "EFDEEXC", "本科只修远程课"),
    "distance_some": Measure("EF2024A_DIST", 2, "EFDESOM", "本科部分修远程课"),
    "distance_none": Measure("EF2024A_DIST", 2, "EFDENON", "本科无远程课"),
    **{k: Measure("S2024_OC", code, "HRTOTLT", label)
       for k, (code, label) in OCCUPATIONS.items()},
    "instructional_fte": Measure("DRVHR2024", None, "SFTEINST", "教学人员当量", "FTE"),
    **{k: Measure("S2024_SIS", 0, col, "全职教学人员 · " + label)
       for k, (col, label) in RANKS.items()},
    "instructional_nonmedical": Measure("EAP2024", 21000, "EAPTYP", "非医学院教学人员"),
    "instructional_medical": Measure("EAP2024", 21000, "EAPMED", "医学院教学人员"),
    "primarily_instruction": Measure("EAP2024", 21100, "EAPTOT", "以教学为主"),
    "combined_instruction": Measure("EAP2024", 21500, "EAPTOT", "教学兼研究或公共服务"),
}
CONTROLS = {
    **{k: Measure("EF2024A", code, "EFTOTLT", label)
       for k, (_, code, label) in ENROLLMENT.items()},
    "distance_total": Measure("EF2024A_DIST", 2, "EFDETOT", "按远程课填报的本科总人数"),
    "instructional_total": Measure("EAP2024", 21000, "EAPTOT", "教学人员合计"),
    "instructional_full_time": Measure("EAP2024", 21000, "EAPFT", "全职教学人员"),
    "instructional_part_time": Measure("EAP2024", 21000, "EAPPT", "兼职教学人员"),
    "teaching_assistants": Measure("EAP2024", 41000, "EAPTOT", "研究生教学助理"),
}
FLAGS = [prefix + "_" + component for component in ("EF", "HR")
         for prefix in ("STAT", "PRCH", "IDX", "IMP")]
FLAGS += ["PTA99_EF", "PTACIPEF"]
# For every selected measure with an item flag the corresponding name
# happens to be X + the numeric field name. Other IPEDS fields can differ.
ITEM_TABLES = {"EF2024A", "EF2024CP", "EF2024A_DIST", "S2024_OC", "S2024_SIS", "EAP2024"}


def dictionary():
    def definitions(items):
        return {name: dict(m._asdict(), selector=KEYS[m.table],
                           flag="X" + m.column if m.table in ITEM_TABLES else None)
                for name, m in items.items()}

    return {
        "source": "sources.json",
        "join": "school_id → crosswalk.json → UNITID",
        "institution": definitions(MEASURES),
        "controls": definitions(CONTROLS),
        "identity": {"table": "HD2024", "columns": ["UNITID", "INSTNM", "STABBR", "CITY",
                                                     "WEBADDR", "RPTMTH", "UGOFFER", "ICLEVEL"]},
        "flags": {"table": "FLAGS2024", "columns": FLAGS},
        "field_counts": {
            "table": "EF2024CP", "selector": "EFCIPLEV = 100 × group + suffix",
            "column": "EFTOTLT", "flag": "XEFTOTLT", "unit": "field_enrollments",
            "groups": {str(key): dict(cipcode=cip, label=name) for key, (cip, name) in FIELDS.items()},
            "measures": {key: dict(suffix=v[0], label=v[1]) for key, v in LEVELS.items()},
        },
        "rank_counts": {
            "table": "S2024_SIS", "selector": "FACSTAT", "unit": "headcount",
            "groups": {str(key): name for key, name in STATUS.items()},
            "measures": {key: dict(column=col, label=name, flag="X" + col)
                         for key, (col, name) in RANKS.items()},
        },
    }
