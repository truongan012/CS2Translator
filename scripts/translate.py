#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
EN_PATH = ROOT / "input" / "en.json"
VI_PATH = ROOT / "referrence" / "vi.json"
MOD_EN_PATH = ROOT / "input" / "mod_en.json"
MOD_VI_PATH = ROOT / "referrence" / "mod_vi.json"
OUTPUT_PATH = ROOT / "output" / "vi.json"
MOD_OUTPUT_PATH = ROOT / "output" / "mod_vi.json"
MISSING_PATH = ROOT / "logs" / "missing_vi_keys.json"
MOD_MISSING_PATH = ROOT / "logs" / "missing_mod_vi_keys.json"


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def translate(
    source: dict[str, Any],
    translations: dict[str, Any],
    overrides: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    result: dict[str, Any] = {}
    missing: dict[str, Any] = {}

    for key, source_value in source.items():
        if overrides is not None and key in overrides:
            result[key] = overrides[key]
        elif key in translations:
            result[key] = translations[key]
        else:
            result[key] = source_value
            missing[key] = source_value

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
            "Tạo JSON dịch theo các key của file nguồn, ưu tiên bản dịch "
            "override nếu được cung cấp."
        )
    )
    parser.add_argument(
        "source",
        nargs="?",
        type=Path,
        help="File JSON nguồn (mặc định: input/en.json)",
    )
    parser.add_argument(
        "translations",
        nargs="?",
        type=Path,
        help="File JSON chứa bản dịch (mặc định: referrence/vi.json)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="File JSON đầu ra (mặc định được suy ra từ file nguồn)",
    )
    parser.add_argument(
        "--missing-output",
        type=Path,
        help="File JSON ghi các key thiếu bản dịch (mặc định được suy ra từ file nguồn)",
    )
    parser.add_argument(
        "--overrides",
        type=Path,
        help="File JSON bản dịch ưu tiên cao hơn file translations",
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    source_path = args.source or EN_PATH
    is_mod = source_path.name.casefold() == MOD_EN_PATH.name.casefold()
    translations_path = args.translations or (MOD_VI_PATH if is_mod else VI_PATH)
    output_path = args.output or (MOD_OUTPUT_PATH if is_mod else OUTPUT_PATH)
    missing_path = args.missing_output or (
        MOD_MISSING_PATH if is_mod else MISSING_PATH
    )

    try:
        source = load_json_object(source_path)
        translations = load_json_object(translations_path)
        overrides = (
            load_json_object(args.overrides) if args.overrides is not None else None
        )
        result, missing = translate(source, translations, overrides)

        write_json_object(output_path, result)
        write_json_object(missing_path, missing)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi tạo file dịch JSON: {error}", file=sys.stderr)
        return 1

    print(f"Đã tạo {output_path} với {len(result)} key")
    print(
        f"Thiếu bản dịch cho {len(missing)} key; "
        f"đã ghi vào {missing_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
