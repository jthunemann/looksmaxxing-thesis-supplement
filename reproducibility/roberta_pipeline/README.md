# RoBERTa: historical aggregation and saved-results verification

**Status: local staging, not a fully reproduced inference pipeline.**

- `analysis/historical_aggregation.py`: source-recovered 480-content-token chunking,
  post-softmax sentiment and post-sigmoid emotion scores, equal-weight chunk mean.
  The notebook also contained a later tokenizer-overflow variant; exact execution
  history/tokenizer revision is not independently authenticated.
- `tools/audit_saved_results.py`: original 41-check private saved-results audit;
  also verifies Phase 2 join, Phase 3 aggregates and available validation sample.
- `tests/`: entirely fictional small-unit tests, no model downloads.

In the original JupyterLab project, run `python tools/audit_saved_results.py
--root /home/jovyan/Looksmaxxing_scraper` from this folder.

**Verified locally by researcher:** 41 passed, 0 critical failures, 1 not
verified. 1,361 threads, 2,169 sentiment and emotion *historical recorded*
chunks. Original per-chunk prediction files were not verified or available.
No claim that transforming raw threads into these scores was independently
reproduced. An annotation sample alone does not establish human agreement.
The 11 emotion outputs describe model signals, not measured user feelings.
