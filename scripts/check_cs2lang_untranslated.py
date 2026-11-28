import json
import os
import re
import subprocess
import sys
from pathlib import Path

OUTPUT_NAME = "untranslated_cs2lang.json"
CS2_LANG_PATH = Path(__file__).resolve().parent / "cs2lang.json"

VI_DIACRITICS = set("àáảãạâầấẩẫậăằắẳẵặèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ")


def install_package(package: str):
    subprocess.check_call([sys.executable, "-m", "pip", "install", package])


try:
    from langdetect import detect, DetectorFactory
    DetectorFactory.seed = 0
except ImportError:
    print("langdetect chưa cài đặt, đang cài đặt...")
    install_package("langdetect")
    from langdetect import detect, DetectorFactory
    DetectorFactory.seed = 0


def looks_like_vietnamese(text: str) -> bool:
    if not text or not text.strip():
        return False

    if any(ch in VI_DIACRITICS for ch in text):
        return True

    # Nếu văn bản dài quá ngắn, langdetect dễ bị sai; coi nó chưa dịch
    if len(text) < 15:
        return False

    try:
        lang = detect(text)
        return lang == "vi"
    except Exception:
        return False


def main():
    if not CS2_LANG_PATH.exists():
        print(f"Không tìm thấy file {CS2_LANG_PATH}")
        sys.exit(1)

    with open(CS2_LANG_PATH, "r", encoding="utf-8-sig") as f:
        data = json.load(f)

    untranslated = {}

    for key, value in data.items():
        if value is None:
            untranslated[key] = value
            continue

        if isinstance(value, str):
            value_str = value.strip()
            if value_str == "":
                untranslated[key] = value
                continue

            if not looks_like_vietnamese(value_str):
                untranslated[key] = value
        else:
            # Nếu giá trị không phải chuỗi (mảng/obj), giữ nguyên để kiểm tra manual
            untranslated[key] = value

    out_path = Path.cwd() / OUTPUT_NAME
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(untranslated, f, ensure_ascii=False, indent=2)

    print("Hoàn tất.")
    print(f"Tổng giá trị: {len(data)}")
    print(f"Giá trị được đánh dấu chưa dịch: {len(untranslated)}")
    print(f"File xuất: {out_path}")


if __name__ == "__main__":
    main()
