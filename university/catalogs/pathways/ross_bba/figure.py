"""Accessible static section map for the GitHub reader."""
from __future__ import annotations

from html import escape


def chart(pairs):
    width, height = 824, 612
    ink, green, muted, amber = "#133633", "#11634e", "#44615c", "#92470c"
    els = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
           'role="img" aria-labelledby="title desc">',
           '<title id="title">Winter 2027 · Nine ACC 300 groups and their linked BCOM 250 sections</title>',
           '<desc id="desc">Each accounting group links two communication sections. '
           'Only a communication-only conflict permits requesting a switch within the same group. '
           'No seat or change is guaranteed.</desc>',
           '<rect width="824" height="612" rx="12" fill="#f7f8f3"/>']

    def write(x, y, text, size, color=ink, weight=400, anchor="start", serif=False):
        face = "Georgia, serif" if serif else "Arial, Helvetica, sans-serif"
        els.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="{face}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{escape(text)}</text>')

    write(30,36,"MICHIGAN ROSS    /    FIRST YEAR    /    WINTER 2027",14,green,700)
    write(30,82,"Which class has the conflict?",38,serif=True)
    write(30,116,"Start with the accounting section. Read across to see the two linked options.",18,muted)
    write(90,163,"ACC 300",16,muted,700,"middle")
    write(290,163,"BCOM 250",16,muted,700,"middle")
    els.append('<path d="M32 177H388" stroke="#b8cec2"/>')
    for i,a in enumerate(sorted({k for k,_ in pairs})):
        links = [v for k,v in pairs if k == a]
        y = 203 + 40*i
        color = green if i == 0 else ink
        if i == 0:
            els.append(f'<rect x="32" y="{y-19}" width="356" height="38" rx="5" fill="#d8eddd"/>')
        els.append(f'<path d="M124 {y} H202 M268 {y} H314" stroke="#8fac9c" stroke-width="1.5"/>')
        for x,key in ((90,a),(235,links[0]),(347,links[1])):
            write(x,y+7,key,21,color,700 if i == 0 else 400,"middle")
    els.append('<path d="M416 150V545" stroke="#b8cec2"/>')
    write(449,163,"EXAMPLE   /   ACC 1  +  BCOM 001",14,green,700)
    write(449,213,"Only BCOM conflicts",23,green,700)
    write(449,248,"Keep ACC 1. Request BCOM 010",18)
    write(449,274,"in place of BCOM 001.",18)
    write(449,309,"At least one section changes.",17,green,700)
    els.append('<path d="M449 337H789" stroke="#b8cec2"/>')
    write(449,382,"ACC also conflicts",23,amber,700)
    write(449,417,"Changing BCOM alone would",18)
    write(449,443,"leave the ACC conflict in place.",18)
    write(449,469,"Request a different linked pair.",18)
    write(449,504,"Both sections change.",17,amber,700)
    els.append('<path d="M32 558H789" stroke="#b8cec2"/>')
    write(32,591,"Ross lists these links. Seat availability, approval and the rest of the timetable are unknown.",16,muted)
    return "\n".join(els+["</svg>"])+"\n"
