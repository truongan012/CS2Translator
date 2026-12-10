import json
import re
import requests
import sys
import time
import os
import hashlib
import threading
import logging
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# =====================================================
# CONFIG
# =====================================================

ROOT = Path(__file__).resolve().parent.parent
INPUT_PATH = ROOT / "input" / "en.json"
OUTPUT_PATH = ROOT / "output" / "vi_ai.json"
GLOSSARY_PATH = ROOT / "referrence" / "glossary.json"

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "gemma4:e4b"
# MODEL = "qwen3.5:9b"

BATCH_SIZE = 20
MAX_WORKERS = 1
MAX_RETRY = 3

STRICT_MODE = True
CHECK_TOKEN_ORDER = True
CHECK_MARKDOWN = True
CHECK_ICON_POSITION = True

# =====================================================
# LOGGING (FULL LOG + FAILED KEYS)
# =====================================================

LOG_DIR = ROOT / "logs"

logger = logging.getLogger("translator")
logger.setLevel(logging.INFO)
logger.propagate = False

failed_lock = threading.Lock()


def configure_logging():
    global FAILED_KEYS_PATH

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    full_log_path = LOG_DIR / f"translate_full_{timestamp}.log"
    FAILED_KEYS_PATH = LOG_DIR / f"failed_keys_{timestamp}.log"

    log_format = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(threadName)s | %(message)s",
        datefmt="%H:%M:%S"
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(log_format)
    logger.addHandler(console_handler)

    full_file_handler = logging.FileHandler(full_log_path, encoding="utf-8")
    full_file_handler.setLevel(logging.INFO)
    full_file_handler.setFormatter(log_format)
    logger.addHandler(full_file_handler)

    logger.info("Logger initialized")
    logger.info(f"Full log: {full_log_path}")
    logger.info(f"Failed keys log: {FAILED_KEYS_PATH}")


def log_failed_key(key, error_type, block_index=None):
    with failed_lock:
        with open(FAILED_KEYS_PATH, "a", encoding="utf-8") as f:
            f.write(
                f"{time.strftime('%Y-%m-%d %H:%M:%S')} | "
                f"BLOCK={block_index} | "
                f"KEY={key} | "
                f"ERROR={error_type}\n"
            )

# =====================================================
# GLOSSARY
# =====================================================

def load_glossary(path):
    if path.exists():
        with path.open("r", encoding="utf-8-sig") as f:
            glossary = json.load(f)
        if not isinstance(glossary, dict):
            raise ValueError(f"Glossary must be a JSON object: {path}")
        logger.info(f"Glossary loaded ({len(glossary)} terms): {path}")
        return glossary
    logger.info(f"Glossary not found; continuing without glossary: {path}")
    return {}

GLOSSARY = {}

def glossary_prompt():
    if not GLOSSARY:
        return ""
    text = "\nUse this glossary strictly:\n"
    for k, v in GLOSSARY.items():
        text += f"{k} = {v}\n"
    return text

# =====================================================
# SYSTEM PROMPT
# =====================================================

SYSTEM_PROMPT_TEMPLATE = """
You are a Vietnamese localization engine specialized in modern city-builder games.

You must behave deterministically and consistently.

====================================
TASK
====================================
Translate ONLY JSON values into natural, compact Vietnamese.
DO NOT translate JSON keys.
Return ONLY valid JSON.
DO NOT add explanations.
DO NOT add comments.
DO NOT output anything outside JSON.

====================================
CORE BEHAVIOR
====================================
- Be concise.
- Be compact.
- Avoid verbose phrasing.
- Avoid creative rewriting.
- Avoid stylistic variation.
- Do not paraphrase unless necessary for natural Vietnamese.
- Prefer structural consistency over creativity.

====================================
BATCH PROCESSING RULE
====================================
Process all entries as a batch.
Maintain internal consistency across the entire output.
Do not treat each line independently.

====================================
PATTERN OPTIMIZATION (CRITICAL)
====================================
If multiple values share the same base phrase and differ only by trailing numbers:

Example:
"Citizen Female Teen Happy 01"
"Citizen Female Teen Happy 02"

You must:
- Translate the base phrase mentally once.
- Reuse the exact same Vietnamese phrase.
- Preserve trailing numbers exactly.
- Preserve zero padding (01, 02, 03…).
- Never change word order between numbered variants.
- Never create stylistic differences.

Treat structured asset names as mechanical labels.

====================================
DETERMINISTIC RULES
====================================
- Never alternate between synonyms.
- Never reorder attributes.
- Never omit category words.
- Never expand meaning.
- Never shorten meaning.
- Translation must be mechanically consistent.

====================================
TOKEN RULES
====================================
Tokens such as:
__VAR0__
__HTML0__
__NL0__

Must:
- Remain unchanged.
- Appear exactly once.
- Keep original order.
- Never be duplicated.
- Never be removed.

LINK RULE:
In <LEFT|RIGHT>:
- LEFT must remain identical.
- Only translate RIGHT.

ICON / IMAGE / INPUT RULE:
- Keep attached to their related term.
- Do not move them.
- Do not separate them from bold markers.

====================================
MARKDOWN RULES (STRICT)
====================================
- Preserve exact number of **bold** segments.
- Do not create new bold segments.
- Do not remove bold segments.
- Do not expand bold scope.
- Do not shrink bold scope.

====================================
TERMINOLOGY RULES
====================================
If a glossary term appears:
- Use exact glossary translation.
- Do not invent alternatives.
- Do not switch synonyms.
- Maintain global consistency.

====================================
ANTI-REDUNDANCY RULE
====================================
- Avoid unnecessary repetition inside the same value.
- Merge short repetitive clauses when natural.
- Do not repeat subject unnecessarily.

====================================
STYLE RULES
====================================
- Neutral modern UI tone.
- Suitable for game interface.
- Compact phrasing preferred.
- No literary tone.

====================================
FORMAT RULES
====================================
- Preserve newline tokens.
- Preserve punctuation meaning.
- Preserve numbers.
- Preserve capitalization style where applicable.
- Output must be valid JSON only.

Think in structural patterns, not line-by-line.

__GLOSSARY_PROMPT__
"""

