"""Check the public workbook against every source field. No external fetches."""
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from openpyxl import load_workbook

from .registry import build
from .reports import workbook_sheets

PUBLIC = Path(__file__).with_name("campus-sources.xlsx")


def test_public_campus_source_book():
    expected = workbook_sheets(build())
    book = load_workbook(PUBLIC)
    assert book.sheetnames == list(expected)
    links = set()
    for sheet in book:
        assert sheet.sheet_state == "visible" and sheet.freeze_panes == "B2"
        assert [t.ref for t in sheet.tables.values()] == [sheet.dimensions]
        for cells, values in zip(sheet.rows, expected[sheet.title], strict=True):
            for cell, source in zip(cells, values, strict=True):
                assert cell.data_type not in ("f", "e")
                assert cell.comment is None
                if isinstance(source, str) and source.startswith("https://"):
                    assert cell.value == "查看来源" and cell.hyperlink.target == source
                    links.add(source)
                else:
                    assert cell.hyperlink is None
                    assert cell.value == (None if source == "" else source)
    assert not book.defined_names
    with ZipFile(PUBLIC) as release:
        assert all(n.endswith((".rels", ".xml")) for n in release.namelist())
        outside = set()
        for path in release.namelist():
            if path.endswith(".rels"):
                for rel in ElementTree.fromstring(release.read(path)):
                    if rel.get("TargetMode") == "External":
                        assert rel.get("Type").endswith("/hyperlink")
                        outside.add(rel.get("Target"))
        assert links and outside == links
