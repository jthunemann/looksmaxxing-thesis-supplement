# BERTmaxxing — adopted eight-topic BERTopic reproducibility

**Status: release candidate / offline saved-results verified; not a new model refit.**

This directory may be added to the existing GitHub repository at
`reproducibility/bertopic_pipeline/`. It does **not** contain the corpus, raw
forum text, thread/author identifiers, URLs, embeddings, topic assignments,
model weights, or the private notebooks with output cells.

## What was independently checked with the author's PRIVATE saved files

On 11 December 2026, the researcher ran a read-only one-pass audit in JupyterLab.
It reported **29 checks passed, 0 critical failures**. It checked the precise
saved corpus hash, eight-topic document assignments and topic-info counts,
chunking diagnostics (6,450 chunks, 943 split threads), L2-normalised
`(1361,384)` full-thread embeddings, and 7-seed clustering and ARI/AMI
summaries (all 42 within-method pairs). This is reported user-run evidence;
these private files are not included here.

The adopted topic distribution was `{-1:285, 0:284, 1:215, 2:159, 3:122,
4:105, 5:100, 6:52, 7:39}`. The final corpus source hash was
`62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6`.
The seed-42 cluster partitions match the adopted model despite permutations of
numeric topic identifiers (ARI=1.0); comparing raw topic numbers is invalid.
The seven-seed full-thread median pairwise ARI=0.590 and AMI=0.745.

## One command to run all checks locally

From this directory, with `numpy`, `pandas`, `scikit-learn` installed:

```bash
python tools/run_one_pass.py --root /home/jovyan/Looksmaxxing_scraper
```

This executes the synthetic `unittest` suite and a static privacy preflight,
then re-runs the original private 29-check audit on the saved outputs. It prints
aggregate results only. **It never fits a model, downloads weights, calls the
forum, or writes any dataset.**

For public use without private files:

```bash
python tools/run_one_pass.py --tests-only
```

To invoke the historical 29-check audit alone:

```bash
python tools/audit_saved_results.py --root /home/jovyan/Looksmaxxing_scraper
```

## Source code modules

- `analysis/historical_config.py` records exact parameters and historical
  package versions from the November 3 manifest.
- `analysis/historical_embeddings.py` implements the original fast-tokenizer
  chunking, chunk-normalisation, weighted mean and thread L2-normalisation.
- `analysis/historical_models.py` provides builders for the original
  **BERTopic.fit_transform(docs, embeddings=...)** model and the separate
  stability study's **UMAP.fit → UMAP.transform → HDBSCAN.fit_predict**.
  Neither is called by any audit or test. These are functions for an explicitly
  authorised *new* run, **not evidence that a fresh refit reproduces the past**.
- `tools/audit_saved_results.py` is the same one-pass audit the researcher
  executed on the private files, supplied as a public script but without data.
- `docs/PROVENANCE_AND_LIMITS.md` documents the key qualifications.

Do **not** confuse the old 14-topic first-window model with the adopted
full-thread eight-topic model. The first is retained only as a historical
comparison in the seven-seed study and audit.

## Public vs private verification

A public reader can run the synthetic tests and inspect code, but cannot
recreate the original research corpus or assigned topic labels without
restricted records. The author's reported saved-output audit establishes
internal consistency and source-file identity, not live-scrape provenance,
model determinism across systems, independent topic-label validation, or
ethical approval chronology.

## Integration / privacy

Copy **only this directory** into the existing repository. Keep the prior
preprocessing package intact. Run `python tools/run_one_pass.py --tests-only`
from this directory. Review every source file for private content before
merging; no automated privacy checker can guarantee full safety. No website
page or table needs to change at this stage.
