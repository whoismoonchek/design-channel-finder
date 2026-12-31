"""Folders, settings, phrases and lists of people who are already contacted."""

import csv
import json
import os
import re

from .emails import extract_emails
from .languages import LANG_ALIASES

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR_RESULTS = os.path.join(APP_DIR, "results")             # the table with found channels
DIR_PHRASES = os.path.join(APP_DIR, "phrases")             # what to search for (.csv / .txt)
DIR_CONTACTED = os.path.join(APP_DIR, "already-contacted")  # every file here is read, its contacts are skipped
DIR_DATA = os.path.join(APP_DIR, "data")                   # settings with the API key, and progress
CONFIG_PATH = os.path.join(DIR_DATA, "config.json")
STATE_PATH = os.path.join(DIR_DATA, "state.json")
PHRASE_EXT = (".csv", ".txt")
CONTACTED_EXT = (".xlsx", ".xlsm", ".csv", ".txt")

CHANNEL_ID_RE = re.compile(r"(UC[0-9A-Za-z_\-]{22})")

DEFAULT_CONFIG = {
    "ui_lang": "",                 # empty: the language of the system
    "key": "",
    "phrases_file": "",
    "output_file": "",
    "min_subs": 5000,
    "max_subs": 1000000,           # 0: no limit
    "min_videos_month": 4,
    "lookback_days": 30,
    "langs": [],                   # empty: English and the language of the app
    "exclude_countries": [],
    "chain": True,
    "skip_done_phrases": True,
}


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def make_folders():
    for d in (DIR_RESULTS, DIR_PHRASES, DIR_CONTACTED, DIR_DATA):
        os.makedirs(d, exist_ok=True)


def list_files(folder, exts):
    """Files of the right type by name, without Excel's temporary "~$" files."""
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    return sorted((n for n in names if n.lower().endswith(exts) and not n.startswith("~$")
                   and os.path.isfile(os.path.join(folder, n))), key=str.lower)


def same_path(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def parse_countries(value):
    if isinstance(value, str):
        value = re.split(r"[,\s;]+", value)
    return [c.strip().upper() for c in value or [] if c and c.strip()]


def _read_text(path):
    for enc in ("utf-8-sig", "cp1251"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise ValueError("encoding")


_HEADER_WORDS = {"phrase", "phrases", "query", "fraza", "frazy", "фраза", "фрази", "фразы", "запит", "запрос"}


def load_phrases(path):
    """A list of (phrase, language or None, topic or None). CSV columns: phrase;lang;topic."""
    raw = _read_text(path)
    rows = []
    if path.lower().endswith(".csv"):
        first = raw.splitlines()[0] if raw else ""
        delim = ";" if first.count(";") > first.count(",") else ","
        for row in csv.reader(raw.splitlines(), delimiter=delim):
            cells = [c.strip() for c in row]
            if cells and cells[0]:
                lang = LANG_ALIASES.get(cells[1].lower()) if len(cells) > 1 else None
                rows.append((cells[0], lang, (cells[2] or None) if len(cells) > 2 else None))
    else:
        rows = [(line, None, None) for line in raw.splitlines()]
    out, seen = [], set()
    for phrase, lang, topic in rows:
        phrase = phrase.strip().strip('"').strip()
        if phrase and phrase.lower() not in _HEADER_WORDS and phrase.lower() not in seen:
            seen.add(phrase.lower())
            out.append((phrase, lang, topic))
    return out


def load_contacted(path):
    """All emails and channel IDs from a file: every sheet, every column."""
    emails, ids = set(), set()

    def take(text):
        if "@" in text:
            emails.update(extract_emails(text))
        ids.update(m.group(1) for m in CHANNEL_ID_RE.finditer(text))

    if path.lower().endswith((".xlsx", ".xlsm")):
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            for ws in wb.worksheets:
                for row in ws.iter_rows(values_only=True):
                    for cell in row:
                        if isinstance(cell, str):
                            take(cell)
        finally:
            wb.close()
    else:
        for line in _read_text(path).splitlines():
            take(line)
    return emails, ids
