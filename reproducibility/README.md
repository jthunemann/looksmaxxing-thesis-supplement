# BERTmaxxing — consolidated reproducibility code (local release candidate)

**Status (11 December 2026): LOCAL RELEASE CANDIDATE — NOT YET READY TO MERGE TO GITHUB.**

This directory brings together code for collection/preprocessing, BERTopic, RoBERTa, Phase 3 statistics, and figure regeneration. The researcher's private JupyterLab audits verify consistency with the historical **saved data and outputs**. They **do not** prove a fresh end-to-end retraining of the models or that historical online collection could be repeated unchanged.

## Repository map

| Path | Purpose | Verified scope |
| --- | --- | --- |
| `analysis/`, `private_checks/`, `prospective_scraper/`, `tests/` | Historical compilation/cleaning, private comparisons, separate improved scraper, 39 synthetic tests | 2,988 eligible saved records → 1,363 master → 1,361 final; the scraper itself was not rerun |
| `bertopic_pipeline/` | Recovered chunking and embedding aggregation, model settings, saved output audit | 29 saved-result checks; eight topics and 7-seed score verification; **no transformer re-encoding/refit** |
| `roberta_pipeline/` | 480-token and probability-aggregation logic, saved score audit | 41 saved-result checks; **original chunk prediction files not recovered** |
| `phase3_results_pipeline/` | Association tests, tables, sensitivity checks | 74 saved-result checks, including original 20,000 fixed-margin shuffles |
| `figure_pipeline/` | Recovered plotting code and synthetic figure tests | Researcher-run exact RGB pixel reproduction of four PNGs, 12 valid exports; platform-dependent |
| `tools/run_all_local.py` | One-command audit runner | Tests, static privacy preflights, four historical saved-data audits; optional separate figure rendering |
| `tools/verify_release_manifest.py` | Detect later changes to this code-only archive | SHA-256 integrity of all files at packaging time; not historical data provenance |
| `docs/FINAL_LOCAL_REVIEW_STATUS.md` | Evidence matrix, limitations and go/no-go items | For final human manuscript/privacy review |

## One-pass local verification

Unzip this release candidate somewhere under `project #` in JupyterLab. From this `reproducibility` directory, install missing dependencies only if needed (the requirements are a recommended review environment, **not** historical pinned versions):

```bash
python -m pip install -r requirements-final-local.txt
```

Run full tests and historical saved-data audits **without regenerating figures**:

```bash
python tools/run_all_local.py --root /home/jovyan/Looksmaxxing_scraper
```

To additionally render all four figures into a new isolated directory and compare historical PNGs:

```bash
python tools/run_all_local.py --root /home/jovyan/Looksmaxxing_scraper --include-figures
```

No scraper, BERTopic model, or transformer is run. `--include-figures` writes new PNG/PDF/SVG outputs and an aggregate report under `project #`; original files are untouched. Note: pixel identity may differ if the rendering environment changes. Do not equate script success with 100% pixel identity; inspect the reported `pixel-identical` entries.

The source SHA-256 manifest is verified by the runner to detect any unintended source changes after packaging. This manifest describes **the local candidate only**; it does not authenticate June 2026 collection timestamps.

## Evidence established in researcher-run JupyterLab audits

- 16 saved input CSV files, 2,988 eligible records, 1,363 unique canonical threads, then two exclusions leaving 1,361 analysis threads. Saved master rows/columns/values and source summary matched under defined comparison tolerances.
- Final corpus SHA-256 `62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6` matched the adopted BERTopic source manifest.
- BERTopic: 6,450 saved chunks; full-thread embeddings 1,361×384, normalized; eight topics and 285 outliers; within-method seven-seed ARI/AMI comparisons recomputed.
- RoBERTa: 1,361 thread-level probability rows; 542 negative, 668 neutral, 151 positive. Thread-level joins and aggregate emotion/sentiment tables recomputed.
- Phase 3: χ²(14, N=1,076)=61.185847; Cramér's V=0.168618; original 20,000-permutation p=0.0000499975 reproduced; 13 aggregate source tables checked.
- Figures 1–4: all 12 PNG/PDF/SVG exports valid, and each regenerated PNG was pixel-identical in the researcher's local environment on 11 December 2026.

## Non-negotiable scientific limits

1. Replaying saved datasets is not a fresh RoBERTa inference pass or BERTopic model training. The historical per-chunk RoBERTa prediction table is not verified; mean chunk aggregation is supported by notebook code, not re-executed against original per-chunk logits.
2. The annotation sample is not evidence that human validation was completed. Do not report human–model agreement without real annotation records.
3. The last two administrative exclusions were inferred from the final table for reconstruction; not independently adjudicated.
4. A subset of earlier compiled files were inputs to the master, so the upstream reconstruction is not an independent scrape.
5. The collection/ethics chronology must be documented honestly. Programmatic replay does not establish approval dates.
6. The improved `prospective_scraper/` code differs from historical scraper versions; do not describe it as the original executed scraper.
7. Static privacy preflights are not a guarantee of no confidential information. Human file-by-file review remains necessary before public release.

**GitHub integration is intentionally deferred** until the manual scientific, dependency, and privacy review is complete. Existing public preprocessing files need reconciliation to avoid accidental overwrites.
