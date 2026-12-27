"""Standalone view audit. Requires neither a solver nor the source calendar code."""
from collections import Counter, defaultdict
from datetime import date, timedelta
from math import isfinite


def need(ok, why):
    if not ok:
        raise ValueError(why)


def mask(clock):
    footprint = 0
    anchor = date(2026,8,24)
    for start, stop, days in clock:
        need(0 <= start < stop <= 1440 and start%5 == stop%5 == 0, "Invalid interval")
        period = (1 << (stop//5)) - (1 << (start//5))
        for i in days:
            day = anchor + timedelta(days=i)
            need(anchor <= day <= date(2026,12,9) and day != date(2026,9,7) and
                 not date(2026,11,21) <= day <= date(2026,11,29), "Date beyond teaching calendar")
            interval = period << (i*288)
            need(not footprint & interval, "Duplicated teaching minute")
            footprint |= interval
    need(footprint, "Empty teaching block")
    return footprint


def outcome(block, code, policy):
    if policy == 0 or code == "all" or (code[0] == "b" and policy == 1):
        return None
    return block["moves"][2 if code[0] == "b" else policy-1]


def incident_blocks(data):
    held = defaultdict(list)
    for i,s in enumerate(data["blocks"]):
        held["r"+str(s["room"])].append(i)
        held["b"+str(data["rooms"][s["room"]]["b"])].append(i)
        held["all"].append(i)
    return held


def validate(data):
    need(data["version"] == 1 and data["first"] == "2026-08-24" and data["term"] == "2026-fall" and
         data["evidence"] == "public_simulation" and data["pass_95"] is None, "Changed study scope")
    rooms = data["rooms"]
    blocks = data["blocks"]
    buildings = data["buildings"]
    need(len(buildings) == len(set(buildings)) and buildings == sorted(buildings), "Invalid buildings")
    valid_room_ids = set(range(len(rooms)))
    need(len(rooms) == len({r["id"] for r in rooms}) == len({(r["b"],r["number"]) for r in rooms}) and
         {r["b"] for r in rooms} == set(range(len(buildings))), "Invalid room catalog")
    need(data["search_limit"] == 10 and data["total_limit"] == 30 and
         data["memory_limit_mib"] == 1024, "Incorrect resource limits")
    need(data["matched"] == 4074 and data["postings"] == 13627
         and len(blocks) == 3319 and len(rooms) == 309 and len(buildings) == 41,
         "Unexpected public coverage")
    clocks = [mask(period) for period in data["patterns"]]
    fixed = [0] * len(rooms)
    for s in blocks:
        need(type(s["slot"]) is int and 0 <= s["slot"] < len(clocks) and
             s["room"] in valid_room_ids and s["labels"] == sorted(set(s["labels"])) and
             len(s["labels"]) > 0 and len(s["moves"]) == 3, "Invalid teaching block")
        t = clocks[s["slot"]]
        need(not fixed[s["room"]] & t, "Prior bookings overlap after merging")
        fixed[s["room"]] |= t
        need(t.bit_count()*5 == s["minutes"] and 0 <= s["ug"] <= s["minutes"],
             "Minutes inconsistent with calendar")
    for s in blocks:
        a = rooms[s["room"]]
        possible = [i for i,r in enumerate(rooms)
                    if i != s["room"] and r["kind"] and r["kind"] == a["kind"]
                    and a["capacity"] and r["capacity"] and r["capacity"] >= a["capacity"]]
        eligible = [i for i in possible if not rooms[i]["uncertain"]]
        free = [i for i in eligible if not fixed[i] & clocks[s["slot"]]]
        need(s["choices"] == free, "Unreconciled alternatives")
        need(s["reason"] == ("closed_or_out_of_scope" if free else "prior_booking" if eligible
                             else "uncertain_dates" if possible else "no_equivalent"), "Wrong blocking rule")
    held = incident_blocks(data)
    regions = {"r"+str(i):{i} for i in valid_room_ids}
    for i in range(len(buildings)):
        regions["b"+str(i)] = {j for j,r in enumerate(rooms) if r["b"] == i}
    regions["all"] = valid_room_ids
    need(regions.keys() == data["events"].keys(), "Missing closure")
    result = Counter()
    for code, closed in regions.items():
        v = data["events"][code]
        label = ("extreme/all" if code == "all" else "building/" + buildings[int(code[1:])]
                 if code.startswith("b") else "room/" + rooms[int(code[1:])]["id"])
        need(v["key"] == label, "Changed closure name")
        ids = held[code]
        need(v["count"] == len(ids) and v["pending"] == sum(rooms[i]["uncertain"] for i in closed) and
             v["minutes"] == sum(blocks[i]["minutes"] for i in ids) and
             v["ug"] == sum(blocks[i]["ug"] for i in ids), "Changed event denominator")
        for m, series in zip(range(3),v["runs"],strict=True):
            need(len(series) == 3, "Missing historical comparison")
            for version, row in enumerate(series):
                moved, ug, total, changed, excess, seconds, elapsed, on_time, status, proof, peak = row
                need(0 <= changed <= moved <= v["count"] and 0 <= ug <= v["ug"] and
                     ug <= total <= v["minutes"] and excess >= 0, "Incorrect exposure")
                need(isfinite(elapsed) and isfinite(peak) and peak > 0 and 0 <= seconds <= elapsed and
                     on_time is (seconds <= 10 and elapsed <= 30 and peak <= 1024), "Incorrect deadline")
                need((proof is True if version == 2 else proof is None) and
                     status in ("DIRECT","BUDGET","INCUMBENT","OPTIMAL"), "Invalid certificate")
            fresh = defaultdict(int)
            score = [0]*5
            waiting = []
            for i in ids:
                block = blocks[i]
                source = rooms[block["room"]]
                t = clocks[block["slot"]]
                dest = outcome(block,code,m)
                if dest is None:
                    if m:
                        waiting.append(block)
                    continue
                need(dest not in closed and dest in block["choices"] and
                     (m == 2 or rooms[dest]["b"] == source["b"]), "Forbidden room use")
                need(not t & fresh[dest], "Two moves overlap")
                fresh[dest] |= t
                score[0] += 1
                score[1] += block["ug"]
                score[2] += block["minutes"]
                score[3] += int(rooms[dest]["b"] != source["b"])
                score[4] += rooms[dest]["capacity"] - source["capacity"]
            for block in waiting:
                for j in block["choices"]:
                    if j not in closed and (m == 2 or rooms[j]["b"] == rooms[block["room"]]["b"]):
                        need(clocks[block["slot"]] & fresh[j], "Unexplained unused alternative")
                        result["blocked_arcs"] += 1
            need(score == series[-1][:5], "Aggregates differ from visible assignments")
            result["policies"] += 1
    return dict(result)
