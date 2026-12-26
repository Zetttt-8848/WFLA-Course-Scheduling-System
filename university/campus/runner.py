"""Freeze, solve, replay, then serialize evidence. Personal inputs stay local."""
from __future__ import annotations
from datetime import datetime, timezone
from functools import lru_cache
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import monotonic

from .audit import audit
from .protocol import digest, freeze, score, seal
from .schema import validate, Invalid
from .solver import solve

ROOT=Path(__file__).resolve().parents[2]


def read(path):
    def unique(pairs):
        out={}
        for key,value in pairs:
            if key in out:
                raise Invalid("Duplicate JSON key "+key)
            out[key]=value
        return out
    def invalid(v):
        raise Invalid("Non-finite JSON value "+v)
    return json.loads(Path(path).read_text("utf-8-sig"),object_pairs_hook=unique,parse_constant=invalid)


def save(path,value,*,pretty=False):
    dest=Path(path)
    dest.parent.mkdir(exist_ok=True,parents=True)
    body=json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2 if pretty else None,
                    separators=None if pretty else (",",":"))+"\n"
    with dest.open("x",encoding="utf-8",newline="\n") as f:
        f.write(body)


def peak_mib():
    """OS process high-water mark. Includes imports and earlier jobs in a reused process."""
    if sys.platform=="win32":
        import ctypes as c
        from ctypes.wintypes import DWORD,HANDLE,BOOL
        class Mem(c.Structure):
            _fields_=[("cb",DWORD),("faults",DWORD)]+[(key,c.c_size_t) for key in
                      ("peak","working","paged_peak","paged","nonpaged_peak","nonpaged","page","page_peak")]
        buf=Mem()
        buf.cb=c.sizeof(buf)
        current=c.windll.kernel32.GetCurrentProcess
        current.restype=HANDLE
        lookup=c.windll.psapi.GetProcessMemoryInfo
        lookup.argtypes=[HANDLE,c.POINTER(Mem),DWORD]
        lookup.restype=BOOL
        if lookup(current(),c.byref(buf),buf.cb):
            return buf.peak/(1024**2)
    else:
        import resource
        n=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return n/(1024**2 if sys.platform=="darwin" else 1024)
    return None


@lru_cache(maxsize=1)
def environment():
    """No host/user names or absolute source paths in the reproducibility record."""
    def git(*args):
        try:
            return subprocess.check_output(["git",*args],cwd=ROOT,stderr=subprocess.DEVNULL,
                                           timeout=5,text=True).strip()
        except (OSError,subprocess.SubprocessError):
            return None
    package=Path(__file__).parent
    files=[p for p in package.glob("*.py") if not p.name.startswith("test_")]
    files+=[package/"preregistration.json",package.parent/"policies"/"__init__.py"]
    code={f.relative_to(ROOT).as_posix():f.read_text("utf8") for f in sorted(files)}
    dirty=git("status","--porcelain","--","university/campus","university/policies/__init__.py")
    return dict(system=platform.system(),os_release=platform.release(),machine=platform.machine(),
                logical_cpus=os.cpu_count(),python=platform.python_version(),ortools=version("ortools"),
                code_sha256=digest(code),commit=git("rev-parse","HEAD"),dirty=bool(dirty) if dirty is not None else None)


def signpost(doc,manifest,raw,*,affected=(),recovery_ok=True,required=True):
    """Check the decoded candidate independent of every solver claim, before scoring.

    The public toolkit never certifies real_full from self-attestation. It can
    report local evidence only. A true release needs a separate authorized review.
    """
    if manifest!=freeze(doc,variant=manifest["variant"]):
        raise Invalid("Registration changed")
    plan=raw["plan"]
    if plan is None:
        return None,dict(hard_violations=None,N=manifest["N"],K=None,threshold_met=None,
                         pass_95=None,status=raw["status"].lower())
    a=audit(doc,plan,manifest,affected)
    if "outcomes" not in a:
        return a,dict(hard_violations=a["hard_violations"],N=manifest["N"],K=None,threshold_met=False,
                      pass_95=None,status="invalid")
    if len(a["outcomes"])!=manifest["N"] or sorted(a["outcomes"])!=manifest["member_ids"]:
        raise Invalid("Incomplete audit ledger")
    earned=sum(v["complete"] is True for v in a["outcomes"].values())
    if earned!=a["K"] or a["N"]!=manifest["N"]:
        raise Invalid("Totals disagree with individual audit")
    actual=raw.get("peak_mib")
    limits=manifest["limits"]
    within=(actual is not None and 0<actual<=limits["memory_mib"] and raw["workers"]<=limits["workers"]
            and raw["memory_mib"]<=limits["memory_mib"])
    passed=score(a["K"],a["N"],hard=a["hard_violations"],valid=a["valid"],
                 candidate_s=raw["candidate_s"],limit_s=limits["seconds"],within_memory=within,
                 full_evidence=False,recovery_ok=recovery_ok,required=required)
    if doc["evidence_type"]=="real_full":
        passed.update(status="unverified",pass_95=None)
    fields=("K","N","hard_violations","required","required_met","required_rate","primary_rate",
            "alternative_rate","first_choices","approved_alternatives","choice_total","open_count",
            "teachers_used","candidate_sections")
    return a,{**{key:a[key] for key in fields},**passed,"within_memory":within,
              "groups_below":sum(not g["threshold_met"] for g in a["groups"]),
              "worst":a["groups"][0] if a["groups"] else None}


