"""Historical BERTmaxxing 16-file master compilation, reconstructed from notebook.

This faithfully reproduces the algorithm audited in the user's private JupyterLab
on 2026-12-11. It is not a newer or improved compilation policy. It processes
historical source files in memory; no network calls or output files are made.

The original deduplication order depends on current filesystem source file
modification times, which are not independently validated historical timestamps.
For exact historical reproduction, compare the outputs to the saved historical
masters using `private_checks/verify_master_compilation.py`.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
from urllib.parse import urlparse, urlunparse
import io
import re

import pandas as pd

SOURCE_FILENAMES = (
    'compiled_threads_with_urls_20260611_1403.csv',
    'compiled_threads_with_urls_20260614_1744.csv',
    'compiled_threads_with_urls_20260614_1757.csv',
    'compiled_threads_with_urls_20260615_0926.csv',
    'looksmaxxing_incremental_threads_20260611T124740Z.csv',
    'looksmaxxing_incremental_threads_20260614T165419Z.csv',
    'looksmaxxing_incremental_threads_20260614T175858Z.csv',
    'looksmaxxing_incremental_threads_20260614T193031Z.csv',
    'looksmaxxing_incremental_threads_20260614T202721Z.csv',
    'looksmaxxing_incremental_threads_20260615T093843Z.csv',
    'looksmaxxing_pilot_threads_20260602T103605Z.csv',
    'looksmaxxing_pilot_threads_20260602T104255Z.csv',
    'looksmaxxing_pilot_threads_20260608T132146Z.csv',
    'looksmaxxing_pilot_threads_20260608T142621Z.csv',
    'looksmaxxing_pilot_threads_20260608T144924Z.csv',
    'looksmaxxing_pilot_threads_20260609T111027Z.csv',
)
EXPECTED_ELIGIBLE = 2_988
EXPECTED_UNIQUE = 1_363
PROJECT_DEFAULT = Path('/home/jovyan/Looksmaxxing_scraper')


def extract_plain_url(value: object) -> str:
    value = str(value)
    match = re.search(r'https?://[^\]\)\s]+', value)
    return match.group(0) if match else value


def canonicalize_thread_url(value: object) -> str:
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


@dataclass
class CompilationResult:
    internal_master: pd.DataFrame
    deidentified_master: pd.DataFrame
    source_summary: pd.DataFrame
    eligible_records: int
    unique_threads: int


def compile_sources(
    processed_dir: Path,
    source_filenames: Sequence[str] = SOURCE_FILENAMES,
) -> CompilationResult:
    """Reproduce historical sort/dedup/column construction; keep only in memory.

    This is not a revised sampler or dedup strategy. In particular, keeping
    last after timestamp/file mtime/order sorting does not guarantee longest
    or most representative thread content.
    """
    sources = []
    for i, name in enumerate(source_filenames, start=1):
        if Path(name).name != name or not name.endswith('.csv'):
            raise ValueError('Source file names must be plain CSV basenames')
        path = processed_dir / name
        temp = pd.read_csv(path)
        if 'thread_url' not in temp.columns:
            raise ValueError('Missing thread_url field in source CSV')
        temp['source_csv_file'] = name
        temp['source_csv_order'] = i
        temp['source_file_modified'] = path.stat().st_mtime
        sources.append(temp)
    if not sources:
        raise ValueError('At least one source CSV is required')
    all_df = pd.concat(sources, ignore_index=True)
    all_df['thread_url'] = all_df['thread_url'].apply(canonicalize_thread_url)
    if 'source_subforum_url' in all_df.columns:
        all_df['source_subforum_url'] = all_df['source_subforum_url'].apply(extract_plain_url)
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
    deidentified = compiled.drop(columns=[
        'thread_url', 'source_subforum_url', 'source_csv_file',
        'source_csv_order', 'source_file_modified', 'scrape_timestamp_parsed'
    ], errors='ignore')
    summary = (all_df.groupby('source_csv_file').agg(
        rows_before_dedup=('thread_url', 'size'),
        unique_thread_urls=('thread_url', 'nunique')
    ).reset_index().sort_values('source_csv_file'))
    return CompilationResult(compiled, deidentified, summary, len(all_df), len(compiled))


def csv_round_trip(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalise dtype/NA representation as the historical CSV write/read did."""
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False)
    buffer.seek(0)
    return pd.read_csv(buffer)
