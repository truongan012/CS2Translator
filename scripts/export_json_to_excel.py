#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font


ROOT = Path(__file__).resolve().parent.parent
INPUT_PATH = ROOT / "differences" / "value_differences.json"
OUTPUT_PATH = ROOT / "differences" / "value_differences.xlsx"
HEADERS = ("key", "en", "cs2lang", "vi")


def load_translations(path: Path) -> dict[str, dict[str, str]]:
    with path.open("r", encoding="utf-8-sig") as file:
        data: Any = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    translations: dict[str, dict[str, str]] = {}
    for key, values in data.items():
        if not isinstance(values, dict):
            raise ValueError(f"Giá trị của key {key!r} phải là một object")

        row: dict[str, str] = {}
        for column in HEADERS[1:]:
            value = values.get(column, "")
            if value is None:
                value = ""
            if not isinstance(value, str):
                raise ValueError(f"Giá trị {column!r} của key {key!r} phải là chuỗi")
            row[column] = value.replace("\r\n", "\n").replace("\r", "\n")
        translations[key] = row

    return translations


def export_to_excel(translations: dict[str, dict[str, str]], path: Path) -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Translations"
    worksheet.append(HEADERS)

    for cell in worksheet[1]:
        cell.font = Font(bold=True)

    for key, values in translations.items():
        worksheet.append((key, values["en"], values["cs2lang"], values["vi"]))
        for cell in worksheet[worksheet.max_row]:
            cell.data_type = "s"

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    for column in worksheet.columns:
        column_letter = column[0].column_letter
        max_length = max(len(str(cell.value or "")) for cell in column)
        worksheet.column_dimensions[column_letter].width = min(max_length + 2, 80)

    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Chuyển JSON bản dịch thành file Excel gồm key, en, cs2lang và vi."
    )
    parser.add_argument("--input", type=Path, default=INPUT_PATH, help="File JSON đầu vào")
    parser.add_argument(
        "--output", type=Path, default=OUTPUT_PATH, help="File Excel đầu ra"
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()
    try:
        translations = load_translations(args.input)
        export_to_excel(translations, args.output)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi xuất Excel: {error}", file=sys.stderr)
        return 1

    print(f"Đã xuất {len(translations)} key vào: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