def execute(doc,*,mode="coverage",variant="development",manifest=None,seconds_left=None,**config):
    validate(doc)
    m=freeze(doc,variant=variant)
    if manifest is not None and m!=manifest:
        raise Invalid("Frozen registration and experiment differ")
    meta=environment()
    started=datetime.now(timezone.utc).isoformat()
    limits=m["limits"].copy()
    if seconds_left is not None:
        limits["seconds"]=max(0,min(limits["seconds"],seconds_left))
    if mode=="exchange":
        from .exchange import solve as exchange
        if not config.get("before") or set(config)-{"before","protect"}:
            raise Invalid("A checked prior allocation and optional protection are required")
        raw=exchange(doc,seed=m["seed"],**limits,**config)
    elif mode in ("retime","rest"):
        from .retime import solve as retime
        if not config.get("before") or set(config)-{"before","weights"}:
            raise Invalid("A checked existing timetable and optional weights are required for retiming")
        raw=retime(doc,seed=m["seed"],**limits,rest=mode=="rest",**config)
    else:
        raw=solve(doc,mode=mode,seed=m["seed"],**limits,**config)
    raw["peak_mib"]=peak_mib()
    before_check=monotonic()
    results,status=signpost(doc,m,raw,affected=config.get("affected",()))
    if mode=="exchange" and results and results["valid"]:
        from .exchange import verify as verify_exchange
        raw["exchange_audit"]=verify_exchange(doc,config["before"],raw["plan"],
                                        protect=config.get("protect",False),review=results)
    if mode=="rest" and results and results["valid"]:
        from .rest import losses
        from .metrics import measure
        if next(losses(measure(doc,audit(doc,config["before"])),measure(doc,results)),None):
            raise Invalid("Fixed-roster schedule violated an individual rest limit")
    return dict(manifest=m,solver=raw,audit=results,summary=status,environment=meta,
                started_utc=started,audit_s=monotonic()-before_check)


def write_run(folder,doc,*,variant="development",**options):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=False)
    validate(doc)
    frozen=seal(doc,folder/"manifest.json",variant)
    save(folder/"instance.json",doc)
    bundle=execute(doc,variant=variant,manifest=frozen,**options)
    raw=bundle["solver"]
    if raw["plan"]:
        save(folder/"timetable.json",raw["plan"])
    if bundle["audit"]:
        save(folder/"review.json",bundle["audit"])
    summary={k:v for k,v in bundle.items() if k not in ("solver","audit","manifest")}
    summary["solver"]={k:v for k,v in raw.items() if k!="plan"}
    summary["hashes"]={k:digest(bundle[k]) for k in ("manifest","audit")}
    summary["hashes"]["plan"]=digest(raw["plan"])
    save(folder/"run.json",summary,pretty=True)
    return summary


def verify_run(folder):
    folder=Path(folder)
    report=read(folder/"run.json")
    doc=read(folder/"instance.json")
    manifest=read(folder/"manifest.json")
    plan=read(folder/"timetable.json") if (folder/"timetable.json").exists() else None
    review,status=signpost(doc,manifest,{**report["solver"],"plan":plan})
    if (report["hashes"]!={"manifest":digest(manifest),"audit":digest(review),"plan":digest(plan)}
            or status!=report["summary"] or review is not None and digest(read(folder/"review.json"))!=digest(review)):
        raise Invalid("Disagreement between assignment, input or recorded results")
    return status
