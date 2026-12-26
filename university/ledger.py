"""The one progress table, stored in ordered chunks and verified before use."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).with_name("ledger_data")
COMBINED=ROOT.parent/"progress.jsonl"
SIZE=2048


def stamp(content):
    return sha256(content.encode("utf-8")).hexdigest()


def layout(text):
    if not text.endswith("\n") or "\r" in text:
        raise ValueError("Expected LF terminated JSON Lines")
    rows=text.splitlines(keepends=True)
    if any(not x.strip() for x in rows):
        raise ValueError("Empty entry")
    parts={}
    chunks=[]
    for i in range(0,len(rows),SIZE):
        name=f"part-{i//SIZE+1:04d}.jsonl"
        body="".join(rows[i:i+SIZE])
        parts[name]=body
        chunks.append(dict(file=name,first=i+1,last=min(i+SIZE,len(rows)),sha256=stamp(body)))
    manifest=dict(format=1,rows=len(rows),sha256=stamp(text),parts=chunks)
    return parts,json.dumps(manifest,indent=2,ensure_ascii=False)+"\n"


def files(folder):
    return {p.name for p in folder.glob("*.jsonl")}


def replace_if_changed(path,text):
    if not path.exists() or path.read_text("utf8")!=text:
        path.write_text(text,encoding="utf8",newline="\n")


def write(text,folder=ROOT,combined=COMBINED):
    parts,index=layout(text)
    folder.mkdir(parents=True,exist_ok=True)
    extra=files(folder)-parts.keys()
    if extra:
        raise ValueError("Old or unexpected ledger chunks, review before replacing: "+str(sorted(extra)))
    for name,body in parts.items():
        replace_if_changed(folder/name,body)
    replace_if_changed(folder/"index.json",index)
    if combined is not None:
        replace_if_changed(combined,text)


def verified(folder=ROOT):
    """Validate filenames independently of the manifest before opening any chunk."""
    index=(folder/"index.json").read_text("utf8")
    metadata=json.loads(index)
    parts=metadata["parts"]
    expected=[f"part-{i+1:04d}.jsonl" for i in range(len(parts))]
    if not parts or set(expected)!=files(folder) or [p["file"] for p in parts]!=expected:
        raise ValueError("Missing, unexpected or misordered ledger part")
    blocks=[]
    count=0
    digest=sha256()
    for i,(name,info) in enumerate(zip(expected,parts,strict=True)):
        content=(folder/name).read_text("utf8")
        n=content.count("\n")
        if (info!={"file":name,"first":count+1,"last":count+n,"sha256":stamp(content)}
                or not 1<=n<=SIZE or (i<len(parts)-1 and n!=SIZE) or not content.endswith("\n")):
            raise ValueError("Corrupt ledger chunk "+name)
        blocks.append(content)
        digest.update(content.encode("utf8"))
        count+=n
    if metadata!={"format":1,"rows":count,"sha256":digest.hexdigest(),"parts":parts}:
        raise ValueError("Wrong ledger checksum or dimensions")
    return blocks


def lines(folder=ROOT):
    for block in verified(folder):
        yield from block.splitlines()


def compare(output,folder=ROOT):
    if "".join(verified(folder))!=output:
        raise ValueError("Run python -m university.progress to regenerate the checked table")


if __name__=="__main__":
    data="".join(verified())
    replace_if_changed(COMBINED,data)
    print(data.count("\n"),"rows",stamp(data))
