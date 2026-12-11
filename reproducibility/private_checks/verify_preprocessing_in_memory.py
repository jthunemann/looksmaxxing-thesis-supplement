"""Reproduce historical cleaning in memory using original PRIVATE CSVs.

Prints aggregate counts and checks ONLY, never texts, URLs or thread IDs.
Never writes or edits source data; no requests to external services.

Run from a JupyterLab Python notebook:
    %run /path/to/this/script.py
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pandas as pd
from pandas.testing import assert_frame_equal

PROJECT = Path('/home/jovyan/Looksmaxxing_scraper')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis.historical_preprocessing import (  # noqa: E402
    IDENTIFIER,
    make_analysis_ready,
    apply_explicit_exclusions,
)

def historical_files(root: Path) -> dict[str, Path]:
    return {
        'master': root / 'data/processed/MASTER_threads_deidentified_for_analysis_20260615_1144.csv',
        'ready': root / 'data/processed/analysis_ready_threads_20260615_1658.csv',
        'final': root / 'data/processed/analysis_ready_threads_filtered_20260616_1706.csv',
    }
EXPECTED_FINAL_SHA = '62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6'


def same_table(left: pd.DataFrame, right: pd.DataFrame) -> tuple[bool, bool]:
    """Return (columns in same order, all values same); no data is printed."""
    cols_same = list(left.columns) == list(right.columns)
    if not cols_same or left.shape != right.shape:
        return cols_same, False
    # Filtering preserves source pandas index labels, while a saved CSV read
    # generates a fresh RangeIndex. CSV files do not store pandas indexes when
    # written with index=False; compare real column data in existing row order.
    left_csv = left.reset_index(drop=True)
    right_csv = right.reset_index(drop=True)
    try:
        assert_frame_equal(left_csv, right_csv, check_dtype=False, check_exact=True)
        return True, True
    except AssertionError:
        return True, False


def print_safe_diagnostics(reproduced: pd.DataFrame, saved: pd.DataFrame) -> None:
    """Print only counts and booleans; NEVER print source values or IDs."""
    id_col = IDENTIFIER
    print('Verification details (aggregates only):')
    print('  Same dimensions:', reproduced.shape == saved.shape)
    print('  Same column names and order:', list(reproduced.columns) == list(saved.columns))
    if id_col in reproduced.columns and id_col in saved.columns:
        print('  Same retained ID set:', set(reproduced[id_col]) == set(saved[id_col]))
        print('  Same retained ID order:', reproduced[id_col].tolist() == saved[id_col].tolist())
    print('  Same pandas index labels:', reproduced.index.equals(saved.index))
    if reproduced.shape == saved.shape and list(reproduced.columns) == list(saved.columns):
        lhs, rhs = reproduced.reset_index(drop=True), saved.reset_index(drop=True)
        differing_cols = 0
        differing_rows = pd.Series(False, index=lhs.index)
        for column in lhs.columns:
            # Keep diagnostics aggregate-only; no column values or row identities.
            equal = lhs[column].eq(rhs[column]) | (lhs[column].isna() & rhs[column].isna())
            unequal = ~equal.fillna(False)
            if unequal.any():
                differing_cols += 1
                differing_rows |= unequal
        print('  Columns with any differing values:', differing_cols)
        print('  Rows with at least one differing value:', int(differing_rows.sum()))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main(root: Path = PROJECT) -> None:
    FILES = historical_files(root)
    print('BERTmaxxing | in-memory historical preprocessing replay')
    print('PRIVATE input files; no files written; no network; no text or IDs printed.\n')
    if not all(path.exists() for path in FILES.values()):
        print('Missing historical files:', [name for name, p in FILES.items() if not p.exists()])
        raise SystemExit(1)

    master, ready, final = (pd.read_csv(FILES[key], low_memory=False) for key in ('master', 'ready', 'final'))
    print('Loaded rows: master={}, ready={}, final={}'.format(len(master), len(ready), len(final)))
    if not all(IDENTIFIER in df.columns for df in (master, ready, final)):
        print('FAIL: Missing identifier column')
        raise SystemExit(1)
    if not all(df[IDENTIFIER].notna().all() and df[IDENTIFIER].is_unique for df in (master, ready, final)):
        print('FAIL: Duplicate or missing identifier in source data')
        raise SystemExit(1)

    reproduced = make_analysis_ready(master)
    cols_same, values_same = same_table(reproduced, ready)
    print('Replayed cleaning has original column order:', cols_same)
    print('Replayed cleaning matches ALL saved analysis-ready values:', values_same)

    # Exclusion identities are INFERRED from the observed final file for this
    # verification check only; we DO NOT claim this re-identifies the historical
    # human decision procedure or validates exclusion reasons.
    observed_exclusions = set(ready[IDENTIFIER]) - set(final[IDENTIFIER])
    print('Final-file inferred excluded rows:', len(observed_exclusions))
    print('Unexpected IDs added in final:', len(set(final[IDENTIFIER]) - set(ready[IDENTIFIER])))
    if len(observed_exclusions) != 2:
        print('FAIL: Expected two excluded rows. Stopping.')
        raise SystemExit(1)
    reproduced_final = apply_explicit_exclusions(reproduced, observed_exclusions)
    cols_final, values_final = same_table(reproduced_final, final)
    print('Replayed filtering has original column order:', cols_final)
    print('Replayed filtering matches ALL saved final values:', values_final)
    if not values_final:
        print_safe_diagnostics(reproduced_final, final)
    print('Saved final CSV matches BERTopic source SHA-256:', sha256_file(FILES['final']) == EXPECTED_FINAL_SHA)

    if all((cols_same, values_same, cols_final, values_final,
            sha256_file(FILES['final']) == EXPECTED_FINAL_SHA)):
        print('\nPASS: Historical cleaning and filtering replay matched saved tables in memory.')
        print('LIMIT: Exclusion IDs inferred from the final table; not an independent replication of the exclusion decision.')
        print('LIMIT: Master compilation is audited separately; not verified by this script.')
    else:
        print('\nREQUIRES REVIEW: At least one check did not match; do not overwrite source files.')
        raise SystemExit(1)


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description='Read-only historical preprocessing audit')
    p.add_argument('--root', type=Path, default=PROJECT)
    a = p.parse_args()
    main(a.root)
