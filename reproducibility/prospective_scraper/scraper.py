import argparse
import csv
import hashlib
import hmac
import json
import random
import re
import time
from copy import copy
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

try:
    from langdetect import DetectorFactory, LangDetectException, detect

    DetectorFactory.seed = 0
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False

import config


@dataclass
class ScraperConfig:
    """Container for scraper settings loaded from config.py and CLI arguments."""

    subforum_url: str
    max_threads: int = config.MAX_THREADS
    max_listing_pages: int = config.MAX_LISTING_PAGES
    max_thread_pages_per_thread: int = config.MAX_THREAD_PAGES_PER_THREAD
    delay_min: float = config.REQUEST_DELAY_MIN_SECONDS
    delay_max: float = config.REQUEST_DELAY_MAX_SECONDS
    timeout: int = config.REQUEST_TIMEOUT_SECONDS
    user_agent: str = config.USER_AGENT
    id_salt: str = config.ID_SALT
    allowed_domain: str = config.ALLOWED_DOMAIN
    robots_url: str = config.ROBOTS_URL
    output_basename: str = config.OUTPUT_BASENAME


def load_config() -> ScraperConfig:
    """Parse command-line arguments and combine them with default config values."""

    parser = argparse.ArgumentParser(
        description="Ethical pilot scraper for public looksmaxxing forum threads."
    )

    parser.add_argument(
        "--subforum-url",
        required=True,
        help="Exact public looksmaxxing subforum URL to start from.",
    )
    parser.add_argument(
        "--max-threads",
        type=int,
        default=config.MAX_THREADS,
        help="Maximum number of public threads to scrape. Default: 10.",
    )
    parser.add_argument(
        "--max-listing-pages",
        type=int,
        default=config.MAX_LISTING_PAGES,
        help="Maximum number of subforum listing pages to visit. Default: 3.",
    )
    parser.add_argument(
        "--max-thread-pages",
        type=int,
        default=config.MAX_THREAD_PAGES_PER_THREAD,
        help="Maximum pagination pages per thread. Default: 10.",
    )
    parser.add_argument(
        "--delay-min",
        type=float,
        default=config.REQUEST_DELAY_MIN_SECONDS,
        help="Minimum delay between requests in seconds. Default: 3.",
    )
    parser.add_argument(
        "--delay-max",
        type=float,
        default=config.REQUEST_DELAY_MAX_SECONDS,
        help="Maximum delay between requests in seconds. Default: 8.",
    )

    args = parser.parse_args()

    if args.max_threads > 20:
        print(
            "Warning: this script is intended for a cautious pilot. "
            "Consider keeping --max-threads <= 20 until outputs and logs are reviewed."
        )

    if not config.ID_SALT or len(config.ID_SALT) < 16:
        raise ValueError("Set a strong private BERTMAXXING_ID_SALT (16+ characters) before collection.")
    if not config.USER_AGENT:
        raise ValueError("Set BERTMAXXING_USER_AGENT to a suitable, honest contact identifier.")

    if args.max_threads < 1 or args.max_listing_pages < 1 or args.max_thread_pages < 1:
        raise ValueError("All scraping and pagination limits must be positive integers.")

    if args.delay_min < 3:
        raise ValueError("delay-min should be at least 3 seconds for polite pilot scraping.")

    if args.delay_max < args.delay_min:
        raise ValueError("delay-max must be greater than or equal to delay-min.")

    return ScraperConfig(
        subforum_url=args.subforum_url,
        max_threads=args.max_threads,
        max_listing_pages=args.max_listing_pages,
        max_thread_pages_per_thread=args.max_thread_pages,
        delay_min=args.delay_min,
        delay_max=args.delay_max,
    )


