"""Reconstruction of BERTmaxxing analysis-ready preprocessing.

Derived from historical `setup_and_run_scraper.ipynb`, cells 146, 147, 150,
151 (June 2026), and cells 197–204 for final exclusions. No network calls.

This is not a verbatim copy of the complete original notebook and is NOT
sufficient to reconstruct collection or compilation from raw scraper outputs.

Private inputs only: never commit original CSVs, raw text, IDs, or exclusions
containing individual thread identifiers to a public repository.
"""

from __future__ import annotations

import re
from collections.abc import Collection

import pandas as pd

URL_PATTERN = r"https?://\S+|www\.\S+"
TEXT_COLUMNS = (
    "thread_title", "opening_post_text", "comment_texts", "full_thread_text"
)
IDENTIFIER = "anonymized_thread_id"


def clean_analysis_text(value: object) -> str:
    """Historical cleaning (not an improved cleaning algorithm)."""
    content = "" if pd.isna(value) else str(value)
    content = re.sub(URL_PATTERN, " ", content)
    content = re.sub(r"\s+", " ", content)
    return content.strip()


def make_analysis_ready(master: pd.DataFrame) -> pd.DataFrame:
    """Replay historical notebook cells 147 and 150 in the same column order.

    This mirrors the original operation, including the first-kept ID dedup.
    Rows shorter than 200 characters were only inspected, not discarded.
    """
    required = {IDENTIFIER, "full_thread_text"}
    missing = required - set(master.columns)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")
    analysis = master.copy()
    for col in TEXT_COLUMNS:
        if col in analysis:
            analysis[col] = analysis[col].apply(clean_analysis_text)
    analysis["full_thread_text_length_clean"] = analysis["full_thread_text"].str.len()
    analysis = analysis.drop_duplicates(subset=[IDENTIFIER]).copy()
    analysis["document"] = analysis["full_thread_text"].astype(str)
    return analysis


def apply_explicit_exclusions(
    analysis_ready: pd.DataFrame, excluded_ids: Collection[str]
) -> pd.DataFrame:
    """Recreate historical two-thread exclusion using an explicit *private* set.

    Do NOT substitute keyword guesses for an observed/existing exclusion list.
    The selection of those two threads originally involved manual inspection.
    """
    if IDENTIFIER not in analysis_ready:
        raise ValueError(f"Missing column {IDENTIFIER}")
    exclusion_set = set(excluded_ids)
    if not exclusion_set:
        raise ValueError("An explicit, independently verified exclusion list is required")
    if analysis_ready[IDENTIFIER].isna().any():
        raise ValueError("Missing anonymised identifiers")
    if not exclusion_set.issubset(set(analysis_ready[IDENTIFIER].tolist())):
        raise ValueError("At least one excluded ID is not in the supplied dataset")
    return analysis_ready.loc[~analysis_ready[IDENTIFIER].isin(exclusion_set)].copy()
