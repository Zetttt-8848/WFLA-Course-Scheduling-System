"""Compare independent releases using stable program IDs and immutable input denominators."""
from __future__ import annotations

import argparse
from copy import deepcopy
from functools import cached_property
from pathlib import Path

from ...model import BASE, packed, read_json, write_json
from ...verify import require


class Ledger:
    def __init__(self, baseline, modules, version, snapshot, additions):
        self.parent, self.modules = baseline, modules
        self.version, self.snapshot = version, snapshot
        self.additions = additions
        self.metrics = self.parent.METRICS
        self.evidence, self.named, self.sample, self.year, self.four = self.metrics

    @cached_property
    def _info(self):
        info = deepcopy(self.parent.provenance())
        for module in self.modules:
            for row in module.progress_rows():
                info[row["school_id"]]["supplements"].append(
                    {"period": row["term"], "artifact": row["artifact_path"]})
        return info

    def provenance(self):
        return self._info

    def school_rows(self, item):
        old, support = self.parent.school_rows(item)
        observed = set()

        def add(metric, pid, source):
            require(metric in self.metrics and pid in item.programs and source.startswith("https://"),
                    "invalid supplementary evidence")
            for m in {self.evidence, metric}:
                support[m][pid].add(source)
                observed.add(m)

        layers = self.additions(item.school, add, observed)
        if not layers:
            require(not observed, "unattributed observation")
            return old, support
        counts = {}
        for metric in self.metrics:
            require(support[metric].keys() <= item.programs.keys(), "missing directory claim")
            checked = metric in observed or old["counts"][metric] is not None
            counts[metric] = len(support[metric]) if checked else None
            require((counts[metric] or 0) >= (old["counts"][metric] or 0), "coverage regression")
        require(support[self.four].keys() <= support[self.year].keys() <= support[self.sample].keys()
                <= support[self.evidence].keys() and support[self.named].keys() <= support[self.evidence].keys(),
                "nested evidence")
        counts["no_link_in_scope"] = len(item.programs) - len(support[self.evidence])
        counts["evidence_without_sample"] = len(support[self.evidence].keys() - support[self.sample].keys())
        item_row = {**old, **self.provenance()[item.school], "layers": old["layers"] + layers, "counts": counts}
        return item_row, support

    def build(self):
        parent = read_json(self.parent.SNAPSHOT)
        schools = [self.school_rows(item)[0] for item in self.parent.prior.reach.schools()]
        expected = {s["school_id"]: s for s in parent["schools"]}
        require(len(schools) == 41 and {s["school_id"] for s in schools} == expected.keys(), "school set")
        for row in schools:
            before = expected[row["school_id"]]
            require(all(row[k] == before[k] for k in ("primary", "expanded_unit", "directory_term")),
                    "changed directory")
        summary = {}
        for metric in self.metrics:
            values = [s["counts"][metric] for s in schools if s["counts"][metric] is not None]
            summary[metric] = {"checked_schools": len(values), "positive_schools": sum(v > 0 for v in values),
                               "program_ids": sum(values)}
        directory = deepcopy(parent["directory"])
        for name in ("no_link_in_scope", "evidence_without_sample"):
            directory[name] = sum(s["counts"][name] for s in schools)
        require(summary[self.evidence]["program_ids"] + directory["no_link_in_scope"] == directory["primary"],
                "denominator balance")
        return {"schema": self.version, "directory": directory, "summary": summary, "schools": schools}

    def verify(self, deep=False):
        if deep:
            self.parent.verify(True)
            for module in self.modules:
                module.verify()
        actual = self.build()
        require(actual == read_json(self.snapshot), "coverage snapshot changed")
        return actual

    def query(self, school, *, title=None, metric=None):
        metric = self.evidence if metric is None else metric
        require(metric in self.metrics, "unknown metric")
        chosen = [item for item in self.parent.prior.reach.schools() if item.school == school]
        require(len(chosen) == 1, "unknown school")
        item, = chosen
        row, support = self.school_rows(item)
        checked = row["counts"][metric] is not None
        for pid, p in item.programs.items():
            if title and title.casefold() not in p["name"].casefold():
                continue
            yield {"school_id": school, "program_id": pid, "name": p["name"], "degree": p["degree"],
                   "directory": p["url"], "metric": metric, "layers": row["layers"],
                   "sources": sorted(support[metric].get(pid, [])) if checked else None, **self.provenance()[school]}

    def progress_rows(self):
        artifact = "university/catalogs/" + self.snapshot.resolve().relative_to(BASE.resolve()).as_posix()
        for s in read_json(self.snapshot)["schools"]:
            yield {"school_id": s["school_id"], "term": "mixed_editions",
                   "scenario_id": "curriculum_evidence_by_program", "run_id": self.version,
                   "evidence_type": "real_partial", "status": "reference_only",
                   "blocker": "limited_scope_no_individual_check",
                   "coverage": {k: v for k, v in s.items() if k != "school_id"}, "artifact_path": artifact}

    def cli(self, description):
        parser = argparse.ArgumentParser(description=description)
        parser.add_argument("--deep", action="store_true")
        parser.add_argument("--school")
        parser.add_argument("--title")
        parser.add_argument("--metric", choices=self.metrics, default=self.evidence)
        parser.add_argument("--out", type=Path)
        args = parser.parse_args()
        if args.school:
            for item in self.query(args.school, title=args.title, metric=args.metric):
                print(packed(item))
        elif args.out:
            require(not args.out.exists(), "new output required")
            write_json(args.out, self.build())
        else:
            data = self.verify(args.deep)
            print(packed({k: data[k] for k in ("directory", "summary")}))
