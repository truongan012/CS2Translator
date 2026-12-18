#!/usr/bin/env python3

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent
SOURCE_PATH = ROOT / "input" / "en.json"
TRANSLATED_PATH = ROOT / "output" / "vi_ai.json"
REPORT_PATH = ROOT / "logs" / "translation_structure_check.json"


def load_json_object(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một object JSON ở cấp cao nhất")

    return data


def flatten_json(value: Any, prefix: str = "") -> dict[str, Any]:
    if isinstance(value, dict):
        flattened: dict[str, Any] = {}
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            flattened.update(flatten_json(item, path))
        return flattened

    if isinstance(value, list):
        flattened = {}
        for index, item in enumerate(value):
            path = f"{prefix}[{index}]"
            flattened.update(flatten_json(item, path))
        return flattened

    return {prefix: value}


def extract_token_order(text: str) -> list[str]:
    return re.findall(r"__\w+\d+__", text)


def count_bold_segments(text: str) -> int:
    return len(re.findall(r"\*\*.*?\*\*", text))


def extract_icon_bold_pattern(text: str) -> list[str]:
    return re.findall(r"(__ICON_[A-Z0-9_]+__)\s*\*\*", text)


def validate_structure(original: str, translated: str) -> list[str]:
    errors: list[str] = []

    if extract_token_order(original) != extract_token_order(translated):
        errors.append("TOKEN_ORDER_MISMATCH")

    if count_bold_segments(original) != count_bold_segments(translated):
        errors.append("BOLD_SEGMENT_MISMATCH")

    if extract_icon_bold_pattern(original) != extract_icon_bold_pattern(translated):
        errors.append("ICON_BOLD_RELATION_CHANGED")

    orig_links = re.findall(r"<([^>]+)>", original)
    translated_links = re.findall(r"<([^>]+)>", translated)

    if len(orig_links) != len(translated_links):
        errors.append("LINK_COUNT_MISMATCH")
    else:
        for orig_link, translated_link in zip(orig_links, translated_links):
            if "|" in orig_link and "|" in translated_link:
                left_orig = orig_link.split("|", 1)[0]
                left_translated = translated_link.split("|", 1)[0]
                if left_orig != left_translated:
                    errors.append("LINK_LEFT_CHANGED")
                    break

    return errors


def check_structures(
    original: dict[str, Any],
    translated: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    original_flat = flatten_json(original)
    translated_flat = flatten_json(translated)

    missing_keys = sorted(set(original_flat) - set(translated_flat))
    extra_keys = sorted(set(translated_flat) - set(original_flat))
    issues: list[dict[str, Any]] = []

    for key in missing_keys:
        issues.append({"key": key, "code": "MISSING_TRANSLATED_KEY"})

    for key in extra_keys:
        issues.append({"key": key, "code": "EXTRA_TRANSLATED_KEY"})

    for key in sorted(set(original_flat) & set(translated_flat)):
        original_value = original_flat[key]
        translated_value = translated_flat[key]

        if type(original_value) is not type(translated_value):
            issues.append({
                "key": key,
                "code": "VALUE_TYPE_MISMATCH",
                "original_type": type(original_value).__name__,
                "translated_type": type(translated_value).__name__,
            })
            continue

        if isinstance(original_value, str) and isinstance(translated_value, str):
            for code in validate_structure(original_value, translated_value):
                issues.append({"key": key, "code": code})

    return {
        "missing_keys": [
            {"key": key, "code": "MISSING_TRANSLATED_KEY"}
            for key in missing_keys
        ],
        "extra_keys": [
            {"key": key, "code": "EXTRA_TRANSLATED_KEY"}
            for key in extra_keys
        ],
        "issues": issues,
    }


def write_report(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_name(f"{path.name}.tmp")

    try:
        with temporary_path.open("w", encoding="utf-8", newline="\n") as file:
            json.dump(report, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Kiểm tra key và cấu trúc định dạng giữa JSON nguồn và JSON đã dịch."
        )
    )
    parser.add_argument(
        "original",
        nargs="?",
        type=Path,
        default=SOURCE_PATH,
        help=f"File JSON gốc (mặc định: {SOURCE_PATH})",
    )
    parser.add_argument(
        "translated",
        nargs="?",
        type=Path,
        default=TRANSLATED_PATH,
        help=f"File JSON đã dịch (mặc định: {TRANSLATED_PATH})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPORT_PATH,
        help=f"File JSON báo cáo (mặc định: {REPORT_PATH})",
    )
    return parser.parse_args()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = parse_args()

    try:
        original = load_json_object(args.original)
        translated = load_json_object(args.translated)
        result = check_structures(original, translated)

        issue_counts: dict[str, int] = {}
        for issue in result["issues"]:
            code = issue["code"]
            issue_counts[code] = issue_counts.get(code, 0) + 1

        report = {
            "original": str(args.original),
            "translated": str(args.translated),
            "original_values": len(flatten_json(original)),
            "translated_values": len(flatten_json(translated)),
            "missing_keys": result["missing_keys"],
            "extra_keys": result["extra_keys"],
            "issues": result["issues"],
            "issue_count": len(result["issues"]),
            "issue_counts": dict(sorted(issue_counts.items())),
        }
        write_report(args.output, report)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Lỗi kiểm tra file JSON: {error}", file=sys.stderr)
        return 1

    print(f"File gốc: {args.original}")
    print(f"File dịch: {args.translated}")
    print(f"Tổng value gốc: {report['original_values']}")
    print(f"Tổng value dịch: {report['translated_values']}")
    print(f"Key thiếu: {len(report['missing_keys'])}")
    print(f"Key thừa: {len(report['extra_keys'])}")
    print(f"Tổng lỗi cấu trúc: {report['issue_count']}")
    if report["issue_counts"]:
        print("Chi tiết theo loại:")
        for code, count in report["issue_counts"].items():
            print(f"- {code}: {count}")
    print(f"Báo cáo: {args.output}")

    return 1 if report["issue_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
