"""Regenerate the on-page semester chart using the published ordinal labels."""
from xml.etree import ElementTree as ET

from .usc import ROOT

FIGURE = ROOT / "semesters.svg"


def svg(facts):
    title = "A 128-unit degree in eight semesters"
    values = [t["units"] for t in facts["terms"]]
    totals = [sum(values[i:i+2]) for i in range(0, len(values), 2)]
    description = ("USC Architecture and Inventive Technologies, 2026–27 standard sample plan. "
                   "Semester units in order are " + ", ".join(map(str, values)) + ". "
                   "Annual totals are " + ", ".join(map(str, totals)) + ".")
    ink, muted, first, second = "#182f37", "#466269", "#07695c", "#a2d6c3"
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="820", height="470",
                      viewBox="0 0 820 470", role="img", attrib={"aria-labelledby": "title desc"})
    ET.SubElement(root, "title", id="title").text = title
    ET.SubElement(root, "desc", id="desc").text = description

    def rectangle(x, y, w, h, color):
        return ET.SubElement(root, "rect", x=str(x), y=str(y), width=str(w), height=str(h), fill=color)

    def label(x, y, text, size=17, weight=400, color=ink, align="start", serif=False):
        style = {"font-family": "Georgia,serif" if serif else "Segoe UI,Arial,sans-serif",
                 "font-size": str(size), "font-weight": str(weight), "text-anchor": align}
        ET.SubElement(root, "text", x=str(x), y=str(y), fill=color, attrib=style).text = str(text)

    rectangle(0, 0, 820, 470, "#ffffff")
    label(33, 35, "USC   /   ARCHITECTURE AND INVENTIVE TECHNOLOGIES", 15, 700, first)
    label(785, 35, "2026–27", 17, 600, muted, "end")
    label(31, 80, title, 35, 400, ink, serif=True)
    for i, color in enumerate((first, second)):
        rectangle(34 + 160 * i, 104, 18, 17, color)
        label(62 + 160 * i, 119, f"Semester {i+1}", 17, 600)
    label(785, 119, "Sample plan  /  Units", 17, 400, muted, "end")
    for tick in range(0, 19, 6):
        y = 344 - 10 * tick
        label(50, y + 6, tick, 16, 400, muted, "end")
        rectangle(64, y, 724, 1, "#d5e3df" if tick else "#789c93")
    for i, amount in enumerate(values):
        center = 155 + (i // 2) * 181
        x = center - 32 if i % 2 == 0 else center + 32
        top = 344 - 10 * amount
        bar = rectangle(x - 28, top, 56, 344 - top, (first, second)[i % 2])
        bar.set("id", f"y{i//2+1}s{i%2+1}")
        label(x, top - 9, amount, 21, 700, ink, "middle")
        if i % 2:
            label(center, 374, f"Year {i//2+1}", 20, 700, ink, "middle")
            label(center, 398, f"{totals[i//2]} units", 17, 400, muted, "middle")
    rectangle(34, 420, 752, 1, "#d5e3df")
    label(34, 449, "Units alone cannot measure workload or establish actual course availability.", 17, 400, muted)
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"
