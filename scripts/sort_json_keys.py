import argparse
import json
import sys
from pathlib import Path


def collect_json_files(paths: list[Path], recursive: bool) -> list[Path]:
    files = []
    for path in paths:
        if path.is_dir():
            candidates = path.rglob("*") if recursive else path.iterdir()
            files.extend(
                candidate
                for candidate in candidates
                if candidate.is_file() and candidate.suffix.lower() == ".json"
            )
        elif path.is_file() and path.suffix.lower() == ".json":
            files.append(path)
        else:
            raise FileNotFoundError(f"JSON file or directory not found: {path}")

    return sorted(set(files))


def sort_json_file(path: Path) -> None:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"Top-level JSON value must be an object: {path}")

    with path.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, sort_keys=True)
        file.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sắp xếp key trong các file JSON theo thứ tự alphabet."
    )
    parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="File JSON hoặc thư mục cần xử lý.",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Quét thư mục con khi đầu vào là thư mục.",
    )
    args = parser.parse_args()

    try:
        files = collect_json_files(args.paths, args.recursive)
    except OSError as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 1

    if not files:
        print("Không tìm thấy file JSON nào.", file=sys.stderr)
        return 1

    failed = False
    for path in files:
        try:
            sort_json_file(path)
            print(f"Sorted: {path}")
        except (OSError, json.JSONDecodeError, ValueError) as error:
            print(f"Failed to process {path}: {error}", file=sys.stderr)
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
