"""Offline synthetic example for historical compilation and text preprocessing.

Uses invented identifiers and dummy URLs; creates files only in a temporary
directory and prints no individual text/IDs/URLs. Never contacts the forum.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd

import sys
from pathlib import Path as _Path
sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from analysis.historical_compilation import compile_sources, csv_round_trip
from analysis.historical_preprocessing import make_analysis_ready, apply_explicit_exclusions


def main() -> None:
    with TemporaryDirectory() as temp_dir:
        folder = Path(temp_dir)
        srcs = (
            'synthetic_a.csv', 'synthetic_b.csv'
        )
        def row(code,stamp,text):
            return {
                'anonymized_thread_id': 'synthetic-'+code,
                'thread_url': 'https://forum.looksmaxxing.com/threads/synthetic-'+code+'.101/',
                'thread_title': 'Synthetic example '+code,
                'opening_post_text': 'Synthetic opening '+code,
                'comment_texts': '[]',
                'full_thread_text': text,
                'thread_date': '2020-01-01',
                'number_of_comments': 0,
                'scrape_timestamp': stamp,
                'source_subforum_url': 'https://example.invalid/synthetic-forum/',
            }
        pd.DataFrame([
            row('a','2020-01-01T10:00:00Z','First  https://example.invalid/test'),
            row('b','2020-01-01T10:00:00Z','Second'),
        ]).to_csv(folder/srcs[0],index=False)
        pd.DataFrame([
            row('a','2020-01-02T10:00:00Z','Updated first  https://example.invalid/test'),
            row('c','2020-01-02T10:00:00Z','Administrative synthetic example'),
        ]).to_csv(folder/srcs[1],index=False)
        result = compile_sources(folder, srcs)
        assert result.eligible_records == 4
        assert result.unique_threads == 3
        ready = make_analysis_ready(csv_round_trip(result.deidentified_master))
        final = apply_explicit_exclusions(ready, ['synthetic-c'])
        assert len(final) == 2
        assert list(final['document']) == list(final['full_thread_text'])
        assert all('example.invalid' not in x for x in final['document'])
        print('Synthetic pipeline: 4 eligible rows → 3 unique → 2 after explicit exclusion')
        print('PASS: offline compilation, cleaning and exclusion demonstration')

if __name__ == '__main__':
    main()