class RobotsChecker:
    """Fetch and check robots.txt before any page request."""

    def __init__(self, robots_url: str, user_agent: str):
        self.robots_url = robots_url
        self.user_agent = user_agent
        self.parser = RobotFileParser()
        self.loaded = False

    def load(self) -> None:
        """Load robots.txt. Fail closed if robots.txt cannot be fetched."""

        try:
            response = requests.get(
                self.robots_url,
                headers={"User-Agent": self.user_agent},
                timeout=config.REQUEST_TIMEOUT_SECONDS,
                allow_redirects=False,
            )
            response.raise_for_status()
            if response.status_code != 200:
                raise RuntimeError(f"robots.txt returned status {response.status_code}; fail closed")
        except requests.RequestException as exc:
            raise RuntimeError(
                f"Could not fetch robots.txt at {self.robots_url}. "
                f"Scraping aborted to fail closed. Error: {exc}"
            )

        self.parser.parse(response.text.splitlines())
        self.loaded = True

    def is_allowed_by_robots(self, url: str) -> bool:
        """Return True only if robots.txt allows this URL for our user agent."""

        if not self.loaded:
            raise RuntimeError("RobotsChecker.load() must be called before checks.")

        return self.parser.can_fetch(self.user_agent, url)


def normalize_url(url: str) -> str:
    """Remove URL fragments and query strings for conservative, stable handling."""

    parsed = urlparse(url)
    cleaned = parsed._replace(query="", fragment="")
    return urlunparse(cleaned)


def is_disallowed_path(url: str) -> bool:
    """Apply explicit disallowed path boundaries from the study plan."""

    path = urlparse(url).path

    for prefix in config.DISALLOWED_PATH_PREFIXES:
        if path.startswith(prefix):
            return True

    return False


def is_same_allowed_domain(url: str, allowed_domain: str) -> bool:
    """Ensure the scraper stays on the target forum domain only."""

    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and parsed.netloc == allowed_domain


def is_safe_thread_url(url: str, allowed_domain: str) -> bool:
    """
    Return True only for public-looking /threads/... URLs.

    Conservative rule:
    - same domain
    - no query/fragment after normalization
    - path starts with /threads/
    - excludes disallowed robots paths
    - accepts canonical XenForo-like thread paths:
      /threads/thread-title.12345/
      /threads/thread-title.12345/page-2
    """

    url = normalize_url(url)

    if not is_same_allowed_domain(url, allowed_domain):
        return False

    if is_disallowed_path(url):
        return False

    path = urlparse(url).path

    thread_pattern = re.compile(
        r"^/threads/[^/]+\.\d+/?(?:page-\d+/?)?$",
        re.IGNORECASE,
    )

    return bool(thread_pattern.match(path))


def canonicalize_thread_url(url: str) -> str:
    """
    Convert thread URLs to canonical first-page URLs.

    Example:
    /threads/example.123/page-2 -> /threads/example.123/
    """

    url = normalize_url(url)
    parsed = urlparse(url)
    path = parsed.path

    path = re.sub(r"/page-\d+/?$", "/", path, flags=re.IGNORECASE)
    if not path.endswith("/"):
        path += "/"

    return urlunparse(parsed._replace(path=path, query="", fragment=""))


def get_thread_identity_from_url(url: str) -> Optional[str]:
    """Extract the numeric thread ID from a XenForo-like /threads/title.12345/ URL."""

    path = urlparse(url).path
    match = re.search(r"\.(\d+)/?(?:page-\d+/?)?$", path)
    if not match:
        return None
    return match.group(1)


