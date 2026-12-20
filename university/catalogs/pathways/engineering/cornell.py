"""Reviewed positions in Duffield's Fall 2026 undergraduate major diagrams."""
from __future__ import annotations

import re
from pathlib import Path

from ...model import digest
from ...verify import require
from .collect import links, local

IMAGES = {
    "Bio-Eng-BE": "2a603333d2fdb057ebd41f015ccb51cd0e35ee2d3cbeb8a7ec9b521df31ac46f",
    "BioMed-Eng-BME": "df2d52e4f21d3c48b71cfde98d793e45d3bf4f58d959f12c3d9edc84e9793805",
    "Chem-Eng-ChemE": "8cf68d3c8e45526e21a0fc02c387b2fb6f2ea7c3725547b26f376f584d57d5ac",
    "Civil-Eng-CE": "a4fba326a6fd4239e8bb961097c084e3107586e5bd3fdcd6c49b30dd7a01a78f",
    "Comp-Sci-CS": "3bcc27412c8d588fd896d393a52fb2a6ba6f0a331e20de45e19afb2291fdf6d1",
    "Earth-Cli-Sci-ECS": "08e1f2fa9571737a59537e26fcd03477b2049f2774fa01406a635db5d84f97c8",
    "Elec-Comp-Eng-ECE": "52557139c3cd66c00e8fb9fe86ee71a372942a213f258c5d15725f1e9a65f604",
    "Eng-Phys-EP": "c098708c47555e6b598adf671bb6723f672674620af6c1df1107f67b9f0a76e7",
    "Env-Eng-ENVE": "ed66dd82f8b1eabfa4c3596903057e388762fa1f01a315ef52c95243f577d8eb",
    "Indep-IM": "90e827a417e5c11b5dc5261730a5727dc1e7e8734f70e6d3ac51a00dd8885ad4",
    "Inform-Sys-Tech-ISST": "af9e13318a2d14063088a9a769676ef6725e7957ed37dde1034a7f4723aed672",
    "Mat-Sci-Eng-MSE": "0b0fdae09e741963cfc01a1da033875ba8b2c4e3af9597d9d166bbe46ee2a816",
    "Mech-Eng-ME": "6c4221288849799797d21097ab636d53b4054282cd415cf19e34eafc66c70e23",
    "Oper-Res-Eng-ORE": "c9b5285dc44bc2402937c65b3ecff985b4770fa7ced9b98951108b5956c7675a"
}

