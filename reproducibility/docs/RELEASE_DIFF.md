# Historical vs. reconstructed vs. prospective components

| Component | Origin | Reproducibility status |
|---|---|---|
| `private_checks/verify_master_compilation.py` | Read-only audit script already run by researcher | User's audit passed 16 input CSVs, 2,988 eligible, 1,363 unique, master and summary comparisons |
| `analysis/historical_compilation.py` | Refactor of the historical notebook and private master audit | Offline synthetic tests; preserves historical sort/dedup logic. Re-run private audit after integration. |
| `analysis/historical_preprocessing.py` | Refactor of notebook cleaning/exclusion steps from V1.1 | User-run values replay passed on 1,363/1,361 private records |
| `private_checks/verify_preprocessing_in_memory.py` | V1.1 read-only script, with optional `--root` and updated explanatory line | Previously passed in researcher's environment; minor wrapper modifications unverified on private files until rerun |
| `tools/create_private_manifest.py` | Newly authored | Makes byte hashes of currently saved files, not proof of historical execution dates |
| `prospective_scraper/` | Later reviewed V2 extraction/collection improvement | Synthetic offline tests only; NOT original historical scraper |
| `tests/` | Synthetic fixtures and regression tests | No real user-generated discussions |

The code package was built **after** the thesis analyses. Do not backdate its
creation, tests, or review records to the original collection period.
