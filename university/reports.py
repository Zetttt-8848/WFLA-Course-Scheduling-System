"""Portable report writer shared by the command line and local exports."""
from datetime import date, time
from pathlib import Path
from unicodedata import east_asian_width
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


def export_book(path, sheets):
    """Materialize values, escaping imported text, and check round-trip row counts."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)
    lengths = {}
    for number, (title, rows) in enumerate(sheets.items(), 1):
        ws = wb.create_sheet(title)
        ws.sheet_view.showGridLines = False
        rows = iter(rows)
        labels = next(rows)
        widths = [max(14, len(name)*2+5) for name in labels]
        ws.append(labels)
        ws.freeze_panes = "B2"
        for row in rows:
            if len(row) != len(labels):
                raise ValueError((title, row))
            ws.append(row)
            for i, value in enumerate(row):
                if isinstance(value, str) and not value.startswith("https://"):
                    widths[i] = max(widths[i], min(52, 3 + sum(
                        2 if east_asian_width(c) in "WFA" else 1 for c in value)))
        lengths[title] = ws.max_row
        for i, width in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        for j, cells in enumerate(ws, 1):
            height = 24
            for i, cell in enumerate(cells):
                cell.alignment = Alignment(vertical="center", horizontal="center" if j == 1 else None,
                                           wrap_text=True)
                if j == 1:
                    cell.fill = PatternFill("solid", fgColor="173C50")
                    cell.font = Font(name="Arial", bold=True, color="FFFFFF")
                elif isinstance(cell.value, str):
                    cell.data_type = "s"
                    if cell.value.startswith("https://"):
                        cell.hyperlink = cell.value
                        cell.value = "查看来源"
                        cell.style = "Hyperlink"
                    else:
                        n = sum(2 if east_asian_width(c) in "WFA" else 1 for c in cell.value)
                        height = max(height, min(385, 21 * (1+n // (widths[i]-3))))
                elif isinstance(cell.value, date):
                    cell.number_format = "yyyy-mm-dd"
                elif isinstance(cell.value, time):
                    cell.number_format = "hh:mm"
            ws.row_dimensions[j].height = height
        if ws.max_row > 1:
            t = Table(displayName="Report" + str(number), ref=ws.dimensions)
            t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
            ws.add_table(t)
    wb.save(path)
    with path.open("rb") as f:
        check = load_workbook(f, read_only=True)
        try:
            if {s.title:s.max_row for s in check} != lengths:
                raise ValueError("Row count mismatch after export")
        finally:
            check.close()
