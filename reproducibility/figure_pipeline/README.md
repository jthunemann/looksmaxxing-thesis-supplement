# Figure generation from saved aggregate data

This module reproduces the four historical figures using the plotting logic recovered from `BERTmaxxing_Phase3_Eight_Topic_Results_v2.ipynb` (cells 12, 16, 20, 22). The script is copied unchanged from the standalone figure-replay module that the researcher ran successfully in JupyterLab on 11 December 2026.

## Run (original JupyterLab environment)

```bash
python figure_pipeline/replay_figures.py --root /home/jovyan/Looksmaxxing_scraper
```

The script reads **three aggregate tables** from the adopted Phase 3 results directory, regenerates Figures 1–4 in PNG/PDF/SVG in a new directory under `project #`, compares the historical and regenerated PNGs, and writes an aggregate-only JSON report. It does not modify any original figure, thread data, or model output. It does write twelve newly generated figure exports and one report to an isolated local directory. These output files are not included in this package.

**Researcher-reported historical check:** all four regenerated PNGs matched the saved originals exactly in dimensions and RGB pixels, with mean absolute RGB difference 0.0; 12 generated exports passed basic signature checks. This is stronger than numerical-source verification, but no cross-machine pixel identity is guaranteed: font versions, rendering backend and dependencies may differ. PDF/SVG were format-validated, not byte-compared. Manual visual review remains necessary before thesis replacement.

The test in `tests/test_figure_replay.py` uses entirely fictional aggregate tables; it validates code paths and file exports, not the historical thesis figures.
