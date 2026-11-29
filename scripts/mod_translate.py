#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
SOURCE_PATH = ROOT / "input" / "mod_en.json"
TRANSLATED_PATH = ROOT / "referrence" / "my_mod_translated.json"
OUTPUT_PATH = ROOT / "output" / "mod_vi.json"
MISSING_PATH = ROOT / "logs" / "missing_mod_vi_keys.json"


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
        with temporary_path.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Thay value trong file JSON nguồn bằng value tương ứng "
            "từ file dịch thủ công."
        )
    )
    parser.add_argument(
        "source",
        nargs="?",
        type=Path,
        default=SOURCE_PATH,
        help=f"File JSON gốc chứa các key/value nguồn (mặc định: {SOURCE_PATH})",
    )
    parser.add_argument(
        "translated",
        nargs="?",
        type=Path,
        default=TRANSLATED_PATH,
        help=f"File JSON dịch thủ công (mặc định: {TRANSLATED_PATH})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_PATH,
        help=f"File JSON đầu ra (mặc định: {OUTPUT_PATH})",
    )
    parser.add_argument(
        "--missing-output",
        type=Path,
        default=MISSING_PATH,
        help=f"File JSON ghi các key thiếu bản dịch (mặc định: {MISSING_PATH})",
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        source = load_json_object(args.source)
        translated = load_json_object(args.translated)

        result: dict[str, Any] = {}
        missing: dict[str, Any] = {}

        for key, source_value in source.items():
            if key in translated:
                result[key] = translated[key]
            else:
                result[key] = source_value
                missing[key] = source_value

        write_json_object(args.output, result)
        write_json_object(args.missing_output, missing)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi dịch thủ công JSON: {error}", file=sys.stderr)
        return 1

    print(f"Đã tạo {args.output} với {len(result)} key")
    print(
        f"Thiếu bản dịch cho {len(missing)} key; "
        f"đã ghi vào {args.missing_output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
