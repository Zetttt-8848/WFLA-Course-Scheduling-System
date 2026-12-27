"""Static charts and a readable narrative for the project repository."""
from collections import Counter
from html import escape
from textwrap import wrap

from .verify import incident_blocks, need, outcome

INK = "#173b40"
TEAL = "#006957"
MUTED = "#49646a"
RUST = "#98461c"
CLAY = "#bf6431"
LINE = "#d7e3df"


def selected(data):
    key = data["default"]
    trials = data["events"][key]
    by_building = Counter()
    assignments, losses = [], []
    rooms = data["rooms"]
    for i in incident_blocks(data)[key]:
        b = data["blocks"][i]
        target = outcome(b, key, 2)
        if target is None:
            losses.append(i)
        else:
            by_building[rooms[target]["b"]] += 1
            assignments.append((i,target))
    rank = sorted(by_building.items(), key=lambda v:(-v[1],v[0]))
    groups = [(data["buildings"][k],n) for k,n in rank[:3]]
    if len(rank)>3:
        groups.append((f"{len(rank)-3} other buildings",sum(v for _,v in rank[3:])))
    groups.append(("Without a room",len(losses)))
    need(len(assignments) == trials["runs"][2][2][0] and sum(n for k,n in groups) == trials["count"]
         and all(data["blocks"][i]["reason"] == "prior_booking" for i in losses), "Recheck story")
    return trials, groups, assignments, losses


def start(w,h,title,description):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            'role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
            f'<rect width="{w}" height="{h}" rx="23" fill="#f3f7f5"/>']


def text(x,y,body,size=18,weight=400,fill=INK,anchor="start",face="Arial, sans-serif"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{fill}" font-size="{size}" '
            f'font-weight="{weight}" font-family="{face}">{escape(str(body))}</text>')


def close(lines):
    return "\n".join(lines+["</svg>",""])


def river(data):
    trial, groups, moved, lost = selected(data)
    description = f"Of {trial['count']} blocks, {len(moved)} moved and {len(lost)} remain unplaced."
    a = start(1080,596,"Simulated closure of David Kinley Hall",description)
    a += [text(44,50,"ILLINOIS    /    FALL 2026    /    SIMULATED BUILDING CLOSURE",16,600,TEAL,
               face="Consolas, monospace"),
          text(44,109,"Where can classes go?",48,400,face="Georgia, serif"),
          text(1033,105,f"{len(moved)} of {trial['count']} blocks moved",23,600,TEAL,"end"),
          f'<path d="M44 139H1036 M44 520H1036" stroke="{LINE}"/>',
          text(44,301,"David Kinley Hall",23,600),text(44,359,trial['count'],54,400,face="Georgia, serif"),
          text(44,392,"teaching blocks",19,400,MUTED)]
    scale=52/max(value for _,value in groups)
    y=330-trial["count"]*scale/2
    a.append(f'<rect x="261" y="{y:.2f}" width="9" height="{scale*trial["count"]:.2f}" rx="2" fill="{INK}"/>')
    colors=[TEAL,"#218378","#489989","#74a99b",CLAY]
    for i,(name,n) in enumerate(groups):
        h=n*scale
        center=187+i*71
        top=center-h/2
        d = (f"M270 {y:.2f} C390 {y:.2f} 420 {top:.2f} 566 {top:.2f} v{h:.2f} "
             f"C420 {top+h:.2f} 390 {y+h:.2f} 270 {y+h:.2f} Z")
        color=colors[i]
        a += [f'<path d="{d}" fill="{color}" fill-opacity="0.72"/>',
              f'<rect x="566" y="{top:.2f}" width="9" height="{h:.2f}" fill="{color}"/>']
        ink=RUST if i==len(groups)-1 else INK
        lines=wrap(name,30)
        for j,line in enumerate(lines):
            a.append(text(600,center+7-12*(len(lines)-1)+24*j,line,20,500,ink))
        a.append(text(1036,center+9,n,26,600,ink,"end"))
        y+=h
    a += [text(44,562,"Band width counts teaching blocks. Each move keeps all original dates and times.",19,400,MUTED)]
    return close(a)


def race(data):
    runs=selected(data)[0]["runs"][2]
    need([p[7] for p in runs] == [False,True,True] and all(p[5] <= 12 for p in runs), "Review timing scale")
    lines=start(1080,416,"Comparing the three searches",
                "The original search ran late. The last one proved the minimum excess room size.")
    lines += [text(44,49,"ONE CLOSURE    /    SAME AVAILABLE ROOMS",16,600,TEAL,face="Consolas, monospace"),
              text(44,101,"Finishing before the deadline",43,400,face="Georgia, serif"),
              text(941,148,"Delivery",17,600,MUTED,"middle"),text(720,148,"10 s limit",17,600,RUST,"middle")]
    for i, label in enumerate(["Direct search","Pruned options","Checked bounds"]):
        row = runs[i]
        y = 187 + i*57
        color=TEAL if row[7] else CLAY
        lines += [text(44,y+6,label,20,600),
                  f'<rect x="260" y="{y-10}" width="552" height="20" rx="4" fill="#dfeae6"/>',
                  f'<rect x="260" y="{y-10}" width="{46*row[5]:.2f}" height="20" rx="4" fill="{color}"/>',
                  text(260+46*row[5]+12,y+6,f"{row[5]:.2f} s",18,600,INK),
                  text(941,y+6,"On time" if row[7] else "Late",20,600,TEAL if row[7] else RUST,"middle")]
    lines += [f'<path d="M720 158V330" stroke="{RUST}" stroke-width="2" stroke-dasharray="4 4"/>',
              f'<path d="M44 344H1036" stroke="{LINE}"/>',
              text(44,384,"Search has 10 seconds. The entire result, including its independent check, has 30 seconds.",18,400,MUTED)]
    return close(lines)


