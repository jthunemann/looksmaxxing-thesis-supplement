#!/usr/bin/env python3
"""Export only aggregated scraper run counts from a PRIVATE JSON log.

Never copies individual URL lists, error reasons, user-agent tokens, salt,
thread titles, text, or thread-level output. Review aggregate releases too.
"""
import argparse
import json
from pathlib import Path

FIELDS = (
    'max_threads', 'max_listing_pages', 'max_thread_pages_per_thread',
    'listing_pages_visited', 'candidate_thread_urls_found',
    'skipped_disallowed', 'skipped_non_thread',
    'successful_threads_scraped', 'failed_requests',
    'incremental_mode', 'existing_thread_urls_loaded',
    'requested_new_threads', 'new_candidate_thread_urls_after_existing_filter',
)


def summarise(log: dict) -> dict:
    if not isinstance(log, dict):
        raise ValueError('Input log must be a JSON object')
    return {
        'source': 'aggregate run-summary export (no thread-level records)',
        'caveat': 'Verify collection provenance and release permission before publication.',
        'counts': {key: log[key] for key in FIELDS if key in log and isinstance(log[key], (int, float, bool))},
    }


def main():
    ap=argparse.ArgumentParser(description='Export aggregate-only summary from a restricted scraper log')
    ap.add_argument('input_json', type=Path)
    ap.add_argument('output_json', type=Path)
    args=ap.parse_args()
    if args.input_json.resolve()==args.output_json.resolve():
        raise ValueError('Source and destination must be different (never overwrite original logs)')
    if args.output_json.exists():
        raise FileExistsError('Refusing to overwrite an existing output file')
    source=json.loads(args.input_json.read_text(encoding='utf-8'))
    dest=summarise(source)
    args.output_json.parent.mkdir(parents=True,exist_ok=True)
    with args.output_json.open('x',encoding='utf-8') as fh:
        json.dump(dest,fh,indent=2)
        fh.write('\n')
    print('Aggregate-only file written. Manually check the file before sharing.')

if __name__=='__main__':
    main()
