from .transfer_ledger import progress_rows,records,worksheets,deterioration


def test_service_preservation_is_not_individual_protection():
    result={x["case"]:x for x in records()}
    assert len(result)==8
    for row in result.values():
        p=row["comparison"]
        s=row["summary"]
        assert row["raw"]["complete_search"] and p["optimal"] and s["pass_95"] is None
        assert row["strict"]["changed"]==0
        assert p["counts"]["gained"]==p["counts"]["lost"]
        for role in ("student","instructor"):
            assert deterioration(p,role,"peak")==0
    assert result["at"]["comparison"]["counts"]["lost"]==242
    assert result["at"]["comparison"]["minimum"]=="19/20"
    below=result["below"]["comparison"]
    assert below["minimum"]=="1187/1250" and below["below"]==5 and below["counts"]["lost"]==125
    mid=result["mid"]["comparison"]
    assert (mid["prior_below"],mid["below"])==(5,8)
    assert result["joint"]["raw"]["exchange_audit"]["changed"]==0
    assert len(list(progress_rows()))==8
    for sheet in worksheets().values():
        assert all(len(r)==len(sheet[0]) for r in sheet)
