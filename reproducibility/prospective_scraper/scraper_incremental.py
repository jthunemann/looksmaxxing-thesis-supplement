import argparse
import csv
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Set, List, Dict, Any

import config

from scraper import (
    ScraperConfig,
    RobotsChecker,
    build_initial_summary,
    collect_thread_urls_from_listings,
    is_safe_thread_url,
    fetch_page,
    extract_thread_content,
    save_jsonl,
    save_csv,
    write_log,
    normalize_url,
    canonicalize_thread_url,
)


def extract_plain_url(value: str) -> str:
    """Extract a plain URL if a value accidentally contains Markdown formatting."""
    value = str(value)
    match = re.search(r"https?://[^\]\)\s]+", value)
    if match:
        return match.group(0)
    return value


def load_existing_thread_urls(index_path: Path) -> Set[str]:
    """Load a single explicitly selected private CSV with thread_url column.

    Historical code scanned all CSVs under data/processed, potentially pulling
    data from unintended datasets. Explicit selection makes the run auditable.
    """
    if not index_path.is_file():
        raise FileNotFoundError(f"Explicit existing-URL index not found: {index_path}")

    existing_urls: Set[str] = set()
    with index_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if "thread_url" not in (reader.fieldnames or []):
            raise ValueError("Existing-URL index requires a thread_url column")
        for row in reader:
            value = row.get("thread_url", "")
            if not value:
                continue
            url = canonicalize_thread_url(normalize_url(extract_plain_url(value)))
            if not is_safe_thread_url(url, config.ALLOWED_DOMAIN):
                raise ValueError("Existing-URL index contains an invalid or out-of-scope URL")
            existing_urls.add(url)
    return existing_urls


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Incremental scraper that skips already collected thread URLs."
    )

    parser.add_argument(
        "--subforum-url",
        required=True,
        help="Exact public looksmaxxing subforum URL.",
    )

    parser.add_argument(
        "--max-new-threads",
        type=int,
        default=150,
        help="Number of new, not-yet-collected threads to scrape. Default: 150.",
    )

    parser.add_argument(
        "--existing-index",
        required=True,
        type=Path,
        help="Explicit private CSV containing a thread_url column; never publish this file.",
    )

    parser.add_argument(
        "--max-listing-pages",
        type=int,
        default=50,
        help="Maximum number of subforum listing pages to visit. Default: 50.",
    )

    parser.add_argument(
        "--max-thread-pages",
        type=int,
        default=config.MAX_THREAD_PAGES_PER_THREAD,
        help="Maximum pagination pages per thread. Default from config.py.",
    )

    parser.add_argument(
        "--delay-min",
        type=float,
        default=5.0,
        help="Minimum delay between requests in seconds. Default: 5.",
    )

    parser.add_argument(
        "--delay-max",
        type=float,
        default=12.0,
        help="Maximum delay between requests in seconds. Default: 12.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.delay_min < 3:
        raise ValueError("delay-min should be at least 3 seconds.")

    if args.delay_max < args.delay_min:
        raise ValueError("delay-max must be greater than or equal to delay-min.")

    if args.max_new_threads < 1 or args.max_listing_pages < 1 or args.max_thread_pages < 1:
        raise ValueError("All numeric scraping limits must be positive")
    if not config.ID_SALT or len(config.ID_SALT) < 16 or not config.USER_AGENT:
        raise ValueError("Set private BERTMAXXING_ID_SALT and BERTMAXXING_USER_AGENT")

    config.DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
    config.DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)

    existing_urls = load_existing_thread_urls(args.existing_index)

    print(f"Existing thread URLs loaded: {len(existing_urls)}")

    cfg = ScraperConfig(
        subforum_url=args.subforum_url,
        max_threads=args.max_new_threads,
        max_listing_pages=args.max_listing_pages,
        max_thread_pages_per_thread=args.max_thread_pages,
        delay_min=args.delay_min,
        delay_max=args.delay_max,
        output_basename="looksmaxxing_incremental_threads",
    )

    summary: Dict[str, Any] = build_initial_summary(cfg)
    summary["incremental_mode"] = True
    summary["existing_thread_urls_loaded"] = len(existing_urls)
    summary["requested_new_threads"] = args.max_new_threads

    robots_checker = RobotsChecker(cfg.robots_url, cfg.user_agent)
    robots_checker.load()

    # Exclude previously collected URLs *before* applying the candidate cap.
    # The historical implementation stopped scanning at a fixed candidate cap,
    # sometimes leaving too few new candidates when old threads dominated.
    new_candidate_urls = collect_thread_urls_from_listings(
        cfg, robots_checker, summary, excluded_thread_urls=existing_urls
    )
    summary["new_candidate_thread_urls_after_existing_filter"] = len(new_candidate_urls)
    print(f"New candidate thread URLs: {len(new_candidate_urls)}")

    records = []

    for thread_url in new_candidate_urls:
        if len(records) >= args.max_new_threads:
            break

        if not is_safe_thread_url(thread_url, cfg.allowed_domain):
            summary["skipped_non_thread"] += 1
            summary["skip_reasons"].append({
                "url": thread_url,
                "reason": "unsafe_thread_url_after_existing_filter"
            })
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
            summary["fail_reasons"].append({
                "url": thread_url,
                "reason": f"parsing_failure: {exc}"
            })
            continue

        if record is None:
            continue

        records.append(record)
        summary["successful_threads_scraped"] = len(records)

        print(f"Scraped new thread {len(records)} / {args.max_new_threads}")

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    jsonl_path = config.DATA_RAW_DIR / f"looksmaxxing_incremental_threads_{timestamp}.jsonl"
    csv_path = config.DATA_PROCESSED_DIR / f"looksmaxxing_incremental_threads_{timestamp}.csv"
    log_path = config.LOG_DIR / f"looksmaxxing_incremental_threads_{timestamp}_log.json"

    save_jsonl(records, jsonl_path)
    save_csv(records, csv_path)

    summary["scraping_finished_utc"] = datetime.now(timezone.utc).isoformat()
    summary["output_jsonl"] = str(jsonl_path)
    summary["output_csv"] = str(csv_path)

    write_log(summary, log_path)

    print("\nDone.")
    print(f"New threads scraped: {len(records)}")
    print(f"JSONL: {jsonl_path}")
    print(f"CSV:   {csv_path}")
    print(f"Log:   {log_path}")


if __name__ == "__main__":
    main()