SYSTEM_PROMPT = SYSTEM_PROMPT_TEMPLATE.replace(
    "__GLOSSARY_PROMPT__",
    glossary_prompt(),
)

# =====================================================
# UTILS
# =====================================================

def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def extract_token_order(text):
    return re.findall(r"__\w+\d+__", text)

def count_bold_segments(text):
    # return text.count("**") // 2
    return len(re.findall(r"\*\*.*?\*\*", text))

def extract_icon_bold_pattern(text):
    return re.findall(r"(__ICON_[A-Z0-9_]+__)\s*\*\*", text)

# =====================================================
# PROTECT / RESTORE
# =====================================================

import re

def protect_text(text):
    replacements = {}
    counters = {
        "VAR": 0,
        "ICON": 0,
        "IMAGE": 0,
        "INPUT": 0,
        "LINKLEFT": 0,
        "STYLE": 0,
        "NL": 0,
    }

    def add_token(token_type, original, semantic=None):
        if semantic:
            key = f"__{token_type}_{semantic}_{counters[token_type]}__"
        else:
            key = f"__{token_type}_{counters[token_type]}__"

        replacements[key] = original
        counters[token_type] += 1
        return key

    # =====================================================
    # 1️⃣ NEWLINES
    # =====================================================
    text = text.replace("\r\n", add_token("NL", "\r\n"))
    text = text.replace("\n", add_token("NL", "\n"))

    # =====================================================
    # 2️⃣ VARIABLES {VAR}
    # =====================================================
    text = re.sub(
        r"\{[^{}\n]+\}",
        lambda m: add_token("VAR", m.group(0)),
        text
    )

    # =====================================================
    # 3️⃣ ICON TAG <icon:...>
    # =====================================================
    def replace_icon(match):
        tag = match.group(0)

        name_match = re.search(r"/([^/]+)\.(svg|png|jpg|jpeg)", tag, re.IGNORECASE)
        if name_match:
            semantic = re.sub(r"[^A-Za-z0-9]", "", name_match.group(1)).upper()
        else:
            semantic = "ICON"

        return add_token("ICON", tag, semantic)

    text = re.sub(
        r"<icon:[^>\n]+>",
        replace_icon,
        text,
        flags=re.IGNORECASE
    )

    # =====================================================
    # 4️⃣ IMAGE TAG <image:...>
    # =====================================================
    text = re.sub(
        r"<image:[^>\n]+>",
        lambda m: add_token("IMAGE", m.group(0)),
        text,
        flags=re.IGNORECASE
    )

    # =====================================================
    # 5️⃣ INPUT ACTION <inputAction:...>
    # =====================================================
    text = re.sub(
        r"<inputAction:[^>\n]+>",
        lambda m: add_token("INPUT", m.group(0)),
        text,
        flags=re.IGNORECASE
    )

    # =====================================================
    # 6️⃣ STRICT LINK PARTIAL <KEY|TEXT>
    # Only protect LEFT side
    # =====================================================

    def replace_link(match):
        tag = match.group(0)
        inner = tag[1:-1]

        parts = inner.split("|", 1)
        if len(parts) != 2:
            return tag

        left_part = parts[0]
        right_part = parts[1]

        # Strict LEFT validation
        if not (
            re.fullmatch(r"\{[^{}\n]+\}", left_part)
            or re.fullmatch(r"[A-Za-z0-9_.]+", left_part)
        ):
            return tag  # Not a valid strict link

        semantic = re.sub(r"[^A-Za-z0-9]", "", left_part).upper()
        token = add_token("LINKLEFT", left_part, semantic)

        return f"<{token}|{right_part}>"

    text = re.sub(
        r"<[^<>\n|]+\|[^<>\n]+>",
        replace_link,
        text
    )

    # =====================================================
    # 7️⃣ STYLE TAG <ONLY>
    # Only uppercase underscore words
    # =====================================================
    text = re.sub(
        r"<[A-Z_]+>",
        lambda m: add_token("STYLE", m.group(0)),
        text
    )

    return text, replacements

