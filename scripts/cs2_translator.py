#!/usr/bin/env python3
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

DEFAULT_MOD_SUBSCRIBED_PATH = Path(
    os.environ["MOD_SUBSCRIBED_PATH"]
    if os.environ.get("MOD_SUBSCRIBED_PATH")
    else Path.home() / "AppData/LocalLow/Colossal Order/Cities Skylines II/.cache/Mods/pdx_mods"
)
DEFAULT_MOD_DATA_PATH = Path(
    os.environ["MOD_DATA_PATH"]
    if os.environ.get("MOD_DATA_PATH")
    else Path.home() / "AppData/LocalLow/Colossal Order/Cities Skylines II/ModsData/I18NEverywhere"
)

MOD_SUBSCRIBED_PATH = Path(os.environ.get("MOD_SUBSCRIBED_PATH", DEFAULT_MOD_SUBSCRIBED_PATH))
MOD_DATA_PATH = Path(os.environ.get("MOD_DATA_PATH", DEFAULT_MOD_DATA_PATH))
ORIGINAL_PATH = Path(os.environ.get("ORIGINAL_PATH", ROOT / "original"))
TRANSLATED_PATH = Path(os.environ.get("TRANSLATED_PATH", ROOT / "translated"))
UNTRANSLATED_PATH = Path(os.environ.get("UNTRANSLATED_PATH", ROOT / "untranslated"))
MERGED_PATH = Path(os.environ.get("MERGED_PATH", ROOT / "merged"))
BK_FILE = Path(os.environ.get("BK_FILE", ROOT / "cs2lang.json"))
REFERENCE_PATH = Path(os.environ.get("REFERENCE_PATH", ROOT / "referrence"))
RU_LOCALE = Path("Localization") / "ru-RU"
EN_LOCALE = Path("Localization") / "en-US"
BACKUP_COUNT = 3


def main():
    print("Cities Skylines 2 Translation Utilities\n")
    while True:
        if not show_batch_menu():
            break


def show_batch_menu():
    print("Batch Translation Menu:")
    print("1. Translate originals (original -> translated/untranslated)")
    print("2. Merge translated & untranslated -> merged")
    print("3. Install merged into mod locale folders (ru-RU & en-US)")
    print("4. Update cs2lang.json from merged for new k-v pairs")
    print("5. Update values in untranslated from referrence")
    print("6. Clean directories (original, translated, untranslated, merged)")
    print("(Any other input will exit)")
    print("")

    choice = input("Select option (1-6): ").strip()
    if choice == "1":
        ensure_directories()
        copy_mod_data_to_original()
        translate_original_files()
        print("Translate originals completed.")
    elif choice == "2":
        ensure_directories()
        merge_translated_and_untranslated()
        print("Merge completed.")
    elif choice == "3":
        ensure_directories()
        install_merged_to_locales()
        print("Install completed.")
    elif choice == "4":
        ensure_directories()
        update_cs2lang_from_merged()
        print("Updated cs2lang.json from merged for new k-v pairs.")
    elif choice == "5":
        ensure_directories()
        update_untranslated_values_from_reference()
        print("Update values from reference completed.")
    elif choice == "6":
        clean_directories()
        print("Clean completed.")
    else:
        print("Exiting.")
        return False

    input("Press Enter to continue")
    return True


def clean_directories():
    for path in (ORIGINAL_PATH, TRANSLATED_PATH, UNTRANSLATED_PATH, MERGED_PATH):
        try:
            if path.exists():
                shutil.rmtree(path)
                print(f"Deleted directory: {path}")
            else:
                print(f"Directory not found: {path}")
        except Exception as exc:
            print(f"Failed to delete {path}: {exc}")


def ensure_directories():
    for path in (ORIGINAL_PATH, TRANSLATED_PATH, UNTRANSLATED_PATH, MERGED_PATH):
        create_directory_if_not_exists(path)


def update_untranslated_values_from_reference():
    if not REFERENCE_PATH.exists():
        print(f"Reference folder not found: {REFERENCE_PATH}")
        return

    ref_dict = {}
    for ref_file in REFERENCE_PATH.rglob("*.json"):
        data = read_json_file(ref_file)
        if not isinstance(data, dict):
            continue
        for key, value in data.items():
            ref_dict[key] = value

    if not ref_dict:
        print("No key-value found in reference folder.")
        return

    for un_file in UNTRANSLATED_PATH.rglob("*.json"):
        data = read_json_file(un_file)
        if not isinstance(data, dict):
            continue

        updated = 0
        for key in list(data.keys()):
            if key in ref_dict:
                data[key] = ref_dict[key]
                updated += 1

        if updated > 0:
            write_json_file(un_file, data)
            print(f"{un_file.name}: Updated {updated} keys.")


def copy_mod_data_to_original():
    if not MOD_DATA_PATH.exists():
        print(f"Mod data path '{MOD_DATA_PATH}' does not exist.")
        return
    copy_recursive(MOD_DATA_PATH, ORIGINAL_PATH, overwrite=True)


def translate_original_files():
    cs2lang = read_json_file(BK_FILE) or {}
    if not isinstance(cs2lang, dict):
        cs2lang = {}

    for file_path in ORIGINAL_PATH.rglob("*.json"):
        file_name = file_path.name
        orig = read_json_file(file_path)
        if not isinstance(orig, dict):
            continue

        translated = {}
        untranslated = {}
        for key, value in orig.items():
            if key in cs2lang:
                translated[key] = cs2lang[key]
            else:
                untranslated[key] = value

        if translated:
            out_path = TRANSLATED_PATH / file_name
            create_directory_if_not_exists(out_path.parent)
            write_json_file(out_path, translated)

        if untranslated:
            out_path = UNTRANSLATED_PATH / file_name
            create_directory_if_not_exists(out_path.parent)
            write_json_file(out_path, untranslated)


