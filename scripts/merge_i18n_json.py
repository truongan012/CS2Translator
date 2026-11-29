import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = (
    Path.home()
    / "AppData"
    / "LocalLow"
    / "Colossal Order"
    / "Cities Skylines II"
    / "ModsData"
    / "I18NEverywhere"
)
OUTPUT_DIR = ROOT / "input"


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def merge_files(files: list[Path]) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    for path in sorted(files):
        merged.update(load_json_object(path))
    return merged


def write_json_object(path: Path, data: dict[str, Any]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="\n") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

    if not SOURCE_DIR.is_dir():
        print(f"Không tìm thấy thư mục dữ liệu: {SOURCE_DIR}", file=sys.stderr)
        return 1

    files = [
        path
        for path in SOURCE_DIR.iterdir()
        if path.is_file() and path.suffix.lower() == ".json"
    ]
    groups = {
        "en.json": [path for path in files if "[A]" in path.name],
        "mod_en.json": [path for path in files if "[M]" in path.name],
    }

    if not any(groups.values()):
        print(f"Không tìm thấy file JSON có tên chứa [A] hoặc [M] trong {SOURCE_DIR}", file=sys.stderr)
        return 1

    missing_groups = [
        output_name for output_name, source_files in groups.items() if not source_files
    ]
    if missing_groups:
        print(
            "Không tìm thấy file nguồn cho: " + ", ".join(missing_groups),
            file=sys.stderr,
        )
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        for output_name, source_files in groups.items():
            output_path = OUTPUT_DIR / output_name
            write_json_object(output_path, merge_files(source_files))
            print(f"Đã gộp {len(source_files)} file vào {output_path}")
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi khi gộp JSON: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