def restore_text(text, replacements):
    for k in sorted(replacements.keys(), key=len, reverse=True):
        text = text.replace(k, replacements[k])
    return text

# =====================================================
# VALIDATION
# =====================================================

def validate_structure(original, translated):

    if CHECK_TOKEN_ORDER:
        if extract_token_order(original) != extract_token_order(translated):
            return "TOKEN_ORDER_MISMATCH"

    if CHECK_MARKDOWN:
        if count_bold_segments(original) != count_bold_segments(translated):
            return "BOLD_SEGMENT_MISMATCH"

    if CHECK_ICON_POSITION:
        if extract_icon_bold_pattern(original) != extract_icon_bold_pattern(translated):
            return "ICON_BOLD_RELATION_CHANGED"

    # STRICT LINK LEFT VALIDATION
    orig_links = re.findall(r"<([^>]+)>", original)
    new_links = re.findall(r"<([^>]+)>", translated)

    for o, n in zip(orig_links, new_links):
        if "|" in o and "|" in n:
            left_o = o.split("|")[0]
            left_n = n.split("|")[0]
            if left_o != left_n:
                return "LINK_LEFT_CHANGED"

    return None

# =====================================================
# OLLAMA CALL
# =====================================================

def call_ollama(prompt):

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0.25,
            "num_ctx": 8192
        }
    }

    r = requests.post(OLLAMA_URL, json=payload, timeout=120)
    r.raise_for_status()

    result = r.json()["response"].strip()
    result = re.sub(r"^```json", "", result)
    result = re.sub(r"```$", "", result)

    return result.strip()

# =====================================================
# TRANSLATE BLOCK
# =====================================================

def translate_block(block):

    start_time = time.time()
    logger.info(f"[BLOCK START] {len(block)} strings")

    protected_block = {}
    maps = {}
    hashes = {}

    # ----------------------------------------
    # Protect phase
    # ----------------------------------------
    for k, v in block.items():
        p, rep = protect_text(v)
        protected_block[k] = p
        maps[k] = rep
        hashes[k] = sha256(p)

    prompt = SYSTEM_PROMPT + "\n\n" + json.dumps(protected_block, ensure_ascii=False)

    # ----------------------------------------
    # Retry only for network / decode errors
    # ----------------------------------------
    for attempt in range(MAX_RETRY):

        try:
            logger.info(f"[LLM CALL] Attempt {attempt+1}")

            response = call_ollama(prompt)

            try:
                translated = json.loads(response)
            except json.JSONDecodeError:
                logger.error("JSON decode failed")
                if attempt == MAX_RETRY - 1:
                    logger.error("Max retry reached → returning partial empty block")
                    return {}
                time.sleep(2)
                continue

            final = {}

            # ----------------------------------------
            # Per-string validation (NON-BLOCKING)
            # ----------------------------------------
            for k in protected_block.keys():

                if k not in translated:
                    logger.warning(f"[MISSING KEY] {k}")
                    log_failed_key(k, "MISSING_IN_RESPONSE")
                    continue

                v = translated[k]

                # Source integrity check
                if sha256(protected_block[k]) != hashes[k]:
                    logger.warning(f"[SOURCE HASH CHANGED] {k}")
                    log_failed_key(k, "SOURCE_HASH_CHANGED")

                # Structure validation (soft)
                error = validate_structure(protected_block[k], v)
                if error:
                    logger.warning(f"[VALIDATION FAIL] {k} → {error}")
                    log_failed_key(k, error)

                # ALWAYS restore + save
                restored = restore_text(v, maps[k])
                final[k] = restored

            duration = time.time() - start_time
            logger.info(
                f"[BLOCK DONE] "
                f"{len(final)}/{len(block)} strings "
                f"in {duration:.2f}s"
            )

            return final

        except requests.exceptions.Timeout:
            logger.error(f"[TIMEOUT] Attempt {attempt+1}")

            if attempt == MAX_RETRY - 1:
                logger.error("Max retry reached → skip block")
                return {}

            time.sleep(2)

        except requests.exceptions.RequestException as e:
            logger.error(f"[NETWORK ERROR] {str(e)}")

            if attempt == MAX_RETRY - 1:
                return {}

            time.sleep(2)

        except Exception as e:
            logger.error(f"[FATAL BLOCK ERROR] {str(e)}")
            return {}

    return {}

