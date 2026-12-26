"""The local JSONL, published chunks and manifest describe a single ordered stream."""
import json

import pytest

from .ledger import SIZE,write,compare,verified,lines


def test_multiple_chunks_round_trip_without_reordering(tmp_path):
    stream="".join(json.dumps({"n":i,"term":"秋"},ensure_ascii=False)+"\n" for i in range(SIZE+3))
    folder=tmp_path/"data"
    one=tmp_path/"local.jsonl"
    write(stream,folder,one)
    compare(stream,folder)
    assert one.read_text("utf8")==stream
    assert len(verified(folder))==2
    assert [json.loads(line)["n"] for line in lines(folder)]==list(range(SIZE+3))
    with pytest.raises(ValueError):
        compare(stream+stream,folder)
    second=folder/"part-0002.jsonl"
    second.write_text(second.read_text("utf8").replace("秋","春"),encoding="utf8")
    with pytest.raises(ValueError,match="chunk"):
        verified(folder)
    write(stream,folder,None)
    ix=folder/"index.json"
    data=json.loads(ix.read_text("utf8"))
    data["parts"].reverse()
    ix.write_text(json.dumps(data),encoding="utf8")
    with pytest.raises(ValueError,match="misordered"):
        verified(folder)


def test_extra_or_missing_files_never_silently_excluded(tmp_path):
    write("{}\n",tmp_path,None)
    extra=tmp_path/"unrecognized.jsonl"
    extra.write_text("{}\n",encoding="utf8")
    with pytest.raises(ValueError,match="unexpected"):
        verified(tmp_path)
    with pytest.raises(ValueError,match="review"):
        write("{}\n",tmp_path,None)
    assert extra.is_file()
