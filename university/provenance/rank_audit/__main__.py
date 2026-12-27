"""Render the university selection audit and optionally check a saved comparison page."""
import argparse
from collections import Counter
from pathlib import Path
from .review import HERE, PRIORITY, LABEL, require, review


def report(data):
    notes, sources = data["notes"], data["baseline"]
    refs = notes["references"]
    replica = notes["comparison"]
    n = data["target"]
    cutoff = data["threshold"]
    counts = Counter(x["rank"] for x in data["rows"] if x["included"])
    boundary = max(counts)
    next_rank = data["next"]
    labels = {k:f"S{i:02d}" for i,k in enumerate(refs,1)}
    lines = [
        "# Why the Top 40 study covers 41 universities", "",
        f"**{notes['edition']} National Universities · reviewed {notes['examined']}**", "",
        f"The project includes every national university with rank at most {cutoff}. "
        f"{n - counts[boundary]} institutions appear above rank {boundary}. "
        f"Another {counts[boundary]} share that rank. The next published position is {next_rank}. "
        "The final two rows are boundary checks and are excluded.", "",
        f"本项目按名次纳入并列学校。第三份表逐校复算与原样本一致，未按表格位置配对。"
        f"有 {data['levels']['publisher']} 校可由发布方新闻稿核对，另有 "
        f"{data['levels']['institution']} 校有大学官方报道，其中包含同名次的其他学校。"
        f"其余 {data['levels']['student_press'] + data['levels']['press']} 校另以校报或媒体报道交叉核对。"
        "发布方完整榜单仍未直接取得。本表只核对研究范围。", "",
        "## How the list was checked", "",
        f"* [U.S. News release]({sources['announcement']}) confirms the edition, date and first "
        f"three overall positions. [The publisher's full list]({sources['direct']}) remained "
        "inaccessible during this review. The UC system and UCLA date their releases September 21. "
        "The project keeps the publisher's September 22, 2026 release date.",
        f"* The [frozen cohort](../../baseline/ranking.json) uses [Forward Pathway]({sources['forward']}) "
        f"and [Preps Review]({sources['preps']}). A new extraction from "
        f"[{replica['label']}]({replica['url']}) checked the National Universities tab and "
        f"its Rank (2027) field across {replica['rows_examined']} listed institutions. Names through "
        f"rank {next_rank} matched the campus list or the excluded pair. MIT is expanded to "
        "Massachusetts Institute of Technology. Within a tie, the row order varies between lists.",
        "* The table assigns one source category to each school. "
        + " takes precedence over ".join(LABEL[x].lower() for x in PRIORITY[:2]).capitalize()
        + ", then student newspapers and other news. Separate reports can repeat the same "
        "publisher data. They are not independent ranking methods. Where the story names only a "
        "release date, the edition is inferred from the launch and the other sources.", "",
        "## Included universities and cutoff check", "",
        "| Rank | Campus | In study | Strongest listed source | Additional checks and links |",
        "|---:|---|---|---|---|"]
    for row in data["rows"]:
        links = " · ".join(f"[{labels[k]}]({refs[k]['url']})" for k in row["references"])
        mark = "Yes" if row["included"] else "No"
        lines.append(f"| {row['rank']} | {row['school']} | {mark} | {LABEL[row['strongest']]} | {links} |")
    lines += ["", "## Location of each observation", "",
              "Dates are those of the report. A dash means that a full date was not recorded. "
              "The edition column distinguishes a named 2027 edition from release-period evidence.", "",
              "| ID | Source | Published | Edition | Location and scope |",
              "|---|---|---|---|---|"]
    for k,v in refs.items():
        edition = "2027" if v["edition"] == "explicit_2027" else "Inferred"
        lines.append(f"| {labels[k]} | [{v['label']}]({v['url']}) | {v['publication'] or '—'} "
                     f"| {edition} | {v['locator']} |")
    lines += ["", "## Reproduce the review", "",
              "[The observation file](observations.json) contains identifiers, locators, reported positions "
              "and the two fingerprints for the third comparison. The source page stays with its publisher. "
              "The default command verifies the notes, the baseline, all ties and the normalized map digest. "
              "With a legally obtained copy of the comparison page, the second command re-extracts all "
              "rows and distinguishes a change in page bytes from a change in rank assignments.", "",
              "```sh", "python -m university.provenance.rank_audit",
              "python -m university.provenance.rank_audit --html local-comparison.html",
              "python -m pytest -q university/provenance/rank_audit", "```", "",
              "No rank, publication or article supplies student requests, faculty commitments or seat "
              "allocations. No new campus is added to a sealed trial by this report.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path)
    parser.add_argument("--build", action="store_true")
    opts = parser.parse_args()
    result = review(opts.html)
    text = report(result)
    output = HERE / "README.md"
    if opts.build:
        output.write_text(text, encoding="utf8", newline="\n")
    require(text == output.read_text("utf8"), "Regenerate the report")
    print({k:result[k] for k in ("target", "threshold", "next", "levels", "source_byte_match")})
