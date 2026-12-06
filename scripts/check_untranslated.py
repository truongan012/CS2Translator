#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT / "logs"
VI_DIACRITICS = set(
    "àáảãạâầấẩẫậăằắẳẵặèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
)


def looks_like_vietnamese(text: str) -> bool:
    if not text or not text.strip():
        return False

    return any(character in VI_DIACRITICS for character in text.casefold())


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def find_untranslated(data: dict[str, Any]) -> dict[str, Any]:
    untranslated = {}

    for key, value in data.items():
        if isinstance(value, str):
            if not looks_like_vietnamese(value):
                untranslated[key] = value
        else:
            untranslated[key] = value

    return untranslated


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Tìm các cặp key-value có value chưa được dịch sang tiếng Việt."
    )
    parser.add_argument("input", type=Path, help="File JSON cần kiểm tra")
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()
    output_path = LOG_DIR / f"untranslated_{args.input.stem}.json"

    try:
        data = load_json_object(args.input)
        untranslated = find_untranslated(data)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(untranslated, file, ensure_ascii=False, indent=2)
            file.write("\n")
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi kiểm tra file JSON: {error}", file=sys.stderr)
        return 1

    print("Hoàn tất.")
    print(f"Tổng giá trị: {len(data)}")
    print(f"Giá trị được đánh dấu chưa dịch: {len(untranslated)}")
    print(f"File xuất: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
