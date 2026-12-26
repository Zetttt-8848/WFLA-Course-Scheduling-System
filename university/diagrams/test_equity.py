from .equity_ledger import records,worksheets,inputs,progress_rows


def test_frozen_minimum_and_identified_harm():
    src=inputs()[2]
    rows=list(records())
    assert len(rows)==len(src)==8
    for r in rows:
        old=src[r["case"]]["summary"]
        p=r["comparison"]
        assert r["summary"]["K"]==old["K"] and r["summary"]["required_met"]>=old["required_met"]
        assert p["optimal"] and p["counts"]["gained"]==p["counts"]["lost"]
        assert not p["retaining_all_can_improve"]
    result={r["case"]:r["comparison"] for r in rows}
    assert result["below"]["minimum"]=="1187/1250" and result["below"]["below"]==11
    assert result["at"]["minimum"]=="19/20" and result["at"]["below"]==0
    assert result["joint"]["paired"]["student"]["paired"]["peak"]["worse"]==72
    assert result["joint"]["paired"]["instructor"]["paired"]["peak"]["worse"]==1
    assert len(list(progress_rows()))==16
    for sheet in worksheets(rows,src).values():
        assert all(len(r)==len(sheet[0]) for r in sheet)
