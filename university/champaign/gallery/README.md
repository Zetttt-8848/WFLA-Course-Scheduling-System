# Explore the Illinois classroom closures

[Read the illustrated case](../../../showcase/illinois.md) · [Download the offline explorer](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/illinois.html) · [Check the bounds](../CERTIFIED.md)

The case asks where a class could go if a building closed and its entire schedule had to stay intact. All closures are hypothetical. A block groups public postings sharing the same room and overlapping in time, including chains. Its minutes count the union of occupied intervals, once per room and date. The calendar uses the [Fall 2026 source rules and exclusions](../README.md). A course number in the undergraduate band identifies a type of offering. It cannot identify who attended.

Open the downloaded HTML file in a modern browser. No server, account, network connection or student data are needed. Select a building, one room or the entire inventory. Compare no reassignment, another room in the same building and the wider campus. Select a destination or a reason for loss, then open a block. The calendar preserves its full range of dates. A competing booking links to the block occupying that room and back again. A different optimal solution could change which block moves.

**Export this case** saves all affected blocks in the selected scenario and policy, including those outside the current search and filters. Each JSON record contains the old and proposed rooms, active dates and times in local campus time, the published capacity, the number of individually possible destinations and a conflict example where relevant. The file includes the three runs, limits, source and archive hashes. Identifiers beginning with B are display keys assigned in a reproducible order for this release. They do not represent class registration numbers. The export gives no enrollment outcome and `pass_95` stays null.

## Reproduction

From the repository root after installing `requirements-dev.txt`, run the following commands.

```sh
python -m university.champaign.gallery --check
python -m pytest -q university/champaign/gallery
node --test university/champaign/gallery/model.test.cjs
```

Omit `--check` to rebuild the four checked-in files. Use `--out output/room-study` to write a second copy. For visual editing only, `--presentation-only` reads the validated data embedded in the existing HTML in the output directory. This shortcut does not re-read the archives.

1. [The builder](dataset.py) checks the three complete release hashes, reconstructs teaching dates, alternatives, grouping, room use and every move, and reruns the third study's exact bound checker. Each version has 309 room events, 41 building events and a separate extreme case, each observed under three policies. Every comparison retains its original elapsed time, peak memory, deadline outcome and solver status.
2. [A second check](verify.py) reconstructs each footprint in five-minute units from the embedded intervals. It rejects overlapping placements, holiday teaching, accidental reuse of a closed room, omitted destinations and unexplained spare alternatives. It recomputes the four objective values for every version-three assignment. Optimality uses the external [certificate verifier](../price_review.py). A single conflict example is insufficient to establish an optimum.
3. [The browser model](model.js) reconstructs the table and export from the embedded data. [Node tests](model.test.cjs) visit every policy, recompute totals from the rows and check exact overlap times for the 106 contested blocks. [Python tests](test_gallery.py) compare the published files, test corrupted inputs and check the calendar independently.

For the optional browser sweep, install Node 22 and Playwright locally, then run the following commands. The test copies the HTML alone into an isolated directory, blocks external requests, captures desktop and touch screenshots, exercises the controls and downloads, and checks 17 viewport widths and all 1,053 policy selections. If using an installed Chrome browser, set `WFLA_TEST_BROWSER` to `chrome` instead of installing Chromium.

```sh
npm install --no-save --package-lock=false playwright
npx playwright install chromium
node university/champaign/gallery/browser.cjs output/room-browser
```

## What remains unknown

The published schedule contains 13,627 meeting records. Only 4,074 match a directory room, known time and dated teaching period. Three rooms with another nine undated records are blocked as destinations. For nine single-building events there is no matched, dated exposure. Counting these as recoveries would be misleading. Unpublished events, equipment, accessibility, walking time and room authorization all require independent evidence.

Three versions of the same experiment are compared under the same ceilings. The order of objectives is to retain time for courses numbered 100–399, retain time overall, minimize changes of building, then minimize the increase in listed room capacity summed over moves. A timely result must meet a 10-second search limit, 30 seconds through review and 1,024 MiB peak memory. A historical late candidate remains late. Rebuilding the presentation gives no extra attempt and adds no new run to the experiment ledger.

For a quick check, choose **Without a room** in the default building and open **Check 11 alternative rooms** on any of the six unplaced blocks. The list shows one conflicting date and time for each candidate outside the closed building. The JSON field `alternatives_checked` also distinguishes an existing class, another proposed move and an unknown date. A policy that prohibits all moves has no replacement candidates.