# Semester columns. '_' is a printed cell without a specific course identifier.
# '|' alternatives of '+' combinations. '?' qualification requires original diagram.
# Arrows are a manually checked subset. Endpoints 12, 35 mean S1 cell 2 and S3 cell 5.
# a>b prerequisite, a=b prerequisite or corequisite, a~b usually concurrent.
CHARTS = {
    "Bio-Eng-BE": (
        "MATH1910 BIOG1500/BIOSM1500 CS111x CHEM2090+CHEM2091|CHEM2070+CHEM2071 _ _",
        "MATH1920 PHYS1112 PHYS1110 ENGRI1xxx _ _ _",
        "MATH2930 PHYS2213 ?BEE2600/ENGRD2600|BEE2510/ENGRD2510 _ _",
        "MATH2940 BEE2220|ENGRD2210 ENGRD2020 CHEM1570|CHEM3570 _",
        "BEE3310|CHEME3230 BEE3500 CEE3040|ENGRD2700 _ _",
        "BEE3400 BEE3600 BEE4500 _ _",
        "_ _ _ _", "_ _ _ _ _",
        "11>21 11>22 11>23 21>31 21>32 21>41 22>32 22~23",
    ),
    "BioMed-Eng-BME": (
        "CS111x ENGRI1xxx MATH1910 CHEM2090+CHEM2091 _ _",
        "BIOMG1350 _ MATH1920 PHYS1112 PHYS1110 _",
        "ENGRD2020 ENGRD2111 MATH2930 PHYS2213 _",
        "BME2000 MATH2940 BME2010 PHYS2214|CHEM1570|CHEM3570 _ BME2080",
        "BME3010 BME2210 BME3030 STSCI2200|CEE3040|ENGRD2700 _",
        "BME3020 BME3x10 _ _", "BME4010 BME4080 _ _ _", "BME4020 BME4090 _ _ _",
        "13>23 13>24 13>25 23>33 23>34 24>34 24~25 31=41 33=41 33>53 34>53 72>82",
    ),
    "Chem-Eng-ChemE": (
        "MATH1910 CS111x _ CHEM2090+CHEM2091 _",
        "MATH1920 PHYS1112 PHYS1110 CHEM2080+CHEM2081 ENGRI1xxx _ _",
        "MATH2930 PHYS2213 CHEM3890 ENGRD2190 _",
        "?MATH2940|ENGRD2700|CEE3040 CHEM2900 CHEME2200 CHEME3230 _",
        "CHEM2510 CHEM3570|CHEM3590 CHEME3130 CHEME3240 _ _",
        "_ CHEME3010 CHEME3900 CHEME3320 CHEME3720 _",
        "_ _ _ CHEME4320 _", "_ _ _ CHEME4620 _",
        "11>21 11>22 11>23 14>24 21>31 21>32 22>32 22~23 24>33 31>44 33>43 34>44 "
        "43>53 44>53 44>54 53~54 53>63 53>64 54>64 62~63 64~65 63>74 64>74 65>74 74>84",
    ),
    "Civil-Eng-CE": (
        "MATH1910 CHEM2090+CHEM2091 ENGRI1xxx _ _",
        "MATH1920 PHYS1112 PHYS1110 CS111x _ _",
        "MATH2930 PHYS2213 ENGRD2020 _ _",
        "MATH2940 PHYS2214 CEE3710 ENGRD3200 _",
        "CEE3040 BEE2510 CEE3310 CEE3410 _",
        "CEE3230 MAE2030|CEE4780 _ CEE3610 _",
        "_ _ _ _", "_ _ _ _ _",
        "11>21 11>22 11>23 21>31 21>32 21>41 22>32 22~23 22>33 31=42 32>42 33>43 51=61",
    ),

    "Comp-Sci-CS": (
        "MATH1910 CHEM2090+CHEM2091 CS111x _ _",
        "MATH1920 PHYS1112 PHYS1110 ENGRI1xxx _ _",
        "MATH2940 PHYS2213 ENGRD2110/CS2110 CS2800 _",
        "ENGRD2xxx CHEM2080+CHEM2081 CS3110 CS3700|CS3780 _",
        "_ _ CS3410|CS3420|ECE3140 _ _",
        "_ _ CS4820 _ _", "_ _ CS4410|CS4414 _ _", "_ _ _ _",
        "11>21 11>22 11>23 13>33 21>31 21>32 22>32 22~23 33>43 34=43 34>44 33>53 43>63 53>73",
    ),
    "Earth-Cli-Sci-ECS": (
        "MATH1910 CHEM2090+CHEM2091 ENGRI1xxx _ _",
        "MATH1920 PHYS1112 PHYS1110 CS111x _ _",
        "MATH2930 PHYS2213 EAS2250 ENGRD2xxx _",
        "MATH2940 CHEM2080+CHEM2081 _ _ _",
        "_ _ _ ENGRD2xxx _", "_ _ _ _ _", "_ _ _ _ _", "_ _ _ _ _",
        "11>21 11>22 11>23 12>42 21>31 21>32 21>41 22>32 22~23",
    ),
    "Elec-Comp-Eng-ECE": (
        "CHEM2090+CHEM2091 MATH1910 ENGRI1xxx _ _",
        "PHYS1112 PHYS1110 MATH1920 CS111x _ _",
        "PHYS2213 MATH2930 ECE2100/ENGRD2100 ECE2300/ENGRD2300 _",
        "PHYS2214 MATH2940 ENGRD2xxx ECE2720/ENGRD2720 _",
        "_ _ _ _ _", "_ _ _ _ _", "_ _ _ _", "_ _ _ _",
        "12>21 12>22 12>23 21~22 21>31 23>31 23>32 23>42 24>34 31>41 31=33 32=33 42=44",
    ),
    "Eng-Phys-EP": (
        "MATH1910 CHEM2090+CHEM2091 ENGRI1xxx _ _",
        "MATH1920 PHYS1112|PHYS1116 PHYS1110 CS111x _ _",
        "MATH2940 PHYS2213|PHYS2217 _ ENGRD2xxx _",
        "MATH2930 PHYS2214|PHYS2218+PHYS2210 _ AEP3200 AEP3630",
        "AEP3330 AEP4200 AEP3610 _ _",
        "AEP3550 _ ?AEP3620 _ _", "?AEP3560 AEP4230 _ PHYS4410 _", "?AEP4340 _ _ _ _",
        "11>21 11>22 11>23 21>31 21>32 21>41 22>32 22~23 32>42 41=44 42>52 44>52 61>71",
    ),

    "Env-Eng-ENVE": (
        "CS111x MATH1910 CHEM2090+CHEM2091|CHEM2070+CHEM2071 _ _",
        "ENGRI1xxx MATH1920 PHYS1112 PHYS1110 _ _",
        "BEE2510/ENGRD2510 MATH2930 PHYS2213 ENGRD2xxx _",
        "BEE2220 MATH2940 CHEM1570|CHEM3570|CHEM3530 CEE3510 ENGRD3200",
        "CEE3040 _ _ CEE3310 _", "_ _ CEE3230 _ _", "_ _ BEE4750 _ _", "_ _ _ _ _",
        "12>22 12>23 12>24 13>43 22>32 22>33 22>42 23>33 23~24 31>41 42=45 51>63",
    ),
    "Indep-IM": (
        "CHEM2090+CHEM2091 MATH1910 ENGRI1xxx _ _",
        "PHYS1112 PHYS1110 MATH1920 CS111x _ _",
        "PHYS2213 MATH2930|MATH2940 ENGRD2xxx ENGRD2xxx _",
        "_ _ _ _ _", "_ _ _ _ _", "_ _ _ _ _", "_ _ _ _ _", "_ _ _ _",
        "12>21 12>22 12>23 21>31 21~22 23>31 23>32",
    ),
    "Inform-Sys-Tech-ISST": (
        "CHEM2090+CHEM2091 MATH1910 CS111x _ _",
        "PHYS1112 PHYS1110 MATH1920 ENGRI1xxx _ _",
        "PHYS2213 MATH2940 ENGRD2700 INFO2850 INFO2450",
        "PHYS2214 INFO1300 ENGRD2110/CS2110 INFO1200|INFO1260 CS2800",
        "_ ORIE3500 _ _ _", "_ ORIE3120 _ _ _", "_ _ _ _ _", "_ _ _ _ _",
        "12>21 12>22 12>23 13>43 21>31 21~22 23>31 23>32 23>33 31>41 33>52 33>62",
    ),

    "Mat-Sci-Eng-MSE": (
        "MATH1910 CHEM2090+CHEM2091 ENGRI1xxx _ _",
        "MATH1920 PHYS1112 PHYS1110 CS111x _ _",
        "MATH2930 PHYS2213 ENGRD2xxx ENGRD2xxx _",
        "MATH2940 MSE2010 MSE2060 MSE2020 MSE2030 MSE2110 _",
        "MSE3030 MSE3040 MSE3110 ?MSE3050|MSE4020 _",
        "_ _ _ _ _", "MSE4070 ?MSE4020|MSE3050 MSE4030|MSE4050 _ _", "MSE4072|MSE4060 _ _ _ _ _",
        "11>21 11>22 11>23 21>31 21>41 22>32 22~23 45>51 45>52 73>81",
    ),
    "Mech-Eng-ME": (
        "MATH1910 CHEM2090+CHEM2091 ENGRI1xxx _ _",
        "MATH1920 PHYS1112 PHYS1110 CS111x _ _",
        "MATH2930 PHYS2213 ENGRD2020 ENGRD2210 _",
        "MATH2940 MAE2030 MAE2250 _ _",
        "MAE3260 MAE3270 MAE3230 _ _",
        "MAE3780|ECE2100/ENGRD2100|PHYS3360 PHYS2214 MAE3240 _ _",
        "_ MAE4300 MAE4272 _ _", "_ MAE4xx1 _ _ _",
        "11>21 11>22 11>23 21>31 21>32 21>41 22>32 22~23 22>33 31>42 33>42 33>43 "
        "41>51 41>52 42>51 42>53 53>63 63>73 72=82",
    ),
    "Oper-Res-Eng-ORE": (
        "CHEM2090+CHEM2091 MATH1910 ENGRI1xxx _ _",
        "PHYS1112 PHYS1110 MATH1920 CS111x _ _",
        "PHYS2213 MATH2940 ENGRD2700 ENGRD2110 _",
        "PHYS2214 MATH2930|MATH3040|CS2800 ORIE3120 _",
        "ORIE3300 ORIE3500 ORIE3150 _ _",
        "ORIE3310 ORIE3510 _ _", "_ _ ORIE4580 _ _", "_ _ _ _ _",
        "12>21 12>22 12>23 21>31 21~22 23>31 23>32 23>33 24>34 31>41 32>51 33=43 "
        "33>52 34>73 51>61 52>62 52=73",
    ),
}


