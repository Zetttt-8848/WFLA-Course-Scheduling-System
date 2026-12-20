"""Input integrity and scope. No experimental result is used to build these cohorts."""
from .run import register,INPUTS,read,indexed
from .profile import generate
from ..campus.audit import audit
from ..campus.protocol import digest,freeze


def test_public_input_fingerprints_and_reference_resources():
    assert read(INPUTS)==register()
    for key in ("rice.edu","gatech.edu"):
        d=generate(key)
        # Resource-only reconstruction. No claim about student feasibility.
        ref=dict(open=d["published"],assignments={p["id"]:{} for p in d["students"]},input_hash=digest(d))
        checked=audit(d,ref)
        assert checked["valid"] and checked["K"]==0
        assert d["evidence_type"]=="public_simulation" and d["provenance"]["partial"]


def test_shared_classes_and_reserved_admission_are_not_counted_twice():
    d=generate("rice.edu")
    assert len(d["students"])==195
    assert [s["reserves"]["FA26"] for s in d["sections"] if s["course"]=="COMP 140"]==[60,59,60,60]
    assert sum("FA26" in p["tags"] for p in d["students"])==45
    assert sum(p["year"]=="1" for p in d["students"])>45
    assert "13099" not in d["published"]
    assert next(s for s in d["sections"] if s["id"]=="12970")["occupied"]==10
    assert len(next(s for s in d["seat_pools"] if s["capacity"]==153)["sections"])==9
    assert freeze(d)["demand_hash"]==freeze(generate("rice.edu","shared_outside"))["demand_hash"]


def test_atlanta_has_both_required_components_and_no_inferred_grade():
    d=generate("gatech.edu")
    assert d["provenance"]["linked_pairs"]==21
    assert len(d["students"])==116
    assert all(c["components"]==["LEC","STUDIO"] for c in d["courses"])
    assert all(s["link"]==s["course"]+"/"+s["link"].split("/")[-1] for s in d["sections"])
    assert freeze(d)["demand_hash"]==freeze(generate("gatech.edu","delay"))["demand_hash"]


def test_indexed_panels_publish_no_real_gate():
    for obj,rows in indexed():
        assert len(rows)==len(obj["certificates"])
        assert len({r["N"] for r in rows})==1
        assert all(r["pass_95"] is None and r["evidence_type"]=="public_simulation" for r in rows)
