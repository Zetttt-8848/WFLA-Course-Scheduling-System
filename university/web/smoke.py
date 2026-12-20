"""Exercise a local desk without a running socket. Use --all for every preset."""
import argparse
from collections import Counter
from . import service
from .exports import download
from .projection import board
from .verify import verify
from ..campus.protocol import digest
from ..exchange import export_xlsx


def presets():
    catalog=service.catalog()
    for item in catalog["public"]:
        yield dict(kind="published",key=item["key"],case=item["case"],method="coverage")
    for school in catalog["schools"]:
        yield dict(kind="panel",key=school["key"])
    for demo in catalog["demos"]:
        yield dict(kind="example",key=demo["key"])


def smoke(full):
    chosen=set()
    counts=Counter()
    for spec in presets():
        family=spec["kind"]
        if not full and family=="panel" and family in chosen:
            continue
        if not full and family=="published" and spec["case"]!="base":
            continue
        chosen.add(family)
        state=service.select_builtin(spec)
        view=board(state)
        workbook=export_xlsx(state["doc"])
        reloaded=service.upload(workbook)
        checked=verify(download(state,"bundle.zip"))
        if not (digest(reloaded["doc"])==digest(state["doc"]) and checked["pass_95"] is None and
                checked["N"]==len(view["students"])==view["meta"]["N"] and
                checked["K"]==sum(p["complete"] for p in view["students"])==view["stats"]["K"] and
                checked["hard_violations"]==0):
            raise ValueError("Inconsistent input, display or output",spec)
        counts[family]+=1
        print(f'{family} {spec["key"]} {view["scenario"]} {checked["K"]}/{checked["N"]}',flush=True)
    if chosen!={"example","panel","published"}:
        raise ValueError("Missing test family")
    return counts


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--all",action="store_true",help="Check every school and sample condition")
    print(dict(smoke(cli.parse_args().all)))