def slot(token):
    if token == "_":
        return None
    # alternatives -> combinations -> same-box names separated by a slash
    options = []
    for item in token.removeprefix("?").split("|"):
        bundle = []
        for atom in item.split("+"):
            variants = []
            for code in atom.split("/"):
                m = re.fullmatch(r"([A-Z]+)(\d[\dx]{3})", code)
                require(m, "unrecognized chart token")
                variants.append(m[1] + " " + m[2])
            bundle.append(variants)
        options.append(bundle)
    return {"options": options, "review": token.startswith("?")}


def parse(name):
    *periods, arrows = CHARTS[name]
    graph = []
    labels = {">": "requires", "=": "prior_or_concurrent", "~": "usually_together"}
    for arrow in arrows.split():
        a, b = int(arrow[:2]), int(arrow[-2:])
        graph.append([a, b, labels[arrow[2]]])
    return {"semesters": [[slot(c) for c in p.split()] for p in periods], "selected_arrows": graph}


def chart_pages(cache, programs):
    for index, title, url in links(cache, "flowcharts"):
        key = Path(url).stem
        raw = local(cache, url).read_bytes()
        require(digest(raw) == IMAGES[key], "flowchart revised, fresh visual review required")
        subject = title.removesuffix(" flowchart").removesuffix(" (ISST)")
        program, = [p for p in programs if p["name"].removesuffix(" (" + p["degree"] + ")") == subject]
        yield {"title": subject, "program_id": program["program_id"], "url": url, "sha256": IMAGES[key],
               "at": index, "entry": "Fall 2026", "year": None, **parse(key)}


