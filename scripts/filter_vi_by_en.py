#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
EN_PATH = ROOT / "referrence" / "en.json"
VI_PATH = ROOT / "referrence" / "vi.json"
FILTERED_VI_PATH = ROOT / "referrence" / "vi_filtered.json"
MISSING_KEYS_PATH = ROOT / "referrence" / "keys_missing_in_vi.txt"


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def filter_translations(
    en: dict[str, Any],
    vi: dict[str, Any],
) -> tuple[dict[str, Any], list[str]]:
    filtered_vi = {key: value for key, value in vi.items() if key in en}
    missing_keys = sorted(en.keys() - vi.keys())
    return filtered_vi, missing_keys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Giữ lại trong vi.json các key có trong en.json và liệt kê "
            "key còn thiếu trong file TXT."
        )
    )
    parser.add_argument("--en", type=Path, default=EN_PATH, help="File en JSON")
    parser.add_argument("--vi", type=Path, default=VI_PATH, help="File vi JSON")
    parser.add_argument(
        "--output",
        type=Path,
        default=FILTERED_VI_PATH,
        help="File JSON đầu ra sau khi lọc (mặc định: referrence/vi_filtered.json)",
    )
    parser.add_argument(
        "--missing-output",
        type=Path,
        default=MISSING_KEYS_PATH,
        help=(
            "File TXT chứa key có trong en.json nhưng thiếu trong vi.json "
            "(mặc định: referrence/keys_missing_in_vi.txt)"
        ),
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        en = load_json_object(args.en)
        vi = load_json_object(args.vi)
        filtered_vi, missing_keys = filter_translations(en, vi)

        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.missing_output.parent.mkdir(parents=True, exist_ok=True)

        with args.output.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(filtered_vi, file, ensure_ascii=False, indent=2)
            file.write("\n")

        with args.missing_output.open("w", encoding="utf-8", newline="\n") as file:
            file.writelines(f"{key}\n" for key in missing_keys)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi lọc file: {error}", file=sys.stderr)
        return 1

    print(f"Đã ghi {len(filtered_vi)} key vào: {args.output}")
    print(f"Key có trong en.json nhưng thiếu trong vi.json: {len(missing_keys)}")
    print(f"Đã ghi danh sách key thiếu vào: {args.missing_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
