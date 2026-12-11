# Phase 3: statistical tests, tables and saved-figure audits

**Status: local staging, historical aggregate results independently verified.**

- `analysis/historical_statistics.py`: chi-square, Cramer's V, expected
  cells, adjusted standardized residuals and fixed-margin permutation.
- `tools/audit_saved_results.py`: preserved original 74-check read-only audit
  with only configurable project-root path added. It recomputes 13 aggregate
  source tables, associations, historic-versus-new assignment metrics and
  confirms exported Figure 1–4 assets exist and have basic file signatures.
- `tests/`: synthetic unit tests; do not use original research text.

**Verified locally by researcher:** 74 passed, 0 failures, 4 explicitly not
verified. Fixed-margin permutation used 20,000 draws and seed 20261114;
reproduced p≈0.0000499975 (zero exceedances).

**Not established:** pixel-identical Figure 1–4 regeneration, schematic
figure visual review, independent appropriateness of topic labels,
actual completion of manual model validation, collection ethics chronology,
transformation from original text to embeddings or transformer logits.
The saved figures remain privately accessible; no original figure files
are bundled in this staging archive.

**Later local update:** The complementary `../figure_pipeline/replay_figures.py` was separately run against the adopted Phase 3 tables in JupyterLab, producing four pixel-identical PNGs. This original 74-check audit did not itself render figures; the separate replay did.
