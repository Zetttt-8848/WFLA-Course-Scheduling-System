"""Compare an older catalog field convention without adding any matches to the main screen."""
from __future__ import annotations

import re

from ....verify import require
from ...reach15 import fall
from .. import index

SOURCE = "https://itservices.usc.edu/files/2013/11/2.RNR_.D.CATALOG_20120627.pdf#page=3"


def candidate(number):
    """Limit this counterfactual to the L and g attributes seen in these samples."""
    code = number.upper()
    match = re.fullmatch(r"(\d{3}[ABCD]?)[LG]", code)
    return match[1] if match else code


def probe(lines):
    _, archive = fall.archive()
    def sections(code):
        return [r["section"] for r in archive.get("ARCH "+code,{}).get("rows",[])]
    base = [(row["degree"],row["year"],row["semester"],row["course"]["printed"],
             row["course"]["index_number"]) for row in lines if row["course"]]
    base.extend(("BSA+IT",row["year"],row["semester"],row["printed"],row["index_number"])
                for row in index.verify()["courses"])
    require(len(base) == 67, "scope of the historical comparison changed")
    observations = []
    for degree,y,s,number,school_number in base:
        key = number.upper()
        legacy = candidate(number)
        observations.append(dict(degree=degree,year=y,semester_ordinal=s,printed=number,
                                 exact_sections=" | ".join(sections(key)),historical_candidate=legacy,
                                 hypothetical_sections=" | ".join(sections(legacy)),
                                 school_index_number=school_number,
                                 historical_index_candidate=candidate(school_number) if school_number else None,
                                 official_equivalence=None,permission=None,pass_95=None))
    return observations
