"""Optional second aggregation for the public snapshot, using SQLite and streamed set unions."""

import csv
from hashlib import sha256
from io import StringIO
import sqlite3

from .aggregate import CSV_SHA, FIELDS, SIZE
from ..relocations.review import require


def check_graph(rows, expected):
    """Compare an SQL projection to aggregate counters. No tables are written to disk."""
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute("PRAGMA temp_store=MEMORY")
        connection.execute("CREATE TABLE edges (p TEXT, c TEXT, lev INTEGER,"
                           " PRIMARY KEY(p,c)) WITHOUT ROWID")
        connection.executemany("INSERT INTO edges VALUES (?, ?, ?)", ((p, c, int(lev))
                               for p, c, _, lev in rows))
        mixed = connection.execute(
            "SELECT COUNT(*),SUM(n0),SUM(n1) FROM (SELECT c, SUM(lev=0) n0, SUM(lev=1) n1 "
            "FROM edges GROUP BY c HAVING n0>0 AND n1>0)").fetchone()
        require(tuple(v or 0 for v in mixed) == (expected["mixed"]["classes"],
                expected["mixed"]["registrations_level0"], expected["mixed"]["registrations_other"]),
                "Mixed-class counts disagree")
        for key, high in (("level0", 0), ("all_levels", 1)):
            s = expected[key]
            n, m, total = connection.execute(
                "SELECT COUNT(DISTINCT p), COUNT(DISTINCT c), COUNT(*) FROM edges WHERE lev<=?",
                (high,)).fetchone()
            require((n, m, total) == (s["people"], s["classes"], s["registrations"]),
                    "Population mismatch")
            # Reverse the projection. Count each unordered class pair within a student once.
            connection.execute("CREATE TEMP TABLE pairs (p TEXT, a TEXT, b TEXT)")
            connection.execute(
                "INSERT INTO pairs SELECT a.p, a.c, b.c FROM edges a "
                "JOIN edges b ON a.p=b.p AND a.c < b.c WHERE a.lev<=? AND b.lev<=?", (high, high))
            connection.execute("CREATE TEMP TABLE frequencies AS SELECT a,b,COUNT(*) w "
                               "FROM pairs GROUP BY a,b")
            count, weight = connection.execute("SELECT COUNT(*),SUM(w) FROM frequencies").fetchone()
            require((count, weight or 0) == (s["distinct_class_pairs"], s["class_pair_occurrences"]),
                    "Course pair mismatch")
            connection.execute("CREATE UNIQUE INDEX pair_key ON frequencies(a,b)")
            bounds = list(connection.execute("SELECT MIN(w), MAX(w) FROM pairs JOIN frequencies "
                                             "USING(a,b) GROUP BY p"))
            require(len(bounds) == s["people_with_pairs"], "Eligible people differ")
            for k, record in s["below_weight"].items():
                require(sum(a < int(k) for a, _ in bounds) == record["any_pair"]
                        and sum(b < int(k) for _, b in bounds) == record["every_pair"],
                        "Threshold sensitivity differs")
            connection.execute("DROP TABLE pairs")
            connection.execute("DROP TABLE frequencies")
            large = connection.execute(
                "WITH large AS (SELECT c FROM edges WHERE lev<=? GROUP BY c HAVING COUNT(*)>=100), "
                "groups AS (SELECT p,COUNT(*) k FROM edges JOIN large USING(c) WHERE lev=0 GROUP BY p) "
                "SELECT COUNT(*),SUM(k>=2),SUM(k) FROM groups", (high,)).fetchone()
            size_key = "level0_by_combined_size" if high else "level0_by_own_size"
            levels = expected[size_key]["at_least_100"]
            require(tuple(v or 0 for v in large) == (levels["people"], levels["at_least_two"],
                    levels["registrations"]), "Large-class marginals differ")
            rosters = {}
            people = {}
            for p, c in connection.execute("SELECT p,c FROM edges WHERE lev<=?", (high,)):
                rosters.setdefault(c, set()).add(p)
                people.setdefault(p, []).append(c)
            peers = encounters = 0
            for classes in people.values():
                unique = set()
                for c in classes:
                    unique.update(rosters[c])
                    encounters += len(rosters[c]) - 1
                peers += len(unique) - 1
            require((peers, encounters) == (s["unique_peer_pairs"] * 2, s["peer_pair_occurrences"] * 2),
                    "Shared-class projection differs")
    finally:
        connection.close()


def independent(raw, expected):
    require(len(raw) == SIZE and sha256(raw).hexdigest() == CSV_SHA, "Unreviewed input")
    with StringIO(raw.decode("utf-8-sig"), newline="") as stream:
        rows = csv.reader(stream)
        require(next(rows) == FIELDS, "Schema mismatch")
        check_graph(rows, expected)
