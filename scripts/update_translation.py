#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def write_json_object(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(f"{path.name}.tmp")

    try:
        with temporary_path.open("w", encoding="utf-8-sig", newline="\n") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Cập nhật giá trị trong file JSON đầu ra từ file đầu vào."
    )
    parser.add_argument(
        "input",
        type=Path,
        help="File JSON chứa các key/value cần cập nhật",
    )
    parser.add_argument(
        "output",
        type=Path,
        help="File JSON cần cập nhật",
    )
    parser.add_argument(
        "--add-missing",
        action="store_true",
        help="Thêm key từ input nếu key đó chưa có trong output",
    )
    return parser.parse_args()


def update_translation(
    updates: dict[str, Any],
    output: dict[str, Any],
    add_missing: bool = False,
) -> tuple[int, int, int]:
    changed = 0
    added = 0
    skipped = 0

    for key, value in updates.items():
        if key not in output:
            if add_missing:
                output[key] = value
                added += 1
            else:
                skipped += 1
        elif output[key] != value:
            output[key] = value
            changed += 1

    return changed, added, skipped


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        updates = load_json_object(args.input)
        output = load_json_object(args.output)
        changed, added, skipped = update_translation(
            updates, output, add_missing=args.add_missing
        )
        write_json_object(args.output, output)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi cập nhật JSON: {error}", file=sys.stderr)
        return 1

    print(
        f"Đã cập nhật {changed} giá trị, thêm {added} key, bỏ qua {skipped} key "
        f"không có trong output; nguồn: {args.input}, đích: {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
