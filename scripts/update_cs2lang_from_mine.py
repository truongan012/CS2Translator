#!/usr/bin/env python3

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
DIFFERENCES_PATH = ROOT / "differences" / "value_differences.json"
CS2LANG_PATH = ROOT / "referrence" / "cs2lang.json"
MY_UPDATE_PATH = ROOT / "referrence" / "my_update.json"


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def write_json_object(path: Path, data: dict[str, Any]) -> None:
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            delete=False,
        ) as file:
            temporary_path = file.name
            json.dump(data, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temporary_path, path)
    except OSError:
        if temporary_path is not None:
            Path(temporary_path).unlink(missing_ok=True)
        raise


def update_files(
    differences_path: Path,
    cs2lang_path: Path,
    my_update_path: Path,
) -> tuple[int, int]:
    differences = load_json_object(differences_path)
    cs2lang = load_json_object(cs2lang_path)
    my_update: dict[str, str] = {}

    for key, values in differences.items():
        if not isinstance(values, dict):
            raise ValueError(f"Giá trị của key {key!r} phải là một object")
        mine = values.get("mine")
        vi = values.get("vi")
        if not isinstance(mine, str) or not isinstance(vi, str):
            raise ValueError(
                f"Key {key!r} phải có giá trị 'mine' và 'vi' là chuỗi"
            )
        if key not in cs2lang:
            raise ValueError(f"Không tìm thấy key {key!r} trong {cs2lang_path}")

        cs2lang[key] = mine
        if mine != vi:
            my_update[key] = mine

    write_json_object(cs2lang_path, cs2lang)
    write_json_object(my_update_path, dict(sorted(my_update.items())))
    return len(differences), len(my_update)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Cập nhật cs2lang.json từ cột mine và ghi các giá trị mine khác vi "
            "vào my_update.json."
        )
    )
    parser.add_argument(
        "--differences", type=Path, default=DIFFERENCES_PATH,
        help="File JSON chứa các object en/cs2lang/vi/mine",
    )
    parser.add_argument(
        "--cs2lang", type=Path, default=CS2LANG_PATH,
        help="File cs2lang JSON cần cập nhật",
    )
    parser.add_argument(
        "--my-update", type=Path, default=MY_UPDATE_PATH,
        help="File JSON nhận các key có mine khác vi",
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        updated, differing = update_files(
            args.differences, args.cs2lang, args.my_update
        )
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi cập nhật cs2lang: {error}", file=sys.stderr)
        return 1

    print(f"Đã cập nhật {updated} key trong {args.cs2lang}")
    print(f"Đã ghi {differing} key mine khác vi vào {args.my_update}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