def anonymize_thread_id(url: str, salt: str) -> str:
    """
    Create a stable anonymized thread ID using HMAC-SHA256.

    The raw URL is not embedded in the anonymized ID.
    Change the salt before real data collection.
    """

    canonical_url = canonicalize_thread_url(url)
    digest = hmac.new(
        key=salt.encode("utf-8"),
        msg=canonical_url.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()

    return f"thread_{digest[:16]}"


def polite_sleep(cfg: ScraperConfig) -> None:
    """Sleep for a random delay between requests."""

    delay = random.uniform(cfg.delay_min, cfg.delay_max)
    time.sleep(delay)


def fetch_page(
    url: str,
    cfg: ScraperConfig,
    robots_checker: RobotsChecker,
    summary: Dict[str, Any],
) -> Optional[str]:
    """
    Fetch one page only if allowed by robots.txt and explicit path rules.

    Returns HTML as text, or None if skipped/failed.
    """

    url = normalize_url(url)

    if not is_same_allowed_domain(url, cfg.allowed_domain):
        summary["skipped_disallowed"] += 1
        summary["skip_reasons"].append({"reason": "outside_allowed_domain"})
        return None

    if is_disallowed_path(url):
        summary["skipped_disallowed"] += 1
        summary["skip_reasons"].append(
            {"url": url, "reason": "explicit_disallowed_path"}
        )
        return None

    if not robots_checker.is_allowed_by_robots(url):
        summary["skipped_disallowed"] += 1
        summary["skip_reasons"].append(
            {"url": url, "reason": "robots_txt_disallowed"}
        )
        return None

    headers = {
        "User-Agent": cfg.user_agent,
        "Accept": "text/html,application/xhtml+xml",
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=cfg.timeout,
            allow_redirects=False,  # fail closed: do not follow unverified redirects
        )
        polite_sleep(cfg)
    except requests.Timeout:
        summary["failed_requests"] += 1
        summary["fail_reasons"].append({"url": url, "reason": "timeout"})
        return None
    except requests.RequestException as exc:
        summary["failed_requests"] += 1
        summary["fail_reasons"].append({"url": url, "reason": f"network_error: {exc}"})
        return None

    final_url = normalize_url(response.url)

    if 300 <= response.status_code < 400:
        summary["skipped_disallowed"] += 1
        summary["skip_reasons"].append({"reason": "redirect_blocked_requires_explicit_review"})
        return None

    if final_url != url and (
        not is_same_allowed_domain(final_url, cfg.allowed_domain)
        or is_disallowed_path(final_url)
    ):
        summary["skipped_disallowed"] += 1
        summary["skip_reasons"].append(
            {
                "url": url,
                "final_url": final_url,
                "reason": "redirected_to_disallowed_path",
            }
        )
        return None

    if response.status_code != 200:
        summary["failed_requests"] += 1
        summary["fail_reasons"].append(
            {
                "url": url,
                "status_code": response.status_code,
                "reason": "non_200_response",
            }
        )
        return None

    content_type = response.headers.get("Content-Type", "").lower()
    if "text/html" not in content_type:
        summary["failed_requests"] += 1
        summary["fail_reasons"].append(
            {
                "url": url,
                "content_type": content_type,
                "reason": "non_html_response",
            }
        )
        return None

    return response.text


def is_safe_listing_url(
    candidate_url: str,
    start_subforum_url: str,
    cfg: ScraperConfig,
) -> bool:
    """
    Keep listing pagination restricted to the starting public subforum.

    This avoids wandering into search, login, member, or unrelated forum areas.
    """

    candidate_url = normalize_url(candidate_url)
    start_subforum_url = normalize_url(start_subforum_url)

    if not is_same_allowed_domain(candidate_url, cfg.allowed_domain):
        return False

    if is_disallowed_path(candidate_url):
        return False

    candidate_path = urlparse(candidate_url).path
    start_path = urlparse(start_subforum_url).path

    # Remove trailing pagination from the start path if present.
    base_start_path = re.sub(r"/page-\d+/?$", "/", start_path, flags=re.IGNORECASE)

    # Require the exact forum path or its page-N children, not a string-prefix match.
    base = base_start_path.rstrip("/")
    return candidate_path.rstrip("/") == base or bool(
        re.fullmatch(re.escape(base) + r"/page-\d+/?", candidate_path, flags=re.IGNORECASE)
    )


def extract_thread_links(
    listing_html: str,
    base_url: str,
    cfg: ScraperConfig,
    summary: Dict[str, Any],
) -> List[str]:
    """
    Extract thread URLs from a subforum listing page.

    This function is intentionally conservative:
    it scans links but only returns URLs passing is_safe_thread_url().
    """

    soup = BeautifulSoup(listing_html, "lxml")
    thread_urls: List[str] = []

    for link in soup.select("a[href]"):
        href = link.get("href")
        if not href:
            continue

        absolute_url = normalize_url(urljoin(base_url, href))

        if is_safe_thread_url(absolute_url, cfg.allowed_domain):
            thread_urls.append(canonicalize_thread_url(absolute_url))
        else:
            if is_same_allowed_domain(absolute_url, cfg.allowed_domain):
                summary["skipped_non_thread"] += 1

    return sorted(set(thread_urls))


def extract_next_listing_page(
    listing_html: str,
    current_url: str,
    start_subforum_url: str,
    cfg: ScraperConfig,
) -> Optional[str]:
    """
    Find the next subforum listing page, if present.

    Uses common rel='next' and XenForo page navigation selectors.
    """

    soup = BeautifulSoup(listing_html, "lxml")

    selectors = [
        'a[rel="next"]',
        "a.pageNav-jump--next",
        "a.pageNav-page--next",
    ]

    for selector in selectors:
        link = soup.select_one(selector)
        if not link:
            continue

        href = link.get("href")
        if not href:
            continue

        next_url = normalize_url(urljoin(current_url, href))

        if is_safe_listing_url(next_url, start_subforum_url, cfg):
            return next_url

    return None


def remove_unwanted_elements(soup: BeautifulSoup) -> None:
    """
    Remove elements that are not needed for text analysis.

    The selectors are XenForo-oriented and conservative.
    Verify them on a small sample before scaling.
    """

    unwanted_selectors = [
        # Technical / non-content
        "script",
        "style",
        "noscript",
        "template",

        # Navigation / layout / menus
        "nav",
        "header",
        "footer",
        ".p-nav",
        ".p-sectionLinks",
        ".p-breadcrumbs",
        ".p-footer",
        ".menu",
        ".offCanvasMenu",
        ".block-outer",
        ".pageNav",

        # User/profile metadata
        ".message-cell--user",
        ".message-user",
        ".message-avatar",
        ".avatar",
        ".username",
        ".message-name",
        ".userTitle",
        ".userBanner",
        ".message-userExtras",
        ".memberTooltip",
        "a[href*='/members/']",

        # Signatures and per-user interaction metadata
        ".message-signature",
        ".signature",
        ".message-footer",
        ".message-attribution",
        ".message-lastEdit",
        ".reactionsBar",
        ".reaction",
        ".message-actionBar",
        ".message-responseRow",

        # Quotes / duplicated reply blocks
        ".bbCodeBlock--quote",
        ".bbCodeBlockType--quote",
        ".bbCodeBlock-title",
        ".js-unfurl",
        ".quote",
        "blockquote",

        # Attachments, images, embeds
        ".message-attachments",
        ".attachment",
        ".file",
        ".bbImage",
        ".lbContainer",
        "img",
        "video",
        "audio",
        "iframe",
    ]

    for selector in unwanted_selectors:
        for element in soup.select(selector):
            element.decompose()


def clean_text(text: str) -> str:
    """Normalize whitespace without deleting research content via greedy regex.

    The historical code removed some boilerplate using regex with DOTALL.
    Because extracted messages are often flattened onto one line, terms such
    as 'Reactions:' and 'DISCLAIMER:' could delete the remaining message text.
    Layout, quotes and metadata are handled by remove_unwanted_elements().
    """
    if text is None:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def detect_english(text: str) -> bool:
    """
    Return True if text appears to be English.

    If langdetect is unavailable or text is very short, this function fails
    conservatively by returning False for too-short text and True only when
    detection is unavailable but sufficient text exists.

    For thesis-scale scraping, you may replace this with a stronger detector,
    e.g. fastText lid.176 or pycld3, and log confidence scores.
    """

    text = clean_text(text)

    if len(text) < config.MIN_TEXT_CHARS_FOR_LANGUAGE_DETECTION:
        return False

    if not LANGDETECT_AVAILABLE:
        # Do not silently classify every long message as English.
        raise RuntimeError("langdetect is required; install dependencies before collecting")

    try:
        language = detect(text)
        return language == config.TARGET_LANGUAGE
    except LangDetectException:
        return False


def page_requires_login(thread_html: str) -> bool:
    """
    Detect pages where content itself appears login-gated.

    Note: many public forum pages show 'log in or register to reply'.
    That alone does not mean the thread content is inaccessible.
    """

    soup = BeautifulSoup(thread_html, "lxml")
    visible_text = clean_text(soup.get_text(" ", strip=True)).lower()

    hard_login_phrases = [
        "you must be logged-in to view this page",
        "you must log in or register to view",
        "please log in to view this page",
        "this content is only available to members",
    ]

    return any(phrase in visible_text for phrase in hard_login_phrases)


def extract_thread_title(soup: BeautifulSoup) -> str:
    """
    Extract thread title from common XenForo selectors.

    Verify selector on pilot pages before scaling.
    """

    selectors = [
        "h1.p-title-value",
        "h1",
        "title",
    ]

    for selector in selectors:
        element = soup.select_one(selector)
        if element:
            return clean_text(element.get_text(" ", strip=True))

    return ""


def extract_visible_thread_date(soup: BeautifulSoup) -> Optional[str]:
    """
    Extract the first visible machine-readable datetime, if easy to find.

    This avoids usernames and profile metadata.
    """

    time_element = soup.select_one("article.message time[datetime], time.u-dt[datetime]")

    if time_element and time_element.get("datetime"):
        return time_element.get("datetime")

    return None


def extract_message_texts_from_page(thread_html: str) -> List[str]:
    """Extract visible post bodies using several known XenForo-style layouts.

    This is a prospective, reviewed implementation, NOT a reconstruction of
    the historical code used to collect the thesis sample. It preserves
    repeated user messages and does not rely on keyword-only metadata filters.

    First locate each top-level post/message container in DOM order. Avoid
    processing nested fallback elements as distinct posts (double-counting).
    Then prefer the narrowest known post-body descendant in each container.
    No source network access occurs during extraction.
    """
    soup = BeautifulSoup(thread_html, "lxml")
    remove_unwanted_elements(soup)

    container_selectors = (
        "article.message, .js-post, .message-body, .message-content, "
        ".messageContent, .messageText, .message-text, .postbody, .post-body"
    )
    candidates = soup.select(container_selectors)
    selected_roots = []
    selected_root_ids = set()

    for candidate in candidates:
        # Skip nested fallback candidates already represented by a post root.
        if any(id(ancestor) in selected_root_ids for ancestor in candidate.parents):
            continue
        selected_roots.append(candidate)
        selected_root_ids.add(id(candidate))

    message_texts: List[str] = []
    for container in selected_roots:
        inner_selectors = (
            ".message-body .bbWrapper",
            ".message-content .bbWrapper",
            ".messageContent .bbWrapper",
            ".bbWrapper",
            ".message-body",
            ".message-content",
            ".messageContent",
        )
        body = next((found for selector in inner_selectors
                     if (found := container.select_one(selector)) is not None),
                    container)
        # The global removal already excluded quotes/metadata, but work on a
        # detached copy for safety and future selector changes.
        local_soup = BeautifulSoup(str(body), "lxml")
        remove_unwanted_elements(local_soup)
        text = clean_text(local_soup.get_text(" ", strip=True))
        if text:
            message_texts.append(text)

    return message_texts


def extract_next_thread_page(
    thread_html: str,
    current_url: str,
    cfg: ScraperConfig,
) -> Optional[str]:
    """
    Find next page within the same thread, if present.

    The next page must still pass is_safe_thread_url() and keep the same thread ID.
    """

    soup = BeautifulSoup(thread_html, "lxml")
    current_thread_id = get_thread_identity_from_url(current_url)

    selectors = [
        'a[rel="next"]',
        "a.pageNav-jump--next",
        "a.pageNav-page--next",
    ]

    for selector in selectors:
        link = soup.select_one(selector)
        if not link:
            continue

        href = link.get("href")
        if not href:
            continue

        next_url = normalize_url(urljoin(current_url, href))

        if not is_safe_thread_url(next_url, cfg.allowed_domain):
            continue

        next_thread_id = get_thread_identity_from_url(next_url)

        if current_thread_id and next_thread_id == current_thread_id:
            return next_url

    return None


def extract_thread_content(
    first_page_html: str,
    thread_url: str,
    cfg: ScraperConfig,
    robots_checker: RobotsChecker,
    summary: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """
    Extract title, opening post, comments, full text, and simple metadata.

    This function follows thread pagination conservatively up to
    max_thread_pages_per_thread.
    """

    if page_requires_login(first_page_html):
        summary["failed_requests"] += 1
        summary["fail_reasons"].append(
            {"url": thread_url, "reason": "page_requires_login"}
        )
        return None

    first_soup = BeautifulSoup(first_page_html, "lxml")
    title = extract_thread_title(first_soup)
    thread_date = extract_visible_thread_date(first_soup)

    all_message_texts: List[str] = []
    page_html = first_page_html
    current_url = thread_url
    visited_pages: Set[str] = set()

    for page_number in range(cfg.max_thread_pages_per_thread):
        current_url = normalize_url(current_url)

        if current_url in visited_pages:
            break

        visited_pages.add(current_url)

        page_messages = extract_message_texts_from_page(page_html)
        all_message_texts.extend(page_messages)

        next_page_url = extract_next_thread_page(page_html, current_url, cfg)

        if not next_page_url:
            break

        if page_number + 1 >= cfg.max_thread_pages_per_thread:
            summary["skip_reasons"].append(
                {
                    "url": thread_url,
                    "reason": "thread_page_limit_reached_before_complete_thread",
                    "max_thread_pages": cfg.max_thread_pages_per_thread,
                }
            )
            break

        fetched_next = fetch_page(next_page_url, cfg, robots_checker, summary)
        if fetched_next is None:
            break

        page_html = fetched_next
        current_url = next_page_url

    # Keep repeated, separately posted messages. Exact textual identity alone
    # does not prove that two messages are duplicate scrape artifacts.
    deduped_messages = [clean_text(m) for m in all_message_texts if clean_text(m)]

    if not deduped_messages:
        summary["failed_requests"] += 1
        summary["fail_reasons"].append(
            {"url": thread_url, "reason": "empty_extracted_text"}
        )
        return None

    opening_post_text = deduped_messages[0] if deduped_messages else ""
    comment_texts = deduped_messages[1:] if len(deduped_messages) > 1 else []

    full_thread_parts = [title, opening_post_text] + comment_texts
    full_thread_text = clean_text(" ".join(part for part in full_thread_parts if part))

    if not full_thread_text:
        summary["failed_requests"] += 1
        summary["fail_reasons"].append(
            {"url": thread_url, "reason": "empty_full_thread_text"}
        )
        return None

    if not detect_english(full_thread_text):
        summary["skip_reasons"].append(
            {"url": thread_url, "reason": "language_filter_not_english_or_too_short"}
        )
        return None

    record = {
        "anonymized_thread_id": anonymize_thread_id(thread_url, cfg.id_salt),
        "thread_url": canonicalize_thread_url(thread_url),
        "thread_title": title,
        "opening_post_text": opening_post_text,
        "comment_texts": comment_texts,
        "full_thread_text": full_thread_text,
        "thread_date": thread_date,
        "number_of_comments": len(comment_texts),
        "scrape_timestamp": datetime.now(timezone.utc).isoformat(),
        "source_subforum_url": cfg.subforum_url,
    }

    return record


def collect_thread_urls_from_listings(
    cfg: ScraperConfig,
    robots_checker: RobotsChecker,
    summary: Dict[str, Any],
    excluded_thread_urls: Optional[Set[str]] = None,
) -> List[str]:
    """
    Visit public subforum listing pages and collect safe thread URLs.

    This function does not use search endpoints and does not visit member,
    post, attachment, avatar, or login paths.
    """

    start_url = normalize_url(cfg.subforum_url)

    if not is_same_allowed_domain(start_url, cfg.allowed_domain):
        raise ValueError(
            f"Subforum URL must be on {cfg.allowed_domain}. Got: {start_url}"
        )

    if is_disallowed_path(start_url):
        raise ValueError(f"Subforum URL is under a disallowed path: {start_url}")

    collected: List[str] = []
    excluded = excluded_thread_urls or set()
    seen_thread_urls: Set[str] = set()
    visited_listing_pages: Set[str] = set()

    current_listing_url: Optional[str] = start_url

    while (
        current_listing_url
        and len(visited_listing_pages) < cfg.max_listing_pages
        and len(collected) < cfg.max_threads
    ):
        current_listing_url = normalize_url(current_listing_url)

        if current_listing_url in visited_listing_pages:
            break

        if not is_safe_listing_url(current_listing_url, start_url, cfg):
            summary["skip_reasons"].append(
                {"url": current_listing_url, "reason": "unsafe_listing_url"}
            )
            break

        html = fetch_page(current_listing_url, cfg, robots_checker, summary)

        if html is None:
            break

        visited_listing_pages.add(current_listing_url)
        summary["listing_pages_visited"] = len(visited_listing_pages)

        page_thread_links = extract_thread_links(
            html,
            current_listing_url,
            cfg,
            summary,
        )

        for thread_url in page_thread_links:
            if thread_url not in seen_thread_urls:
                seen_thread_urls.add(thread_url)
                if thread_url in excluded:
                    summary["skip_reasons"].append({"reason": "already_in_explicit_index"})
                    continue
                collected.append(thread_url)

            if len(collected) >= cfg.max_threads:
                break

        current_listing_url = extract_next_listing_page(
            html,
            current_listing_url,
            start_url,
            cfg,
        )

    summary["candidate_thread_urls_found"] = len(seen_thread_urls)

    return collected[: cfg.max_threads]


def save_jsonl(records: List[Dict[str, Any]], path: Path) -> None:
    """Save records as JSON Lines."""

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def save_csv(records: List[Dict[str, Any]], path: Path) -> None:
    """
    Save records as CSV.

    comment_texts is serialized as a JSON string inside the CSV cell.
    """

    path.parent.mkdir(parents=True, exist_ok=True)

    if not records:
        return

    fieldnames = [
        "anonymized_thread_id",
        "thread_url",
        "thread_title",
        "opening_post_text",
        "comment_texts",
        "full_thread_text",
        "thread_date",
        "number_of_comments",
        "scrape_timestamp",
        "source_subforum_url",
    ]

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for record in records:
            row = dict(record)
            row["comment_texts"] = json.dumps(
                row.get("comment_texts", []),
                ensure_ascii=False,
            )
            writer.writerow(row)


def write_log(summary: Dict[str, Any], path: Path) -> None:
    """Write a transparent JSON log of the pilot run."""

    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)


def build_initial_summary(cfg: ScraperConfig) -> Dict[str, Any]:
    """Create the run summary object used for logging."""

    return {
        "scraping_started_utc": datetime.now(timezone.utc).isoformat(),
        "scraping_finished_utc": None,
        "subforum_url": cfg.subforum_url,
        "robots_txt_url_checked": cfg.robots_url,
        "request_delay_seconds": {
            "min": cfg.delay_min,
            "max": cfg.delay_max,
        },
        "max_threads": cfg.max_threads,
        "max_listing_pages": cfg.max_listing_pages,
        "max_thread_pages_per_thread": cfg.max_thread_pages_per_thread,
        "listing_pages_visited": 0,
        "candidate_thread_urls_found": 0,
        "skipped_disallowed": 0,
        "skipped_non_thread": 0,
        "successful_threads_scraped": 0,
        "failed_requests": 0,
        "skip_reasons": [],
        "fail_reasons": [],
    }


def main() -> None:
    """Run the cautious pilot scrape."""

    cfg = load_config()

    config.DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
    config.DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)

    summary = build_initial_summary(cfg)

    robots_checker = RobotsChecker(cfg.robots_url, cfg.user_agent)
    robots_checker.load()

    thread_urls = collect_thread_urls_from_listings(cfg, robots_checker, summary)

    records: List[Dict[str, Any]] = []

    for thread_url in thread_urls:
        if len(records) >= cfg.max_threads:
            break

        if not is_safe_thread_url(thread_url, cfg.allowed_domain):
            summary["skipped_non_thread"] += 1
            summary["skip_reasons"].append(
                {"url": thread_url, "reason": "unsafe_thread_url_after_collection"}
            )
            continue

        html = fetch_page(thread_url, cfg, robots_checker, summary)

        if html is None:
            continue

        try:
            record = extract_thread_content(
                html,
                thread_url,
                cfg,
                robots_checker,
                summary,
            )
        except Exception as exc:
            summary["failed_requests"] += 1
            summary["fail_reasons"].append(
                {"url": thread_url, "reason": f"parsing_failure: {exc}"}
            )
            continue

        if record is None:
            continue

        records.append(record)
        summary["successful_threads_scraped"] = len(records)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    jsonl_path = config.DATA_RAW_DIR / f"{cfg.output_basename}_{timestamp}.jsonl"
    csv_path = config.DATA_PROCESSED_DIR / f"{cfg.output_basename}_{timestamp}.csv"
    log_path = config.LOG_DIR / f"{cfg.output_basename}_{timestamp}_log.json"

    save_jsonl(records, jsonl_path)
    save_csv(records, csv_path)

    summary["scraping_finished_utc"] = datetime.now(timezone.utc).isoformat()
    write_log(summary, log_path)

    print(f"Done. Scraped {len(records)} thread(s).")
    print(f"JSONL: {jsonl_path}")
    print(f"CSV:   {csv_path}")
    print(f"Log:   {log_path}")


if __name__ == "__main__":
    main()