def chart_counts(charts):
    result = {"semesters": 0, "positions": 0, "positions_with_code": 0, "positions_with_choices": 0,
              "positions_with_combination": 0, "positions_with_multiple_labels": 0, "named_labels": 0,
              "patterns": 0, "requires": 0, "prior_or_concurrent": 0, "usually_together": 0}
    for chart in charts:
        key = Path(chart["url"]).stem
        require(chart["sha256"] == IMAGES[key] and all(chart[k] == v for k, v in parse(key).items()),
                "diagram transcription mismatch")
        require(len(chart["semesters"]) == 8, "diagram semester count")
        for i, period in enumerate(chart["semesters"], 1):
            result["semesters"] += 1
            result["positions"] += len(period)
            for cell in filter(None, period):
                result["positions_with_code"] += 1
                result["positions_with_choices"] += int(len(cell["options"]) > 1)
                result["positions_with_combination"] += int(any(len(b) > 1 for b in cell["options"]))
                result["positions_with_multiple_labels"] += int(any(
                    len(a) > 1 for b in cell["options"] for a in b))
                for b in cell["options"]:
                    for atom in b:
                        for code in atom:
                            result["patterns" if "x" in code else "named_labels"] += 1
        for first, second, label in chart["selected_arrows"]:
            result[label] += 1
            for pos in (first, second):
                require(chart["semesters"][pos // 10 - 1][pos % 10 - 1], "empty arrow endpoint")
            require(first // 10 <= second // 10 if label == "prior_or_concurrent"
                    else first // 10 == second // 10 if label == "usually_together"
                    else first // 10 < second // 10, "arrow timing needs review")
    return result
