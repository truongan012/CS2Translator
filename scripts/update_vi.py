#!/usr/bin/env python3

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
REFERENCE_VI_PATH = ROOT / "referrence" / "vi.json"
OUTPUT_VI_PATH = ROOT / "output" / "vi.json"
DEFAULT_INPUT_PATH = ROOT / "referrence" / "asset_names_vi.json"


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
        description=(
            "Cập nhật giá trị trong output/vi.json từ một file JSON đầu vào."
        )
    )
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        default=DEFAULT_INPUT_PATH,
        help=f"File JSON chứa các key/value cập nhật (mặc định: {DEFAULT_INPUT_PATH})",
    )
    parser.add_argument(
        "--reference",
        type=Path,
        default=REFERENCE_VI_PATH,
        help=f"File vi.json dùng làm bản gốc (mặc định: {REFERENCE_VI_PATH})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_VI_PATH,
        help=f"File vi.json cần cập nhật (mặc định: {OUTPUT_VI_PATH})",
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        updates = load_json_object(args.input)

        if not args.output.exists():
            args.output.parent.mkdir(parents=True, exist_ok=True)
            if not args.reference.is_file():
                raise FileNotFoundError(
                    f"Không tìm thấy file tham chiếu: {args.reference}"
                )
            shutil.copyfile(args.reference, args.output)
            print(f"Đã copy {args.reference} sang {args.output}")

        vi = load_json_object(args.output)

        changed = 0
        added = 0
        for key, value in updates.items():
            if key not in vi:
                vi[key] = value
                added += 1
            elif vi[key] != value:
                vi[key] = value
                changed += 1

        write_json_object(args.output, vi)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi cập nhật JSON: {error}", file=sys.stderr)
        return 1

    print(
        f"Đã cập nhật {changed} giá trị và thêm {added} key "
        f"từ {args.input} vào {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
