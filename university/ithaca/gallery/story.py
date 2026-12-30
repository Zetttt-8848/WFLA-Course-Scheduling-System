"""Static illustrations from the same paired margins and audited slot loads as the explorer."""
from __future__ import annotations

from html import escape
from .data import check_flow, ensure

INK="#153e42"
GOOD="#106e54"
RUST="#a94923"
MUTED="#455f62"
SOFT="#ccdbd5"
SERIF="Georgia, 'Times New Roman', serif"


class Image:
    def __init__(self,height,title,alt):
        self.body = [
            f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title note" viewBox="0 0 1000 {height}" width="1000" height="{height}">',
            f'<title id="title">{escape(title)}</title><desc id="note">{escape(alt)}</desc>',
            f'<rect width="1000" height="{height}" rx="20" fill="#f8f9f3"/>',
            '<g font-family="Arial, Helvetica, sans-serif" fill="#153e42">']

    def text(self,x,y,value,size=20,*,color=INK,align="start",serif=False,bold=False):
        family=f' font-family="{SERIF}"' if serif else ''
        weight=' font-weight="700"' if bold else ''
        self.body.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" fill="{color}"{weight}{family}>{escape(str(value))}</text>')

    def rect(self,x,y,w,h,color):
        self.body.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{color}"/>')

    def close(self):
        return "\n".join([*self.body,'</g>','</svg>',''])


def movement(data):
    r=data["graphs"]["joint"]["paired"]["20"]["any"]
    result=check_flow(r)
    a,b,g,l=r["prior"],r["after"],r["gained"],r["lost"]
    both=result["shared"]
    fig=Image(504,"From overlapping pairs to affected people",
              f"At 20 slots, {a} people had a clash before and {b} after. {g} gained a clear schedule, {l} lost one and {both} had a clash in both.")
    fig.text(42,43,"CORNELL   /   FALL 2019     •     20 SIMULATED SLOTS",17,bold=True,color=GOOD)
    fig.text(42,92,"A smaller total hides who changed places",39,serif=True)
    fig.text(42,145,"PAIRS FIRST",16,bold=True,color=MUTED)
    fig.text(958,145,"PEOPLE FIRST",16,bold=True,color=MUTED,align="end")
    fig.text(42,201,a,52,serif=True)
    fig.text(958,201,b,52,serif=True,align="end")
    fig.text(500,179,"People with a clash",22,align="middle")
    fig.rect(259,170,109,1.5,SOFT)
    fig.rect(632,170,109,1.5,SOFT)
    scale=126/(a+l)
    y=224
    for top,step,h,color in [(y,0,g*scale,"#198164"),(y+g*scale,26,both*scale,"#adc4c2"),
                             (y+a*scale+26,0,l*scale,"#bd6740")]:
        bottom = top+step
        fig.body.append(f'<path d="M 55 {top:.3f} C 394 {top:.3f}, 606 {bottom:.3f}, 945 {bottom:.3f} v {h:.3f} C 606 {bottom+h:.3f}, 394 {top+h:.3f}, 55 {top+h:.3f} Z" fill="{color}"/>')
    fig.rect(42,y,13,a*scale,INK)
    fig.rect(945,y+g*scale+26,13,b*scale,INK)
    fig.rect(42,y+a*scale+26,13,l*scale,RUST)
    fig.rect(945,y,13,g*scale,GOOD)
    fig.text(500,315,f"{both:,} people had a clash both times",23,align="middle",bold=True)
    fig.text(42,424,f"{g:,} gained a clear schedule",24,color=GOOD,bold=True)
    fig.text(958,424,f"{l:,} lost a clear schedule",24,color=RUST,bold=True,align="end")
    fig.text(42,471,f'{result["always_clear"]:,} of {r["people"]:,} people stayed clear in both. Only the other {a+l:,} are drawn above.',21,color=MUTED)
    return fig.close()


def limits_chart(data):
    g=data["graphs"]["joint"]
    cols=[p for p in g["probes"] if p["slots"]<=33]
    ensure(max(p["people"] for p in cols)<=130 and len(cols)==10,"Update chart scale")
    fig=Image(500,"Conflict counts by tested slot limit",
              "Bars represent the people with a time conflict in each later run. "+
              ", ".join(str(p["slots"])+" slots "+str(p["people"]) for p in cols)+".")
    fig.text(42,43,"SECOND SEARCH   /   ALL LEVELS",17,bold=True,color=GOOD)
    fig.text(42,92,"Extra slots help, but the search can stumble",38,serif=True)
    fig.text(42,132,"People with at least one clash",20,color=MUTED)
    fig.rect(51,365,894,1.4,INK)
    for i,p in enumerate(cols):
        x=98+i*89
        h=p["people"]*1.52
        color=GOOD if p["clear"] else (RUST if i and cols[i-1]["people"]<p["people"] else INK)
        if h:
            fig.rect(x-26,365-h,52,h,color)
        else:
            fig.body.append(f'<circle cx="{x}" cy="365" r="5.5" fill="{GOOD}"/>')
        fig.text(x,round(350-h),p["people"],21,color=color,align="middle",bold=True)
        fig.text(x,398,p["slots"],20,align="middle",color=MUTED)
    fig.text(51,439,"Available time slots",18,color=MUTED)
    fig.text(51,476,"The 28-slot attempt left 48 people with clashes, up from 17 at 27 slots.",22,bold=True)
    return fig.close()


