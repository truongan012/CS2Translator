#!/usr/bin/env python3

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parent.parent
EXCEL_PATH = ROOT / "differences" / "value_differences.xlsx"
JSON_PATH = ROOT / "differences" / "value_differences.json"


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    for key, value in data.items():
        if not isinstance(value, dict):
            raise ValueError(f"Giá trị của key {key!r} phải là một object")

    return data


def import_mine(excel_path: Path, json_path: Path) -> int:
    data = load_json_object(json_path)
    workbook = load_workbook(excel_path, read_only=True, data_only=True)
    try:
        worksheet = workbook.active
        rows = worksheet.iter_rows(values_only=True)
        headers = next(rows, None)
        if headers is None:
            raise ValueError(f"{excel_path} không có hàng tiêu đề")

        key_columns = [index for index, value in enumerate(headers) if value == "key"]
        mine_columns = [index for index, value in enumerate(headers) if value == "mine"]
        if len(key_columns) != 1 or len(mine_columns) != 1:
            raise ValueError(
                f"{excel_path} phải có đúng một cột 'key' và một cột 'mine'"
            )

        key_column = key_columns[0]
        mine_column = mine_columns[0]
        imported_keys: set[str] = set()

        for row_number, row in enumerate(rows, start=2):
            key = row[key_column] if key_column < len(row) else None
            mine = row[mine_column] if mine_column < len(row) else None
            if key is None and mine is None:
                continue

            if not isinstance(key, str) or not key:
                raise ValueError(f"Hàng {row_number}: giá trị 'key' phải là chuỗi")
            if not isinstance(mine, str):
                raise ValueError(f"Hàng {row_number}: giá trị 'mine' phải là chuỗi")
            if key in imported_keys:
                raise ValueError(f"Hàng {row_number}: key {key!r} bị lặp")
            if key not in data:
                raise ValueError(f"Hàng {row_number}: không tìm thấy key {key!r} trong JSON")

            data[key]["mine"] = mine.replace("\r\n", "\n").replace("\r", "\n")
            imported_keys.add(key)
    finally:
        workbook.close()

    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=json_path.parent,
            delete=False,
        ) as file:
            temporary_path = file.name
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temporary_path, json_path)
    except OSError:
        if temporary_path is not None:
            Path(temporary_path).unlink(missing_ok=True)
        raise

    return len(imported_keys)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Nhập cột mine từ Excel vào các object tương ứng trong JSON."
    )
    parser.add_argument(
        "--excel", type=Path, default=EXCEL_PATH, help="File Excel nguồn"
    )
    parser.add_argument(
        "--json", type=Path, default=JSON_PATH, help="File JSON cần cập nhật"
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        count = import_mine(args.excel, args.json)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi nhập cột mine: {error}", file=sys.stderr)
        return 1

    print(f"Đã nhập cột mine cho {count} object vào: {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
