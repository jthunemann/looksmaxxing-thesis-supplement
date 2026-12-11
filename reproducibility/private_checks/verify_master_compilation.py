#!/usr/bin/env python3
"""BERTmaxxing: read-only historical 1,363-thread master compilation audit.

Reconstructed from notebook setup_and_run_scraper.ipynb, cells 128–135.
Data processing is performed in memory; no files are written; no network calls.
Outputs are aggregate counts, comparisons and non-sensitive filenames only.
This reproduces the saved historical *compilation procedure*, not a fresh scrape.

Place in JupyterLab and run in a Python cell:
    %run BERTmaxxing_master_compilation_audit_readonly.py

Or in the terminal:
    python BERTmaxxing_master_compilation_audit_readonly.py --root /home/jovyan/Looksmaxxing_scraper
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import pandas as pd

SOURCE_FILENAMES = (
    "compiled_threads_with_urls_20260611_1403.csv",
    "compiled_threads_with_urls_20260614_1744.csv",
    "compiled_threads_with_urls_20260614_1757.csv",
    "compiled_threads_with_urls_20260615_0926.csv",
    "looksmaxxing_incremental_threads_20260611T124740Z.csv",
    "looksmaxxing_incremental_threads_20260614T165419Z.csv",
    "looksmaxxing_incremental_threads_20260614T175858Z.csv",
    "looksmaxxing_incremental_threads_20260614T193031Z.csv",
    "looksmaxxing_incremental_threads_20260614T202721Z.csv",
    "looksmaxxing_incremental_threads_20260615T093843Z.csv",
    "looksmaxxing_pilot_threads_20260602T103605Z.csv",
    "looksmaxxing_pilot_threads_20260602T104255Z.csv",
    "looksmaxxing_pilot_threads_20260608T132146Z.csv",
    "looksmaxxing_pilot_threads_20260608T142621Z.csv",
    "looksmaxxing_pilot_threads_20260608T144924Z.csv",
    "looksmaxxing_pilot_threads_20260609T111027Z.csv",
)

EXPECTED_TOTAL = 2_988
EXPECTED_UNIQUE = 1_363
PROJECT_DEFAULT = Path('/home/jovyan/Looksmaxxing_scraper')


def extract_plain_url(value: object) -> str:
    """Historical implementation from notebook cell 128."""
    value = str(value)
    match = re.search(r"https?://[^\]\)\s]+", value)
    return match.group(0) if match else value


def canonicalize_thread_url(value: object) -> str:
    """Historical URL normalization, including first-page pagination removal."""
    value = extract_plain_url(value).strip()
    if not value or value.lower() == 'nan':
        return ''
    parsed = urlparse(value)
    parsed = parsed._replace(query='', fragment='')
    path = re.sub(r'/page-\d+/?$', '/', parsed.path, flags=re.IGNORECASE)
    if path and not path.endswith('/'):
        path += '/'
    parsed = parsed._replace(path=path)
    return urlunparse(parsed)


def csv_round_trip(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalise dtype/NA representation as the historical CSV write/read did."""
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False)
    buffer.seek(0)
    return pd.read_csv(buffer)


def compare_frames(a: pd.DataFrame, b: pd.DataFrame) -> dict:
    """Aggregate-only diagnostics. Never emit cell values or thread identifiers."""
    out = {'same_columns': list(a.columns) == list(b.columns),
           'same_rows': len(a) == len(b),
           'all_values_equal': False,
           'different_columns': [],
           'different_cells': None}
    if not out['same_columns'] or not out['same_rows']:
        return out
    left = a.reset_index(drop=True)
    right = b.reset_index(drop=True)
    equal = pd.DataFrame(index=left.index)
    for col in left.columns:
        l, r = left[col], right[col]
        if pd.api.types.is_numeric_dtype(l) and pd.api.types.is_numeric_dtype(r):
            import numpy as np
            equal[col] = pd.Series(np.isclose(l.to_numpy(dtype=float), r.to_numpy(dtype=float), rtol=1e-12, atol=1e-7, equal_nan=True), index=left.index)
        else:
            equal[col] = l.astype('string').fillna('<MISSING>').eq(r.astype('string').fillna('<MISSING>'))
    out['different_columns'] = [str(x) for x in left.columns if not equal[x].all()]
    out['different_cells'] = int((~equal).to_numpy().sum())
    out['all_values_equal'] = out['different_cells'] == 0
    return out


