# Comparing enrollment conflicts

[Read on GitHub](../../../showcase/ithaca.md) · [Download one offline file](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/ithaca.html)

The explorer reads the published [first study](../RESULTS.md) and [second study](../BOUNDS.md). The individual enrollment records and graph are absent. Each page embeds the same checked aggregate observations, requires no server, blocks outbound requests and exposes the data as a JSON download. Opening a source link leaves the file. GitHub displays the companion article and vector illustrations without executing scripts.

## Reproduction

~~~sh
python -m university.ithaca.gallery --check
python -m pytest -q university/ithaca/gallery
python -m university.ithaca.gallery --out output/ithaca-gallery
~~~

Without arguments the build writes four files in the showcase directory. The layout switch reuses the existing embedded data for design iteration. The normal check reconstructs the display from both releases, including all 100 paired views across populations, slot counts and registration bands and 26 later slot tests. This verifies the published aggregates. See the original studies for the separate reconstruction from anonymous enrollment records.

For optional browser checks, install Playwright and its Chromium browser in a separate Node workspace, make the package available via NODE_PATH and run the following command from the repository root. WFLA_TEST_BROWSER may select an installed Chrome channel.

~~~sh
node university/ithaca/gallery/browser.cjs output/ithaca-browser
~~~

The script copies the HTML to an isolated folder, blocks all external HTTP requests, checks the download and keyboard controls and reads both units for every displayed bar. It also checks layouts at 20 widths with both enrollment groups. The diagrams use a common zero baseline for bars and a constant number of pixels per person within each flow chart. Heights rescale when changing the test. People who remain clear in both plans are reported separately.
