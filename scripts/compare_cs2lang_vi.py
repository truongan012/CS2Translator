#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
EN_PATH = ROOT / "input" / "en.json"
CS2LANG_PATH = ROOT / "referrence" / "cs2lang.json"
VI_PATH = ROOT / "input" / "vi.json"
OUTPUT_DIR = ROOT / "differences"


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def sorted_mapping(mapping: dict[str, Any]) -> dict[str, Any]:
    return {key: mapping[key] for key in sorted(mapping)}


def write_json(path: Path, data: dict[str, Any]) -> None:
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def compare(
    en: dict[str, Any],
    cs2lang: dict[str, Any],
    vi: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    cs2lang_keys = set(cs2lang)
    vi_keys = set(vi)

    vi_only = sorted_mapping({key: vi[key] for key in vi_keys - cs2lang_keys})
    cs2lang_only = sorted_mapping({key: cs2lang[key] for key in cs2lang_keys - vi_keys})
    value_differences = sorted_mapping(
        {
            key: {
                "en": en[key],
                "cs2lang": cs2lang[key],
                "vi": vi[key],
            }
            for key in cs2lang_keys & vi_keys & en.keys()
            if en[key] not in (None, "")
            and (
                cs2lang[key] != vi[key]
                or en[key] != cs2lang[key]
                or en[key] != vi[key]
            )
        }
    )

    return vi_only, cs2lang_only, value_differences


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="So sánh value giữa input/en.json, cs2lang.json và input/vi.json."
    )
    parser.add_argument(
        "--en",
        type=Path,
        default=EN_PATH,
        help="Đường dẫn file en.json",
    )
    parser.add_argument(
        "--cs2lang",
        type=Path,
        default=CS2LANG_PATH,
        help="Đường dẫn file cs2lang JSON",
    )
    parser.add_argument(
        "--vi",
        type=Path,
        default=VI_PATH,
        help="Đường dẫn file vi JSON",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_DIR,
        help="Thư mục chứa kết quả",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        en = load_json_object(args.en)
        cs2lang = load_json_object(args.cs2lang)
        vi = load_json_object(args.vi)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi đọc JSON: {error}", file=sys.stderr)
        return 1

    vi_only, cs2lang_only, value_differences = compare(en, cs2lang, vi)
    args.output.mkdir(parents=True, exist_ok=True)

    outputs = {
        "vi_only.json": vi_only,
        "cs2lang_only.json": cs2lang_only,
        "value_differences.json": value_differences,
    }

    try:
        for filename, data in outputs.items():
            write_json(args.output / filename, data)
    except OSError as error:
        print(f"Lỗi ghi file: {error}", file=sys.stderr)
        return 1

    print(f"Da tao ket qua trong: {args.output}")
    print(f"Key chi co trong vi.json: {len(vi_only)}")
    print(f"Key chi co trong cs2lang.json: {len(cs2lang_only)}")
    print(f"Key trung nhung gia tri khac: {len(value_differences)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
