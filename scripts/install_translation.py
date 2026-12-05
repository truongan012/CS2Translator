#!/usr/bin/env python3

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODS_PATH = (
    Path.home()
    / "AppData"
    / "LocalLow"
    / "Colossal Order"
    / "Cities Skylines II"
    / ".cache"
    / "Mods"
    / "pdx_mods"
)
MOD_VI_PATH = ROOT / "output" / "mod_vi.json"
VI_PATH = ROOT / "output" / "vi.json"


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def find_mod_directory(mods_path: Path, marker_file: str) -> Path:
    if not mods_path.is_dir():
        raise FileNotFoundError(f"Không tìm thấy thư mục mod: {mods_path}")

    matches = [
        path
        for path in mods_path.iterdir()
        if path.is_dir() and (path / marker_file).is_file()
    ]
    if not matches:
        raise FileNotFoundError(
            f"Không tìm thấy mod chứa {marker_file} trong {mods_path}"
        )
    if len(matches) > 1:
        raise ValueError(
            f"Tìm thấy nhiều mod chứa {marker_file}: "
            + ", ".join(str(path) for path in matches)
        )

    return matches[0]


def copy_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = destination.with_name(f"{destination.name}.tmp")

    try:
        shutil.copy2(source, temporary_path)
        temporary_path.replace(destination)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def backup_file(path: Path) -> Path | None:
    if not path.exists():
        return None

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    backup_path = path.with_name(f"{path.name}.bak.{timestamp}")
    suffix = 1
    while backup_path.exists():
        backup_path = path.with_name(f"{path.name}.bak.{timestamp}.{suffix}")
        suffix += 1

    shutil.copy2(path, backup_path)
    return backup_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Cài đặt bản dịch vào các mod Cities: Skylines II."
    )
    parser.add_argument(
        "--mods-path",
        type=Path,
        default=DEFAULT_MODS_PATH,
        help=f"Thư mục pdx_mods (mặc định: {DEFAULT_MODS_PATH})",
    )
    parser.add_argument(
        "--mod-vi",
        type=Path,
        default=MOD_VI_PATH,
        help=f"File mod_vi.json (mặc định: {MOD_VI_PATH})",
    )
    parser.add_argument(
        "--vi",
        type=Path,
        default=VI_PATH,
        help=f"File vi.json (mặc định: {VI_PATH})",
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        load_json_object(args.mod_vi)
        load_json_object(args.vi)
        i18n_mod = find_mod_directory(args.mods_path, "I18NEverywhere.dll")
        vietnamese_mod = find_mod_directory(
            args.mods_path, "VietnameseLocalization.dll"
        )

        mod_vi_destination = (
            i18n_mod / "Localization" / "en-US" / "mod_vi.json"
        )
        vi_destination = vietnamese_mod / "vi.json"
        backup_path = backup_file(vi_destination)

        copy_file(args.mod_vi, mod_vi_destination)
        copy_file(args.vi, vi_destination)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi cài đặt bản dịch: {error}", file=sys.stderr)
        return 1

    print(f"Đã cài {args.mod_vi} vào {mod_vi_destination}")
    if backup_path is not None:
        print(f"Đã sao lưu vi.json cũ tại {backup_path}")
    print(f"Đã cài {args.vi} vào {vi_destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