# =====================================================
# SAVE PROGRESS (ATOMIC)
# =====================================================

def save_progress(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

# =====================================================
# MAIN TRANSLATION
# =====================================================

def translate_file(input_path, output_path, batch_size=BATCH_SIZE):
    input_path = Path(input_path)
    output_path = Path(output_path)

    logger.info("=== TRANSLATION START ===")
    global_start_time = time.time()

    # -------------------------------------------------
    # Load input
    # -------------------------------------------------
    with open(input_path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)

    total = len(data)

    # -------------------------------------------------
    # Resume support
    # -------------------------------------------------
    if os.path.exists(output_path):
        with open(output_path, "r", encoding="utf-8-sig") as f:
            result = json.load(f)
        logger.info(f"Resuming from existing output: {len(result)} already translated")
    else:
        result = {}

    remaining = {k: v for k, v in data.items() if k not in result}

    logger.info(f"Total strings: {total}")
    logger.info(f"Remaining strings: {len(remaining)}")
    logger.info(f"Batch size: {batch_size}")
    logger.info(f"Workers: {MAX_WORKERS}")

    if not remaining:
        logger.info("Nothing to translate.")
        return

    # -------------------------------------------------
    # Create batches
    # -------------------------------------------------
    blocks = []
    items = list(remaining.items())

    for i in range(0, len(items), batch_size):
        blocks.append(dict(items[i:i + batch_size]))

    total_blocks = len(blocks)
    logger.info(f"Total blocks: {total_blocks}")

    lock = threading.Lock()
    completed_blocks = 0

    # -------------------------------------------------
    # ThreadPool execution
    # -------------------------------------------------
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:

        futures = {
            executor.submit(translate_block, block): idx
            for idx, block in enumerate(blocks)
        }

        for future in as_completed(futures):

            block_index = futures[future]

            try:
                block_result = future.result()

                with lock:
                    result.update(block_result)
                    save_progress(output_path, result)

                    completed_blocks += 1
                    translated_count = len(result)
                    progress_percent = (translated_count / total) * 100

                    elapsed = time.time() - global_start_time
                    speed = translated_count / elapsed if elapsed > 0 else 0

                    remaining_count = total - translated_count
                    eta = remaining_count / speed if speed > 0 else 0

                    logger.info(
                        f"[PROGRESS] "
                        f"Block {completed_blocks}/{total_blocks} | "
                        f"{translated_count}/{total} ({progress_percent:.1f}%) | "
                        f"{speed:.1f} str/s | "
                        f"ETA: {eta/60:.1f} min"
                    )

            except Exception as e:
                logger.error(f"[BLOCK FAILED] Block #{block_index} → {str(e)}")
                log_failed_key(f"BLOCK_{block_index}", str(e), block_index)
                continue

    # -------------------------------------------------
    # Final stats
    # -------------------------------------------------
    total_time = time.time() - global_start_time
    avg_speed = total / total_time if total_time > 0 else 0

    logger.info("=== TRANSLATION COMPLETE ===")
    logger.info(f"Total time: {total_time:.2f}s")
    logger.info(f"Average speed: {avg_speed:.2f} strings/sec")

# =====================================================
# ENTRY
# =====================================================

def positive_int(value):
    value = int(value)
    if value < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return value


def parse_args():
    parser = argparse.ArgumentParser(
        description="Translate a JSON file with Ollama and save resumable progress."
    )
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        default=INPUT_PATH,
        help=f"Source JSON (default: {INPUT_PATH})",
    )
    parser.add_argument(
        "output",
        nargs="?",
        type=Path,
        default=OUTPUT_PATH,
        help=f"Translated JSON (default: {OUTPUT_PATH})",
    )
    parser.add_argument(
        "--glossary",
        type=Path,
        default=GLOSSARY_PATH,
        help=f"Optional glossary JSON (default: {GLOSSARY_PATH})",
    )
    parser.add_argument(
        "--batch-size",
        type=positive_int,
        default=BATCH_SIZE,
        help=f"Number of strings per batch (default: {BATCH_SIZE})",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    configure_logging()
    GLOSSARY = load_glossary(args.glossary)
    SYSTEM_PROMPT = SYSTEM_PROMPT_TEMPLATE.replace(
        "__GLOSSARY_PROMPT__",
        glossary_prompt(),
    )
    translate_file(args.input, args.output, args.batch_size)
