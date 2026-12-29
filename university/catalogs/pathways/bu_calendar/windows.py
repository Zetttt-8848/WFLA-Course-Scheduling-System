"""Keep alternatives visible even where a table heading alone would lose the exception."""
from __future__ import annotations

from ...verify import require
from .conditions import audiology

PHYSICS = "cas/programs/physics/ba"
SPEECH = "sar/programs/speech-language-hearing-sciences/bs"
BHS = "sar/programs/bs-in-behavior-and-health"
NUTRITION = "sar/programs/nutrition-dietetics/bs"
BSMS = "sar/programs/human-physiology/bsms"
MUSIC = "cfa/programs/school-of-music/music"
TEACHING = "cfa/programs/school-of-music/music-education/bm"
ACTING = "cfa/programs/school-of-theatre/acting"


def calendar(facts):
    pages = {p["path"]:p for p in facts}

    def note(path,locator,topic,relationship,condition,years="",season=None,position=None,*,codes=()):
        page = pages[path]
        rows = [r for r in page["rows"] if r["locator"] == locator and
                (position is None or r["term"] == position) and set(codes) <= set(r["codes"])]
        require(len(rows)==1, f"Check calendar anchor {path} {locator}")
        row, = rows
        return dict(path=path,track=row["track"],topic=topic,relationship=relationship,
                    printed_year=row["year"],printed_ordinal=row["term"] if row["term"] in ("one","two") else None,
                    printed_season=row["term"] if row["term"] in ("fall","spring") else None,
                    condition=condition,years_in_note=years,season_in_note=season,
                    source_location=locator,source_url=page["canonical"],approved_placement=None)

    for year,anchor in enumerate(("node57","node63","node69"),2):
        item = note(PHYSICS,anchor,"Mathematics elective","cross_year_option",
                    "Either term in the listed year. The note also names both other years.",
                    "2 3 4")
        require(item["printed_year"] == year,"Math elective year drift")
        yield item
    yield note(PHYSICS,"node56","CAS MA 225 or math elective","recommendation",
               "Either term. Fall is suggested for this sophomore line.","2","fall",codes=["CAS MA 225"])
    yield note(PHYSICS,"node58","CAS PY 313","alternative",
               "Can substitute for PY 351. Its own offering season is unspecified.",codes=["CAS PY 351"])
    for code,locator,year,season in (
            (351,58,2,"fall"),(352,59,2,"spring"),(355,60,2,"spring"),(408,65,3,"fall"),
            (451,66,3,"spring"),(410,70,4,"spring"),(452,71,4,"fall"),(581,72,4,"fall")):
        subject = f"CAS PY {code}"
        item = note(PHYSICS,f"node{locator}",subject,"offering_season_only",
                    "Optional in this outline." if code == 352 else "Physics outline for entrants with calculus.",
                    str(year),season,codes=[subject])
        require(item["printed_year"]==year and item["printed_season"]==season,"Season conflict")
        yield item
    for abroad in (False,True):
        year,season,status = audiology(abroad)
        yield note(SPEECH,"node79","SAR SH 240",status,
                   "Planning junior spring abroad." if abroad else "No junior spring abroad planned.",
                   str(year),season,codes=["SAR SH 240"])
    yield note(BHS,"node76","SAR HP 405","standing_restriction",
               "Senior standing required. No particular term is assigned.","4",codes=["SAR HP 405"])
    for track,year,anchors in (("science",3,(65,67)),("health",2,(104,105)),("dietetics",2,(154,156))):
        for code,n in zip(("CAS BI 114","SAR HS 230"),anchors,strict=True):
            item = note(NUTRITION,f"node{n}",code,"same_term_permitted",
                        "BI 114 and HS 230 may be taken together.",str(year),codes=[code])
            require(item["printed_year"]==year and item["printed_season"]=="spring" and
                    item["track"]==track, "Nutrition sequence conflict")
            yield item
    for code in ("CAS CH 421","CAS CH 422"):
        yield note(BSMS,"table3.row2",code,"bs_stage_requirement",
                   "BS/MS only. Complete both biochemistry courses before the MS.",codes=[code])
    for table,row in enumerate((9,9,9,8),1):
        yield note(MUSIC,f"table{table}.row{row}","CFA FA 100","separate_prose_requirement",
                   "Incoming transfer students consult an advisor for a substitute.","1","fall",
                   codes=["CFA FA 100"])
    yield note(ACTING,"table1.row2","CFA FA 100","transfer_exception",
               "Transfer students are exempt in Acting.",codes=["CFA FA 100"])
    yield note(ACTING,"table1.row33","Study away or coursework","alternatives",
               "Up to 16 units abroad or in other courses including minor and Hub choices.","3")
    yield note(TEACHING,"table1.row40","CFA ME 411, 412, 413","choose_two",
               "Practicum combines school placement with a weekly campus meeting. Ensemble exemption applies.",
               "4",codes=["CFA ME 411"])
