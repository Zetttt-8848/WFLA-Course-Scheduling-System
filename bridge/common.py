"""Strict, offline CSV I/O shared by the two command line tools."""
import csv
import io
from pathlib import Path


def read_csv(raw):
    """Parse UTF-8 CSV content, preserving leading zeroes in codes."""
    if isinstance(raw, bytes):
        try:
            raw = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("请将 CSV 保存为 UTF-8 编码") from exc
    if not isinstance(raw, str) or "\0" in raw:
        raise ValueError("需要 UTF-8 CSV 文本")
    reader = csv.reader(io.StringIO(raw.lstrip("\ufeff"), newline=""), strict=True)
    try:
        fields = [field.strip() for field in next(reader, [])]
        if not fields or not all(fields) or len(fields) != len(set(fields)):
            raise ValueError("CSV 表头为空或重复")
        rows = []
        for values in reader:
            if not values:
                continue
            if len(values) != len(fields):
                raise ValueError(f"CSV 第 {reader.line_num} 行列数与表头不符")
            rows.append(dict(zip(fields, (cell.strip() for cell in values))))
    except csv.Error as exc:
        raise ValueError(f"CSV 第 {reader.line_num} 行格式错误") from exc
    if not rows:
        raise ValueError("CSV 只有表头，缺少数据行")
    return rows


def load(path):
    return read_csv(Path(path).read_bytes())


def save(path, fields, rows):
    with Path(path).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def records(rows, fields, label):
    if not isinstance(rows, list):
        raise ValueError(f"{label}必须是记录列表")
    for i, row in enumerate(rows, 2):
        if not isinstance(row, dict) or not set(fields) <= row.keys():
            raise ValueError(f"{label}第 {i} 行应含字段 {'、'.join(fields)}")
        yield i, row


def number(value, label, minimum=1, maximum=None):
    s = str(value).strip()
    if s.isascii() and s.isdigit() and len(s) <= 9:
        n = int(s)
        if n >= minimum and (maximum is None or n <= maximum):
            return n
    raise ValueError(f"{label}不是有效整数，请核对范围")


def day_of(row):
    return number(row["星期"], "星期（1 至 7）", maximum=7)


def code(value, label, *, optional=False):
    if value is None:
        value = ""
    if type(value) not in (str, int):
        raise ValueError(f"{label}编码格式错误")
    s = str(value).strip()
    if s in ("", "?", "？", "未知"):
        if optional:
            return ""
        raise ValueError(f"缺少{label}编码")
    if s.startswith(("=", "+", "-", "@")) or any(c in s for c in ";；\r\n\t\0"):
        raise ValueError(f"{label}含公式前缀、分隔符或控制字符，请改用普通代号")
    return s
