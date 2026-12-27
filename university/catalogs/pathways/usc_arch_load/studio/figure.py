"""Scale both course bars and both gaps directly from the published minute intervals."""
from __future__ import annotations

from html import escape

from ....verify import require
from ...reach15 import fall


def chart(days):
    colors = {"ARCH 313":"#095D53", "ARCH 215":"#8C3E20"}
    dates = {"Tue":"Tuesday", "Thu":"Thursday"}
    require(len(days) == 2 and [r["gap"] for r in days] == [10,10], "review the graphic after any change")
    base = min(fall.minutes(d["first_start"]) for d in days)
    right = max(fall.minutes(d["next_end"]) for d in days)
    require(right - base == 170, "changed meeting span")
    def x(clock):
        return 162 + 4*(fall.minutes(clock)-base)
    def text(p,q,words,size=18,fill="#17363C",weight=400,anchor="start"):
        return (f'<text x="{p}" y="{q}" font-size="{size}" font-weight="{weight}" '
                f'text-anchor="{anchor}" fill="{fill}">{escape(words)}</text>')
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="878" height="380" viewBox="0 0 878 380" '
           'role="img" aria-labelledby="title desc" font-family="Segoe UI,Arial,sans-serif">',
           '<title id="title">USC architecture lectures in opposite order</title>',
           '<desc id="desc">If both lectures meet, ARCH 313 precedes 215 on Tuesday. Thursday reverses '
           'that order. Both displayed changeovers last ten minutes. Actual travel remains unknown.</desc>',
           '<rect width="878" height="380" fill="#F4F7F5"/>',
           text(32,34,"USC    /    FALL 2026    /    WEEKLY DISPLAY",15,"#095D53",700),
           text(32,82,"Two courses switch places.",38,"#172F37",600),
           '<line x1="32" y1="108" x2="842" y2="108" stroke="#B8CECA"/>']
    for i,d in enumerate(days):
        y = 130 + 94*i
        out.append(text(32,y+47,dates[d["day"]],22,"#17363C",600))
        for course,start,end in ((d["first"],d["first_start"],d["first_end"]),
                                 (d["second"],d["next_start"],d["next_end"])):
            left, stop = x(start), x(end)
            require(stop-left == 320, "expected eighty-minute lecture")
            mid = (left+stop)//2
            out.extend([f'<rect x="{left}" y="{y}" width="{stop-left}" height="76" rx="5" fill="{colors[course]}"/>',
                        text(mid,y+32,course,24,"white",700,"middle"),
                        text(mid,y+58,f"{start.removeprefix('0')}–{end.removeprefix('0')}",18,"#FFFFFF",400,"middle")])
        left,stop = x(d["first_end"]),x(d["next_start"])
        mid = (left+stop)//2
        out.extend([f'<rect x="{left}" y="{y}" width="{stop-left}" height="76" fill="#F6E1B7"/>',
                    text(mid,y+36,str(d["gap"]),21,"#71300A",700,"middle"),
                    text(mid,y+55,"min",14,"#71300A",600,"middle")])
    out.extend(['<line x1="32" y1="322" x2="842" y2="322" stroke="#B8CECA"/>',
                text(32,354,"If both lectures meet that week, each gap is 10 minutes. Travel times are unknown.",18),
                '</svg>'])
    return "\n".join(out)+"\n"