def article(data, raw_url):
    trial, groups, moved, lost = selected(data)
    schools = data["buildings"]
    rooms = data["rooms"]
    all_three=trial["runs"][2]
    last=all_three[-1]
    number = len(rooms)
    need(trial["key"] == "building/David Kinley Hall" and
         all(x[1:4] == last[1:4] for x in all_three) and last[9] is True, "New example required")
    # The same teachable block is used for all presentation formats.
    block_id,destination = next((i,t) for i,t in moved if data["blocks"][i]["ug"] and
                                 data["blocks"][i]["minutes"] == data["blocks"][i]["ug"] and
                                 len(data["blocks"][i]["labels"]) == 1 and
                                 len(data["patterns"][data["blocks"][i]["slot"]]) == 1)
    block = data["blocks"][block_id]
    origin = rooms[block["room"]]
    target = rooms[destination]
    a,b,offsets = data["patterns"][block["slot"]][0]
    def hhmm(minutes):
        return f"{minutes//60:02}:{minutes%60:02}"
    prefix = f"B{block_id+1:04d}"
    total_loss = trial["minutes"]-last[2]
    lines = [
        "# A building closes. Where can classes go?", "",
        f"Close David Kinley Hall for a semester in a simulation. Its {trial['count']} teaching blocks "
        "need new rooms at exactly the same times. Existing classes elsewhere must keep their rooms.", "",
        f"**{len(moved)} blocks can move. {len(lost)} have nowhere to go.** "
        "This is a room scheduling experiment using published Fall 2026 data at the University of Illinois "
        "Urbana-Champaign. The building closure is hypothetical. Student assignments remain unknown.", "",
        f"[Download the interactive study]({raw_url}) · [See every building](../university/champaign/CERTIFIED.md) "
        "· [Rebuild the study](../university/champaign/gallery/README.md)", "",
        "Open the downloaded HTML file in a browser. It works offline. The figures and results below "
        "are available directly on GitHub.", "",
        f"![Room movements after closing David Kinley Hall. {groups[0][0]} receives {groups[0][1]} blocks. "
        f"{len(lost)} remain without a room.](illinois-flow.svg)", "",
        "## Follow one block", "",
        f"Look up **{prefix}** in the interactive study. A {block['labels'][0]} block moves from "
        f"**David Kinley Hall {origin['number']}** to **{schools[target['b']]} {target['number']}**. "
        f"The class still meets from {hhmm(a)} to {hhmm(b)} on all {len(offsets)} dates. "
        f"The original room lists {origin['capacity']} places and the replacement lists {target['capacity']}. "
        "No extra enrollment is assumed.", "",
        f"For the {len(lost)} unplaced blocks, every otherwise suitable room with known dates is "
        "already booked for at least one meeting. Keeping the other classes in place and moving "
        f"each block intact leaves **{total_loss:,} room minutes** without a replacement.", "",
        "A block groups postings that overlap in the same room, including chains of overlaps. A minute "
        "with several course codes counts once. A block can include many class meetings. "
        "Attendance, registration and permission to use the room are separate questions.", "",
        "## Why a faster answer matters", "",
        "![The direct search missed ten seconds. The pruned and checked searches both met the limit.](illinois-time.svg)", "",
        f"All three candidates preserve {last[2]:,} of {trial['minutes']:,} room minutes. "
        "The first one cannot count as an on-time result. The final search protects just as much "
        "teaching time and finds the smallest possible increase in room size under the study rules.", "",
        "| Method | Block moves | Excess places across moves | Seconds through review | Result |",
        "|---|---:|---:|---:|---|"]
    for label,row,state in zip(["Direct search","Pruned options","Checked bounds"],all_three,
                               ["Late","Final cost unresolved","Optimality checked"],strict=True):
        lines.append(f"| {label} | {row[0]} | {row[4]:,} | {row[6]:.3f} | {state} |")
    lines += ["", "Each excess place is the increase in listed room capacity for one move. "
              "Using the same room on separate dates can count more than once. Single-run timing "
              "depends on the computer and other activity.", "",
              "## Beyond one closure", "",
              f"The study includes all {number} single-room closures, all {len(schools)} single-building "
              "closures and an extreme case with every room closed. Each has three policies. The "
              "offline version lets you change the closure, trace every proposed move, inspect a "
              "conflict and export the entire selected case.", "",
              f"Only {data['matched']:,} of {data['postings']:,} public meeting records matched "
              "the room directory with an identifiable time and date range. Known bookings are locked. "
              "Unpublished use, equipment, accessibility, travel and approval could further limit moves. "
              "A certified optimum holds only for the defined choices. It cannot establish 95% "
              "campus-wide feasibility.", "",
              "[Calendar and source links](../university/champaign/README.md) · "
              "[Actual historical moves at two universities](../university/provenance/relocations/README.md) · "
              "[Berkeley discussion cancellation](README.md) · [All 41 universities](schools.md)", ""]
    return "\n".join(lines)
