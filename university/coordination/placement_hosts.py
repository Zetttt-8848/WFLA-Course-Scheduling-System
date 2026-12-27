"""Keep the original per-run system profiles alongside the compact placement archive."""
from __future__ import annotations

import argparse
from pathlib import Path
import re

from ..campus.protocol import digest
from .oracle import require
from .placement_ledger import ARCHIVE, unpack, validate
from .study import read, store

HOSTS = Path(__file__).with_name("placement-hosts.json")
SAFE_FIELDS = {"system", "os_release", "machine", "logical_cpus", "python", "ortools",
               "code_sha256", "commit", "dirty", "coordination_sha256"}


def check_profile(profile):
    require(set(profile) == SAFE_FIELDS, "Review host profile schema before export")
    require(profile["system"] in ("Windows", "Linux", "Darwin") and
            profile["machine"] in ("AMD64", "x86_64", "ARM64", "aarch64", "arm64", "i386", "i686"),
            "Unexpected system or architecture metadata")
    require(re.fullmatch(r"[0-9][0-9a-zA-Z._+-]{0,63}", profile["os_release"]) and
            all(re.fullmatch(r"\d+(?:\.\d+){1,4}", profile[name]) for name in ("python", "ortools")) and
            type(profile["logical_cpus"]) is int and 0 < profile["logical_cpus"] <= 65536,
            "Unexpected platform metadata")
    require(all(re.fullmatch(r"[0-9a-f]{64}", profile[name]) for name in
                ("code_sha256", "coordination_sha256")) and
            (profile["commit"] is None or re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", profile["commit"]))
            and type(profile["dirty"]) in (bool, type(None)), "Incorrect source provenance")


def export(folder, archive):
    """Extract only observed, non-identifying profiles. Never inspect the current host."""
    validate(archive)
    hosts, records = {}, []
    for item in archive["results"]:
        info = item["info"]
        key = info["name"] + "." + info["method"]
        raw = read(folder / "records" / (key + ".json"))
        profile = raw["result"].get("environment")
        if profile is not None:
            check_profile(profile)
            hosts[digest(profile)] = profile
        else:
            require(item["result"]["completion_status"] == "missing_reference", "Missing trial environment")
        records.append(dict(case=key, profile=digest(profile) if profile else None, raw=digest(raw)))
    return dict(id=archive["id"], profiles=hosts, observations=records, pass_95=None,
                note="Recorded during a shared development session. HEAD can change across runs. "
                     "The dirty flag covers the campus package and policy entry point only. "
                     "Use source digests to identify the methods and do not infer repository-wide cleanliness.")


def verify(hosts, archive):
    validate(archive)
    require(hosts["id"] == archive["id"] and hosts["pass_95"] is None, "Different run family")
    profiles = hosts["profiles"]
    for key, profile in profiles.items():
        check_profile(profile)
        require(digest(profile) == key, "Invalid host record")
    used = set()
    for item, row in zip(archive["results"], hosts["observations"], strict=True):
        info = item["info"]
        require(row["case"] == info["name"] + "." + info["method"], "Incorrect case pairing")
        result = unpack(item)
        if row["profile"]:
            result["environment"] = profiles[row["profile"]]
            used.add(row["profile"])
        else:
            require(item["result"]["completion_status"] == "missing_reference", "Missing system profile")
        require(row["raw"] == digest(dict(info=info, result=result)), "Cannot reconstruct raw checkpoint")
    require(used == profiles.keys(), "Unused profiles")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("export", "verify"))
    cli.add_argument("--from-dir", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--hosts", type=Path, default=HOSTS)
    args = cli.parse_args()
    record = read(args.archive)
    if args.operation == "export":
        if not args.from_dir:
            cli.error("--from-dir is required for export")
        observations = export(args.from_dir, record)
        verify(observations, record)
        store(args.hosts, observations)
    else:
        observations = read(args.hosts)
        verify(observations, record)
    print("Raw checkpoints matched", len(observations["observations"]), "across", len(observations["profiles"]),
          "recorded profiles.")