def merge_translated_and_untranslated():
    translated_files = {p.name for p in TRANSLATED_PATH.glob("*.json")} if TRANSLATED_PATH.exists() else set()
    untranslated_files = {p.name for p in UNTRANSLATED_PATH.glob("*.json")} if UNTRANSLATED_PATH.exists() else set()
    all_files = translated_files | untranslated_files

    for file_name in all_files:
        merged = {}
        un_path = UNTRANSLATED_PATH / file_name
        tr_path = TRANSLATED_PATH / file_name

        un_data = read_json_file(un_path) if un_path.exists() else None
        tr_data = read_json_file(tr_path) if tr_path.exists() else None

        if isinstance(un_data, dict):
            merged.update(un_data)
        if isinstance(tr_data, dict):
            merged.update(tr_data)

        if merged:
            out_path = MERGED_PATH / file_name
            create_directory_if_not_exists(out_path.parent)
            write_json_file(out_path, merged)


def install_merged_to_locales():
    if not MERGED_PATH.exists():
        print(f"Merged path '{MERGED_PATH}' does not exist.")
        return
    if not MOD_SUBSCRIBED_PATH.exists():
        print(f"Mod subscribed path '{MOD_SUBSCRIBED_PATH}' does not exist.")
        return

    i18n_folder = find_subdirectory_containing_file(MOD_SUBSCRIBED_PATH, "I18NEverywhere.dll")
    if i18n_folder is None:
        print("I18NEverywhere mod folder not found in subscribed mods.")
        return

    dest_ru = Path(i18n_folder) / RU_LOCALE
    dest_en = Path(i18n_folder) / EN_LOCALE
    force_create_directory(dest_ru)
    force_create_directory(dest_en)
    copy_recursive(MERGED_PATH, dest_ru, overwrite=True)
    copy_recursive(MERGED_PATH, dest_en, overwrite=True)


def update_cs2lang_from_merged():
    if not MERGED_PATH.exists():
        print(f"Merged path '{MERGED_PATH}' does not exist.")
        return

    # Load existing cs2lang.json
    existing_cs2lang = read_json_file(BK_FILE) or {}
    if not isinstance(existing_cs2lang, dict):
        existing_cs2lang = {}

    # Collect all keys from merged files
    merged_keys = {}
    for file_path in MERGED_PATH.rglob("*.json"):
        data = read_json_file(file_path)
        if isinstance(data, dict):
            merged_keys.update(data)

    if not merged_keys:
        print("No data found in merged to update cs2lang.json")
        return

    # Find new keys that don't exist in cs2lang.json
    new_keys = {k: v for k, v in merged_keys.items() if k not in existing_cs2lang}

    if not new_keys:
        print("No new keys found in merged. cs2lang.json is up to date.")
        return

    # Backup existing cs2lang.json
    if BK_FILE.exists():
        backup_path = BK_FILE.with_name(f"{BK_FILE.name}.bak.{time.strftime('%Y%m%d%H%M%S')}")
        try:
            shutil.copy2(BK_FILE, backup_path)
            prune_old_backups(BK_FILE, keep=BACKUP_COUNT)
        except Exception as exc:
            print(f"Warning: failed to backup existing cs2lang.json: {exc}")

    # Update cs2lang.json with new keys
    existing_cs2lang.update(new_keys)
    write_json_file(BK_FILE, existing_cs2lang)
    print(f"Added {len(new_keys)} new keys to cs2lang.json")


def prune_old_backups(source_file: Path, keep: int = 3):
    pattern = f"{source_file.name}.bak.*"
    backups = sorted(
        [p for p in source_file.parent.glob(pattern) if p.is_file()],
        key=lambda p: p.stat().st_ctime,
        reverse=True,
    )
    for old_backup in backups[keep:]:
        try:
            old_backup.unlink()
        except Exception:
            pass


def copy_recursive(src_path: Path, dst_path: Path, overwrite: bool = False):
    if not src_path.exists():
        return
    for src_file in src_path.rglob("*.json"):
        relative = src_file.relative_to(src_path)
        target_file = dst_path / relative
        create_directory_if_not_exists(target_file.parent)
        if target_file.exists() and not overwrite:
            continue
        shutil.copy2(src_file, target_file)


def create_directory_if_not_exists(path: Path):
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)


def force_create_directory(path: Path):
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)
    print(f"Created directory: {path}")


def find_subdirectory_containing_file(parent_dir: Path, filename: str):
    for sub_dir in parent_dir.iterdir():
        target = sub_dir / filename
        if sub_dir.is_dir() and target.exists():
            return sub_dir
    return None


def read_json_file(file_path: Path):
    try:
        if not file_path.is_file():
            return None
        text = file_path.read_text(encoding="utf-8-sig")
        return json.loads(text)
    except json.JSONDecodeError:
        print(f"File {file_path} invalid JSON.")
        return None
    except Exception as exc:
        print(f"Error reading file {file_path}: {exc}")
        return None


def write_json_file(file_path: Path, data):
    try:
        create_directory_if_not_exists(file_path.parent)
        temp_path = file_path.with_suffix(file_path.suffix + ".tmp")
        temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp_path.replace(file_path)
    except Exception as exc:
        print(f"Error writing file {file_path}: {exc}")


if __name__ == "__main__":
    main()
