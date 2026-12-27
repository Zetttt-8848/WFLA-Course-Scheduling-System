"""GitHub-readable data charts, with no scripts, remote links or external fonts."""
from datetime import date
from xml.etree import ElementTree as ET

from .data import require

INK = "#182f37"
MUTED = "#50686f"
TEAL = "#07695c"
SEA = "#09564d"
TINT = "#def3eb"
AMBER = "#884214"
ORANGE = "#c4662a"
RULE = "#d0e0dc"
PAPER = "#ffffff"
BODY = "Segoe UI, Arial, sans-serif"
SERIF = "Georgia, Times New Roman, serif"


class Chart:
    def __init__(self, width, height, title, description):
        self.root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width),
                               height=str(height), viewBox=f"0 0 {width} {height}", role="img",
                               attrib={"aria-labelledby": "title desc"})
        ET.SubElement(self.root, "title", id="title").text = title
        ET.SubElement(self.root, "desc", id="desc").text = description
        self.rect(0, 0, width, height, PAPER)

    def add(self, tag, **attributes):
        return ET.SubElement(self.root, tag, {k.replace("_", "-"): str(round(v, 3) if isinstance(v, float) else v)
                                               for k, v in attributes.items()})

    def rect(self, x, y, w, h, fill, radius=0, **extra):
        return self.add("rect", x=x, y=y, width=w, height=h, fill=fill, rx=radius, **extra)

    def rule(self, x, y, x2, y2):
        self.add("line", x1=x, y1=y, x2=x2, y2=y2, stroke=RULE, stroke_width=1)

    def label(self, x, y, text, size=17, color=INK, bold=False, anchor="start", family=BODY, **extra):
        node = self.add("text", x=x, y=y, fill=color, font_family=family, font_size=size,
                        font_weight=600 if bold else 400, text_anchor=anchor, **extra)
        node.text = text

    def save(self):
        ET.indent(self.root, space="  ")
        return ET.tostring(self.root, encoding="unicode") + "\n"


def stamp(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def week(data):
    example = data["example"]
    title = "One simulated student, two ways to replace a canceled discussion"
    description = ("The lecture meets Monday, Wednesday and Friday at 13:10. "
                   "Moving discussion to Monday raises peak time to 100 minutes with 40 class dates. "
                   "A Thursday replacement keeps the peak at 50 minutes with 54 dates. "
                   "Both options assume 23 additional registrations.")
    chart = Chart(1088, 560, title, description)
    chart.label(32, 36, "ECON C125    /    UC BERKELEY", 16, TEAL, True, letter_spacing=1.5)
    chart.label(1056, 36, "Simulated student   ·   September 14–18, 2026", 18, MUTED, anchor="end")
    chart.rule(32, 54, 1056, 54)
    chart.rule(544, 74, 544, 480)
    start, end = 11 * 60, 16 * 60
    grid_y, day_width, hour_height = 170, 86, 49
    for (key, name), x in zip((("compact", "Fewer days"), ("spread", "Lighter days")), (32, 572), strict=True):
        plan = example["variants"][key]
        chart.label(x, 104, name, 36, INK, family=SERIF)
        grid_x = x + 54
        for day, day_name in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
            col = grid_x + day * day_width
            chart.label(col + day_width / 2, grid_y - 16, day_name, 17, MUTED, True, "middle")
            chart.rule(col, grid_y, col, grid_y + hour_height * 5)
        chart.rule(grid_x + day_width * 5, grid_y, grid_x + day_width * 5, grid_y + hour_height * 5)
        for hour in range(start, end + 1, 60):
            y = grid_y + (hour - start) / 60 * hour_height
            chart.label(grid_x - 9, y + 6, stamp(hour), 16, MUTED, anchor="end")
            chart.rule(grid_x, y, grid_x + day_width * 5, y)
        for ref in plan["sections"] + [example["when"][1]]:
            course = example["courses"][ref]
            removed = ref == example["when"][1]
            lecture = course["kind"] == "LEC"
            fill = "#fcf4ed" if removed else TINT if lecture else TEAL
            color = AMBER if removed else SEA if lecture else PAPER
            border = {"stroke": ORANGE, "stroke_dasharray": "4 3"} if removed else {}
            kind = "Canceled" if removed else "Lecture" if lecture else "Disc. " + course["section"]
            y = grid_y + hour_height * (course["instruction"] - start) / 60
            h = hour_height * (course["end"] - course["instruction"]) / 60
            require(start <= course["instruction"] < course["end"] <= end, "Event outside figure")
            for iso in course["week"]:
                col = grid_x + date.fromisoformat(iso).weekday() * day_width
                chart.rect(col + 3, y, day_width - 6, h, fill, 5, **border)
                chart.label(col + day_width / 2, y + h / 2 + 5, kind, 15, color, True, "middle")
        chart.label(x, 466, f"{plan['peak']} min on the busiest day", 19, SEA, True)
        chart.label(x + 484, 466, f"{plan['days']} class dates", 19, INK, True, "end")
    chart.rule(32, 494, 1056, 494)
    chart.label(32, 534, "Pacific time   ·   Both plans assume 23 extra registrations. Class dates count this course over the whole term.", 18, MUTED)
    return chart.save()


def recovery(data):
    t = data["totals"]
    title = "Cancellations with at least 95% recovery for displaced students"
    description = (f"Among {t['exposed']:,} simulated cancellations with affected students, "
                   f"{t['local']:,} met the target by reassigning only affected students, "
                   f"{t['global']:,} if others could also move, and {t['r95']:,} with hypothetical seat approvals.")
    chart = Chart(1088, 386, title, description)
    chart.label(32, 39, "UC BERKELEY ECONOMICS    /    SIMULATED CANCELLATIONS", 16, TEAL, True, letter_spacing=1.25)
    chart.label(32, 96, "When did at least 95% of displaced students recover?", 36, INK, family=SERIF)
    chart.rule(32, 121, 1056, 121)
    for i, (key, name) in enumerate((("local", "Reassign affected only"),
                                     ("global", "Allow others to move"),
                                     ("r95", "Allow extra registrations"))):
        count, eligible = t[key], t["exposed"]
        y = 158 + i * 61
        extra = key == "r95"
        chart.label(32, y + 7, name, 21, AMBER if extra else INK, True)
        chart.rect(320, y - 11, 535, 22, "#eaf1ef", 3)
        chart.rect(320, y - 11, 535 * count / eligible, 22, ORANGE if extra else TEAL, 3)
        chart.label(1056, y + 8, f"{count:,} / {eligible:,}", 24, AMBER if extra else SEA, True, "end")
    chart.rule(32, 317, 1056, 317)
    chart.label(32, 356, f"The {t['empty']:,} cases with no students displaced have no recovery rate. Extra registrations require hypothetical approval.", 18, MUTED)
    return chart.save()