def run(root: Path) -> int:
    processed = root / 'data' / 'processed'
    source_paths = [processed / n for n in SOURCE_FILENAMES]
    expected_paths = {
        'internal master': processed / 'MASTER_threads_with_urls_20260615_1144.csv',
        'deidentified master': processed / 'MASTER_threads_deidentified_for_analysis_20260615_1144.csv',
        'source summary': processed / 'MASTER_file_summary_20260615_1144.csv',
    }

    print('BERTmaxxing | Private upstream master compilation audit')
    print('Read only; no forum requests; no records, URLs, or thread IDs printed.\n')
    missing = [p.name for p in source_paths + list(expected_paths.values()) if not p.is_file()]
    if missing:
        print('MISSING FILES (names only):')
        for name in missing:
            print('  ', name)
        print('STATUS: INCOMPLETE (no compilation attempted)')
        return 2

    dfs = []
    for i, p in enumerate(source_paths, start=1):
        try:
            temp = pd.read_csv(p)
        except Exception as e:
            print('UNREADABLE FILE:', p.name, 'error category:', type(e).__name__)
            return 2
        if 'thread_url' not in temp.columns:
            print('MISSING thread_url COLUMN:', p.name)
            return 2
        temp['source_csv_file'] = p.name
        temp['source_csv_order'] = i
        temp['source_file_modified'] = p.stat().st_mtime
        dfs.append(temp)

    all_df = pd.concat(dfs, ignore_index=True)
    all_df['thread_url'] = all_df['thread_url'].apply(canonicalize_thread_url)
    if 'source_subforum_url' in all_df.columns:
        all_df['source_subforum_url'] = all_df['source_subforum_url'].apply(extract_plain_url)
    # Match the exact historical filter, rather than a redesigned domain policy.
    all_df = all_df[
        all_df['thread_url'].astype(str).str.startswith('https://forum.looksmaxxing.com/threads/')
    ].copy()
    all_df['scrape_timestamp_parsed'] = (
        pd.to_datetime(all_df['scrape_timestamp'], errors='coerce', utc=True)
        if 'scrape_timestamp' in all_df.columns else pd.NaT
    )

    compiled = (all_df.sort_values(
        by=['scrape_timestamp_parsed', 'source_file_modified', 'source_csv_order'],
        ascending=[True, True, True]
    ).drop_duplicates(subset=['thread_url'], keep='last').reset_index(drop=True))
    compiled['full_thread_text_length'] = compiled['full_thread_text'].astype(str).str.len()
    compiled['opening_post_length'] = compiled['opening_post_text'].astype(str).str.len()
    public = compiled.drop(columns=[
        'thread_url', 'source_subforum_url', 'source_csv_file', 'source_csv_order',
        'source_file_modified', 'scrape_timestamp_parsed'
    ], errors='ignore')
    summary = (all_df.groupby('source_csv_file').agg(
        rows_before_dedup=('thread_url', 'size'),
        unique_thread_urls=('thread_url', 'nunique')
    ).reset_index().sort_values('source_csv_file'))

    print('Source CSVs loaded:', len(source_paths))
    print('Records after historical eligibility filter:', len(all_df), '(expected 2988)')
    print('Unique canonical URLs:', int(all_df['thread_url'].nunique()), '(expected 1363)')
    print('Removed as duplicate URLs:', len(all_df) - len(compiled), '(expected 1625)')
    print('Reconstructed master records:', len(compiled))
    print('Duplicate canonical URLs in reconstructed master:', int(compiled['thread_url'].duplicated().sum()))
    print('Duplicate anonymised IDs in reconstructed master:', int(compiled['anonymized_thread_id'].duplicated().sum()))
    counts_ok = (len(source_paths) == 16 and len(all_df) == EXPECTED_TOTAL and len(compiled) == EXPECTED_UNIQUE
                 and compiled['thread_url'].nunique() == EXPECTED_UNIQUE
                 and compiled['anonymized_thread_id'].nunique() == EXPECTED_UNIQUE)

    saved_internal = pd.read_csv(expected_paths['internal master'])
    saved_public = pd.read_csv(expected_paths['deidentified master'])
    saved_summary = pd.read_csv(expected_paths['source summary'])
    replay_internal = csv_round_trip(compiled)
    replay_public = csv_round_trip(public)
    replay_summary = csv_round_trip(summary)

    for label, reconstructed, saved in [
        ('Internal master', replay_internal, saved_internal),
        ('Deidentified master', replay_public, saved_public),
        ('Source summary', replay_summary, saved_summary),
    ]:
        result = compare_frames(reconstructed, saved)
        print(f'\n{label}:')
        print('  same column order:', result['same_columns'])
        print('  same row count:', result['same_rows'])
        print('  same values and row order:', result['all_values_equal'])
        if not result['all_values_equal']:
            print('  differing columns (column names only):', result['different_columns'])
            print('  number of differing cells:', result['different_cells'] if result['different_cells'] is not None else 'not comparable')

    urlset_ok = set(compiled['thread_url']) == set(saved_internal['thread_url'])
    idset_ok = set(compiled['anonymized_thread_id']) == set(saved_internal['anonymized_thread_id'])
    print('\nCanonical thread URL sets agree:', urlset_ok)
    print('Anonymised ID sets agree:', idset_ok)

    # Diagnostic comparisons independent of input row ordering and file mtimes.
    # These are NOT substitutes for strict reproduction of the historical CSV.
    if urlset_ok and len(compiled) == len(saved_internal):
        common_columns = [c for c in saved_internal.columns if c != 'source_file_modified']
        rel = (csv_round_trip(compiled)[common_columns]
               .sort_values('thread_url').reset_index(drop=True))
        saved = (saved_internal[common_columns]
                 .sort_values('thread_url').reset_index(drop=True))
        print('Internal master values match ignoring file mtime and row order:',
              compare_frames(rel, saved)['all_values_equal'])
    if idset_ok and len(public) == len(saved_public):
        rel = (csv_round_trip(public)
               .sort_values('anonymized_thread_id').reset_index(drop=True))
        saved = (saved_public
                 .sort_values('anonymized_thread_id').reset_index(drop=True))
        print('Deidentified values match regardless of row order:',
              compare_frames(rel, saved)['all_values_equal'])

    print('Current file mtimes are not independently validated against historical metadata.')

    results = [compare_frames(csv_round_trip(f), saved)['all_values_equal'] for f, saved in [
        (compiled, saved_internal), (public, saved_public), (summary, saved_summary)
    ]]
    if counts_ok and all(results) and urlset_ok and idset_ok:
        print('\nPASS: Historical master compilation replay matches saved master and source summary.')
        print('LIMIT: This reproduces the historical input snapshot and deduplication, not the live scrape.')
        return 0
    print('\nREQUIRES REVIEW: At least one upstream compilation check differs; no files altered.')
    print('If only source_file_modified differs, file modification times may have changed since 2026.')
    return 1


def self_test() -> None:
    from io import StringIO
    assert canonicalize_thread_url('https://forum.looksmaxxing.com/threads/alpha.1/page-2/?foo=1#bar') == 'https://forum.looksmaxxing.com/threads/alpha.1/'
    assert canonicalize_thread_url('[x](https://forum.looksmaxxing.com/threads/alpha.1/?a=2)') == 'https://forum.looksmaxxing.com/threads/alpha.1/'
    assert canonicalize_thread_url('NaN') == ''
    assert extract_plain_url('something') == 'something'
    old = pd.DataFrame({'a':[1, 2], 'b':['abc','def']})
    same = csv_round_trip(old)
    assert compare_frames(old,same)['all_values_equal']
    changed = pd.DataFrame({'a':[1,3], 'b':['abc','def']})
    assert not compare_frames(old,changed)['all_values_equal']
    print('PASS: 6 synthetic assertions (URL handling, CSV round-trip, mismatch detection).')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Read-only master compilation replay (no network)')
    parser.add_argument('--root', type=Path, default=PROJECT_DEFAULT)
    parser.add_argument('--self-test', action='store_true')
    args, unknown = parser.parse_known_args()
    if args.self_test:
        self_test()
    else:
        sys.exit(run(args.root))