def article(data,link):
    obj=data["graphs"]["joint"]
    r=obj["paired"]["20"]["any"]
    high=obj["paired"]["20"]["8+"]
    margin=check_flow(r)
    sample=data["graphs"]["bracket"]["paired"]["20"]["any"]
    p=next(v for v in obj["probes"] if v["slots"]==31)
    check=next(v for v in data["graphs"]["bracket"]["probes"] if v["slots"]==21)
    ensure([r["prior"],r["after"],r["gained"],r["lost"],r["pairs"]]==[759,746,123,110,[820,838]]
           and p["clear"] and p["peak"]==3817 and check["people"]==294,"Stale story")
    story=[
        "# Who gets a clear schedule?", "",
        "**Cornell · Fall 2019** &nbsp; / &nbsp; Historical registrations, simulated time slots", "",
        "**Later results.** This article preserves the first two searches. [One fewer slot?](cornell/) follows all four studies, including a clear 28-slot assignment across both levels and a 20-slot one for the undergraduate code. Try merging any two slots to see who would be double-booked.", "",
        "Two schedules leave almost the same number of people with a clash. "
        f'The difference is only **{margin["net"]}**. Follow the same people across both schedules '
        f'and **{margin["changed"]}** switch sides.', "",
        "[Download the interactive comparison]("+link+") · [Check the first study](../university/ithaca/RESULTS.md) "
        "· [Check the second study](../university/ithaca/BOUNDS.md)", "",
        "This page works on GitHub. To change the number of slots or explore a group, open the "
        "downloaded HTML file in a browser. It runs offline without an account.", "",
        "![At twenty slots, 123 people gain a clash-free schedule, 110 lose one and 636 have a clash both times.](ithaca-flow.svg)", "",
        "## Count pairs or count people?", "",
        "Suppose three of your classes meet at once. That creates three overlapping pairs and one "
        "person with a conflict. A solver could improve its pair count by moving one of the three "
        "classes. You would still be double-booked.", "",
        "In this test, each of 6,072 classes receives one abstract slot. At 20 slots, "
        "counting affected people first reduces the headcount from 759 to 746. "
        "The number of class pairs colliding across registrations rises from 820 to 838. "
        "Every one of the 118,314 registrations stays in the comparison.", "",
        "| Classes per person | People | Affected with pairs first | Affected with people first | Gained | Lost | Affected share after |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for k in [*data["groups"][1:],"any"]:
        v=obj["paired"]["20"][k]
        label="All" if k=="any" else k.replace("-","–")
        vals=[v[key] for key in ("people","prior","after","gained","lost")]
        story.append("| "+label+" | "+" | ".join(f"{x:,}" for x in vals)+
                     f' | {100*v["after"]/v["people"]:.2f}% |')
    story += ["",f'Among people with eight or more classes, **{high["after"]:,} of {high["people"]:,}** '
              "still have a clash. A lecture and lab can appear separately. Registration count alone "
              "does not measure credits, required work or course difficulty.", "",
              "In the separate undergraduate-coded group, including pre-baccalaureate continuing education, "
              f'both searches leave {sample["prior"]:,} people with clashes. Yet {sample["gained"]:,} gain '
              f'a clear schedule and {sample["lost"]:,} lose one. Excluding other levels is a sensitivity '
              "check. It removes the scheduling constraints of the other 7,240 people in the archive.", "",
              "## Could everyone avoid a clash?", "",
              "![In the later joint search the count drops from 118 people at 24 slots to zero at 31, with a reversal at 28.](ithaca-slots.svg)", "",
              "At least 24 slots are needed for all levels. In one group of 24 classes, every pair shares "
              "at least one person. A schedule with 31 slots separates all enrolled pairs. At 30 slots "
              "one pair still affected seven people. The search can miss a better solution.", "",
              f'The busiest of the 31 slots has **{p["peak"]:,} registrations**. That matches the lower '
              "bound from dividing 118,314 registrations among 31 slots and rounding up. It is a load "
              "count. It does not establish that rooms, instructors or transfer time are available.", "",
              "The earlier undergraduate-coded projection found a clear arrangement at 21 slots. "
              f'The later search at 21 reduced the number of clashing class pairs from {check["initialEdges"]} '
              f'to {check["edges"]}, while the number of people affected rose from {check["before"]} to '
              f'{check["people"]}. Both attempts remain in the records.', "",
              "## What the evidence covers", "",
              "These studies use anonymous [Cornell enrollment evidence](../university/provenance/cornell_enrollment/) "
              "and hypothetical equal-length periods. The data omit unmet requests, student eligibility, "
              "true meeting patterns and a complete record of available teachers and rooms. "
              "They cannot establish a real campus-wide completion rate. The explorer and its JSON export "
              "carry aggregate comparisons only.", "",
              "康奈尔 2019 年秋季的公开登记记录有 22,051 人。20 个时段是假设。两张表相差 13 名冲突者，"
              "实际有 123 人从有冲突变为无冲突，110 人则相反。原始请求、席位、师资和教室信息不足，"
              "真实全校可行率仍无法计算。", "",
              "[Independent checks](../university/ithaca/audit.py) · [Rebuild this page](../university/ithaca/gallery/) "
              "· [Building closure at Illinois](illinois.md) · [Berkeley class cancellation](README.md)", ""]
    return "\n".join(story)
