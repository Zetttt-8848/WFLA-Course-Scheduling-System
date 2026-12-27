"""Every narrative, chart and embedded cell must remain tied to both frozen releases."""
from __future__ import annotations

from copy import deepcopy
import json
import re
from xml.etree import ElementTree

import pytest

from .data import build, check_flow, verify
from .__main__ import files, PUBLIC, read_public


@pytest.fixture(scope="module")
def display():
    return read_public()


def test_embedded_matches_all_studies(display):
    assert verify(display)=="cce78325734fd8daf24c27df97c98c8684a179a349efea9b6dfbca081d5ce210"
    assert build()==display
    assert all((PUBLIC/p).read_text("utf8")==output for p,output in files(display).items())
    assert len(display["budgets"])==10
    for k,v in display["graphs"].items():
        assert (v["lower"],v["upper"])==((24,31) if k=="joint" else (15,21))
        for row in v["paired"].values():
            for cell in row.values():
                x=check_flow(cell)
                assert x["changed"]+x["shared"]+x["always_clear"]==cell["people"]


def test_numbers_and_closed_surface(display):
    page=files(display)
    for name,src in page.items():
        if name.endswith(".svg"):
            root=ElementTree.fromstring(src)
            assert root.attrib["role"]=="img" and "script" not in src.lower()
        if name.endswith(".html"):
            assert "connect-src 'none'" in src and "script-src 'sha256-" in src
            assert '<script src' not in src and '<iframe' not in src and '@@' not in src
            keys=re.findall(r' id="([^"]+)"',src.split('<script type=')[0])
            assert len(set(keys))==len(keys)
            paths=re.findall(r'<a href="https://github.com/[^"]+/codex/top40-undergrad-scheduling/([^"]+)"',src)
            assert len(paths)>=7 and all((PUBLIC.parent/p).is_file() for p in paths)
    obj=json.dumps(display)
    for name in ('student_id','class_id','assignments','baskets','student_ids','student_keys','sections'):
        assert '"'+name+'":' not in obj
    assert check_flow(display["graphs"]["joint"]["paired"]["20"]["any"]) == dict(
        shared=636,changed=233,always_clear=21182,net=13)
    assert check_flow(display["graphs"]["bracket"]["paired"]["20"]["any"])["net"]==0


@pytest.mark.parametrize("fault",["N","pass_95","pairs","after","loads","classes","removal","tag"])
def test_changed_evidence_fails(display,fault):
    item=deepcopy(display)
    first=item["graphs"]["joint"]
    row=first["paired"]["20"]["1-3"]
    if fault in ("N","pass_95"):
        item[fault]=True
    elif fault=="pairs":
        row["pairs"][0]+=2
    elif fault=="after":
        row["lost"]+=1
    elif fault=="loads":
        first["probes"][-1]["registrations"][0]+=1
    elif fault=="classes":
        first["probes"][0]["classes"].pop()
    elif fault=="tag":
        item["provenance"]["second"]=item["provenance"]["first"]
    else:
        item["removal"].pop("greedy/8")
    with pytest.raises(ValueError):
        verify(item)
