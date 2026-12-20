"""Rice's 2023 graphic contains text labels rasterized in the official PDF."""
from hashlib import sha256

from .common import check, digest, get, numeric, source_record

URL = "https://president.rice.edu/sites/g/files/bxs4881/files/2023-12/SOU-2023.PDF"
RAW = "0ad4e4876f5006bc0664b97099187c3d595173c2e12c25cb893521cc355caa85"
# Visual transcription, left to right. Units are tenths of FTE, including the headline.
CHART = {
    "Architecture": [77, 150, 227],
    "Business": [197, 610, 807],
    "Engineering": [600, 1480, 2080],
    "Humanities": [467, 1113, 1580],
    "Music": [143, 360, 503],
    "Natural Sciences": [460, 1290, 1750],
    "Social Sciences": [283, 860, 1143],
    "Other Divisions": [237, None, 237],
}


def check_chart(raw):
    """Verify chart geometry against the manually read labels without doing OCR."""
    import pymupdf
    check(sha256(raw).hexdigest() == RAW, "Manual chart review needed for changed PDF")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        page = doc[20]
        check("832 instructional FTEs in fall 2023" in page.get_text(), "Wrong slide")
        ref, = [x[0] for x in page.get_images() if x[2:4] == (1200, 590)]
        image = pymupdf.Pixmap(doc, ref)
        for x, row in zip((112, 252, 390, 532, 670, 807, 945, 1085), CHART.values(), strict=True):
            for rgb, value in zip(((185, 177, 172), (81, 121, 164)), row[:2], strict=True):
                pixels = sum(sum(abs(a - b) for a, b in zip(image.pixel(x, y), rgb)) < 48
                             for y in range(60, 501))
                if value is None:
                    check(pixels < 2, "Unlabeled bar changed")
                else:
                    check(abs(pixels - value * 0.206) < 2, (x, pixels, value))


def balance(rows):
    parts = [numeric(r[i] for r in rows.values()) for i in range(3)]
    return dict(reported_tenths=8320, visible_sums_tenths=parts,
                visible_minus_headline_tenths=parts[-1] - 8320)


def validate(data):
    check(data["school_id"] == "rice.edu" and data["term"] == "2023-fall", "Rice coverage")
    check(data["source"]["observed_sha256"] == RAW and
          data["source"]["selected_sha256"] == digest(CHART) and data["facts"] == CHART,
          "Chart transcription changed")
    for k, vals in data["facts"].items():
        check(numeric(vals[:2]) == vals[-1], k)
    check(data["balance"] == balance(CHART) and not data["usable_as_calibration_target"],
          "Unresolved discrepancy")
    return [{"term": data["term"], "units": len(CHART), "scale": "tenth_fte",
             "difference_tenths": data["balance"]["visible_minus_headline_tenths"]}]


def collect():
    raw = get(URL, maximum=25_000_000)
    check_chart(raw)
    data = {
        "school_id": "rice.edu", "term": "2023-fall", "as_of": "2023-11-01",
        "publisher": "https://president.rice.edu/communications/speeches",
        "source": source_record(URL, raw, CHART),
        "locator": "State of the University 2023, PDF p.21, Instructional Faculty FTE by School",
        "measure": "Instructional Faculty, preliminary HR Census. All values in tenths of FTE",
        "columns": ["NTT", "TTT", "bar_total"], "facts": CHART,
        "balance": balance(CHART), "usable_as_calibration_target": False,
        "method": "人工核读校方柱状图标签。锁定原件并逐段对照颜色和高度。未标出的 TTT 保留空白。",
        "limits": "原图注含纯教学或教学/研究/公共服务岗位，排除有终身教职的行政人员和研究教师。与页眉有差，不推断实际教本科者、人数或可用工时。",
    }
    validate(data)
    return data
