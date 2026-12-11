"""Configuration for the reviewed, prospective scraper (not historical source).

Private stable HMAC salt and identifying contact user-agent must be supplied at
runtime, never committed to a public repository.
"""
from pathlib import Path
import os
BASE_DIR = Path(__file__).resolve().parent
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
LOG_DIR = BASE_DIR / "logs"
MAX_THREADS = 10
MAX_LISTING_PAGES = 3
MAX_THREAD_PAGES_PER_THREAD = 10
REQUEST_DELAY_MIN_SECONDS = 3.0
REQUEST_DELAY_MAX_SECONDS = 8.0
REQUEST_TIMEOUT_SECONDS = 20
USER_AGENT = os.environ.get("BERTMAXXING_USER_AGENT", "")
ID_SALT = os.environ.get("BERTMAXXING_ID_SALT", "")
OUTPUT_BASENAME = "looksmaxxing_pilot_threads"
TARGET_LANGUAGE = "en"
MIN_TEXT_CHARS_FOR_LANGUAGE_DETECTION = 200
ALLOWED_DOMAIN = "forum.looksmaxxing.com"
ROBOTS_URL = "https://forum.looksmaxxing.com/robots.txt"
DISALLOWED_PATH_PREFIXES = [
    "/whats-new/", "/find-new/", "/account/", "/misc/",
    "/data/avatars/", "/help/", "/online/", "/login/",
    "/members/", "/posts/", "/goto/", "/search/", "/attachments/",
]
