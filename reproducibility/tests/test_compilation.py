"""Synthetic tests of historical master compilation and source-code parity."""
import importlib.util
import math
from pathlib import Path

import pandas as pd
import pytest

from analysis.historical_compilation import (
    SOURCE_FILENAMES, compile_sources, csv_round_trip, canonicalize_thread_url
)
from private_checks.verify_master_compilation import (
    canonicalize_thread_url as audit_canonicalize,
    csv_round_trip as audit_round_trip,
    compare_frames,
)


def row(code, text, timestamp, suffix=''):
    return {
        'anonymized_thread_id': 'synthetic-'+code,
        'thread_url': 'https://forum.looksmaxxing.com/threads/' + 'synthetic-'+code+'.101/'+suffix,
        'thread_title': 'Synthetic',
        'opening_post_text': 'Opening',
        'comment_texts': '[]',
        'full_thread_text': text,
        'thread_date': '2020-01-01',
        'number_of_comments': 0,
        'scrape_timestamp': timestamp,
        'source_subforum_url': 'https://example.invalid/',
    }


def test_source_count_is_sixteen_and_historically_ordered():
    assert len(SOURCE_FILENAMES) == 16
    assert len(set(SOURCE_FILENAMES)) == 16
    assert SOURCE_FILENAMES[0].startswith('compiled_threads_with_urls_')


@pytest.mark.parametrize('url', [
    'https://forum.looksmaxxing.com/threads/' + 'synthetic-a.101/page-2/?x=1#hi',
    'https://forum.looksmaxxing.com/threads/' + 'synthetic-a.101/',
    '[text](https://forum.looksmaxxing.com/threads/' + 'synthetic-a.101/?abc=1)',
    'NaN',
])
def test_canonicalize_matches_prior_audited_script(url):
    assert canonicalize_thread_url(url) == audit_canonicalize(url)


def test_deduplicate_by_last_timestamp_and_track_source(tmp_path):
    names = ['synthetic_a.csv', 'synthetic_b.csv']
    pd.DataFrame([
        row('a','old version','2020-01-01T00:00:00Z','page-2/?x=1'),
        row('b','retained version','2020-01-01T00:00:00Z'),
    ]).to_csv(tmp_path / names[0], index=False)
    pd.DataFrame([
        row('a','new version','2020-01-02T00:00:00Z'),
        row('c','excluded later','2020-01-02T00:00:00Z'),
    ]).to_csv(tmp_path / names[1], index=False)
    r = compile_sources(tmp_path, names)
    assert r.eligible_records == 4
    assert r.unique_threads == 3
    assert r.internal_master['thread_url'].nunique() == 3
    newest = r.internal_master.loc[r.internal_master['anonymized_thread_id'] == 'synthetic-a'].iloc[0]
    assert newest['full_thread_text'] == 'new version'
    assert len(r.source_summary) == 2
    assert list(r.deidentified_master.columns) == [
        c for c in r.internal_master.columns if c not in (
            'thread_url','source_subforum_url','source_csv_file',
            'source_csv_order','source_file_modified','scrape_timestamp_parsed'
        )
    ]
    assert compare_frames(csv_round_trip(r.internal_master),audit_round_trip(r.internal_master))['all_values_equal']


def test_invalid_source_file_rejected(tmp_path):
    with pytest.raises(ValueError):
        compile_sources(tmp_path, ['../somewhere.csv'])


def test_malformed_source_rejected(tmp_path):
    (tmp_path/'bad.csv').write_text('not_url\na\n')
    with pytest.raises(ValueError,match='thread_url'):
        compile_sources(tmp_path, ['bad.csv'])
