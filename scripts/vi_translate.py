#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
EN_PATH = ROOT / "input" / "en.json"
VI_PATH = ROOT / "input" / "vi.json"
MY_UPDATE_PATH = ROOT / "referrence" / "my_update.json"
OUTPUT_PATH = ROOT / "output" / "vi.json"
MISSING_PATH = ROOT / "logs" / "missing_vi_keys.json"


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def translate(
    en: dict[str, Any],
    vi: dict[str, Any],
    my_update: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    result: dict[str, Any] = {}
    missing: dict[str, Any] = {}

    for key, english_value in en.items():
        if key in my_update:
            result[key] = my_update[key]
        elif key in vi:
            result[key] = vi[key]
        else:
            result[key] = english_value
            missing[key] = english_value

    return result, missing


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
            "Tạo vi.json từ en.json, ưu tiên bản dịch trong my_update.json "
            "so với input/vi.json."
        )
    )
    parser.add_argument("--en", type=Path, default=EN_PATH, help="File en JSON")
    parser.add_argument("--vi", type=Path, default=VI_PATH, help="File vi JSON")
    parser.add_argument(
        "--my-update",
        type=Path,
        default=MY_UPDATE_PATH,
        help="File JSON cập nhật thủ công, được ưu tiên cao nhất",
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
        help=f"File TXT ghi các key thiếu (mặc định: {MISSING_PATH})",
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        en = load_json_object(args.en)
        vi = load_json_object(args.vi)
        my_update = load_json_object(args.my_update)
        result, missing = translate(en, vi, my_update)

        write_json_object(args.output, result)
        write_json_object(args.missing_output, missing)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi tạo file dịch tiếng Việt: {error}", file=sys.stderr)
        return 1

    print(f"Đã tạo {args.output} với {len(result)} key")
    print(
        f"Thiếu bản dịch cho {len(missing)} key; "
        f"đã ghi vào {args.missing_output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
