#!/usr/bin/env python3

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
CS2LANG_PATH = ROOT / "cs2lang.json"
VI_PATH = ROOT / "referrence" / "vi.json"
ASSET_NAME_PREFIXES = tuple(
    f"Assets.{name}:"
    for name in (
        "ALLEY_NAME",
        "BRIDGE_NAME",
        "CITY_NAME",
        "DAM_NAME",
        "DISTRICT_NAME",
        "HIGHWAY_NAME",
        "STREET_NAME",
    )
)


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def update_asset_names(
    cs2lang: dict[str, Any],
    vi: dict[str, Any],
) -> tuple[int, int]:
    target_keys = [
        key for key in vi if key.startswith(ASSET_NAME_PREFIXES)
    ]
    missing_keys = [key for key in target_keys if key not in cs2lang]
    if missing_keys:
        preview = ", ".join(missing_keys[:10])
        raise ValueError(
            f"cs2lang.json thiếu {len(missing_keys)} key cần thay thế: {preview}"
        )

    changed = 0
    for key in target_keys:
        if vi[key] != cs2lang[key]:
            vi[key] = cs2lang[key]
            changed += 1

    return len(target_keys), changed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Thay giá trị các key ALLEY_NAME, BRIDGE_NAME, CITY_NAME và "
            "DAM_NAME, DISTRICT_NAME, HIGHWAY_NAME, STREET_NAME trong vi.json "
            "bằng giá trị từ cs2lang.json."
        )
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
        help="Đường dẫn file vi JSON sẽ được cập nhật",
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        cs2lang = load_json_object(args.cs2lang)
        vi = load_json_object(args.vi)
        total, changed = update_asset_names(cs2lang, vi)

        with args.vi.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(vi, file, ensure_ascii=False, indent=2)
            file.write("\n")
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi cập nhật JSON: {error}", file=sys.stderr)
        return 1

    print(f"Đã kiểm tra {total} key; cập nhật {changed} giá trị trong {args.vi}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
