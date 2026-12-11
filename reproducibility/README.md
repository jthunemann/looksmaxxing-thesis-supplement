# BERTmaxxing — collection and preprocessing reproducibility

**Status: code-review candidate for a PUBLIC GitHub supplement, December 2026.**

This package reconstructs the historical **saved-data processing** of the
*BERTmaxxing* MSc thesis and separately contains an improved **prospective**
forum scraper. It contains NO original forum texts, source thread URLs,
individual thread IDs, model embeddings, cookies, credentials, or research CSVs.
The real data are **not included** and must not be added.

## What the researcher already verified privately

Two read-only JupyterLab checks on the historical saved files, reported by the
researcher on 11 December 2026, both **passed**:

1. **Compilation:** 16 historical source CSVs (four earlier compiled snapshots,
   six pilot exports, six incremental exports) → 2,988 eligible saved records →
   1,363 distinct canonical thread URLs, with **1,625 duplicate URL entries**
   removed. All source-table columns, row order and values agreed with the saved
   `MASTER_*` versions and summary under the audit's comparison rules (numeric
   fields compared with a small tolerance). This is a recreation from historical CSV snapshots, **not** from
   the live forum or independent network responses.
2. **Cleaning/filtering:** 1,363-thread master → 1,363 analysis-ready rows →
   1,361 retained rows after two administrative-thread exclusions. Every
   compared output value agreed with the saved historical files. The final
   file SHA-256 was
   `62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6`,
   matching the adopted eight-topic BERTopic input manifest. The test identified
   the excluded records from the saved final file, not from an independently
   verified original exclusion log.

The package tests can reproduce these *algorithms* on synthetic data. They
cannot establish the dataset history without the restricted inputs. The
private audit scripts are preserved as cross-checks; results above are from
**user-run local audits**, not independent execution against private CSVs here.

## Folder map

| Folder | What it contains |
|---|---|
| `analysis/historical_compilation.py` | Refactored historical URL canonicalisation, 16-file reading, sorting and deduplication. No output files written. |
| `analysis/historical_preprocessing.py` | Historical URL/whitespace text cleaning, `document` construction and explicit exclusions. |
| `private_checks/` | Read-only historical master and preprocessing audits plus a single entry point. Requires the author's restricted files. |
| `tools/create_private_manifest.py` | Local-only SHA-256 fingerprinting of 16 inputs and 5 saved outputs; refuses output paths within the repository. |
| `tools/synthetic_pipeline_demo.py` | Small, entirely fictional offline compilation→cleaning→exclusion demonstration. |
| `prospective_scraper/` | Improved code for possible future approved collection; **not the original executed scraper**. |
| `tests/` | Synthetic code tests and fictional HTML fixtures. |
| `docs/` | Provenance, privacy, and historical-versus-prospective distinctions. |

## How to run the public synthetic tests (no forum access)

From the extracted package's root directory:

```bash
python -m pip install -r requirements.txt
python -m pytest -q tests
python tools/check_public_release.py
python tools/synthetic_pipeline_demo.py
python tools/replay_synthetic_scraper.py
```

In a **Python notebook cell**, avoid bare Bash commands; use:

```python
import sys, subprocess
from pathlib import Path
package = Path('/home/jovyan/Looksmaxxing_scraper/project #/BERTmaxxing_Reproducibility_Preprocessing_GitHub_Ready')
for command in [
    [sys.executable, '-m', 'pytest', '-q', 'tests'],
    [sys.executable, 'tools/check_public_release.py'],
    [sys.executable, 'tools/synthetic_pipeline_demo.py'],
    [sys.executable, 'tools/replay_synthetic_scraper.py'],
]:
    subprocess.run(command, cwd=package, check=True)
```

Use the notebook's Python environment (`sys.executable`) to install missing
dependencies. None of these commands should contact the live forum.

## Private checks (run ONLY in the author's JupyterLab environment)

Once dependencies are installed:

```bash
python private_checks/run_all.py --root /home/jovyan/Looksmaxxing_scraper
```

The program runs the historical compilation and preprocessing audits without
writing to source files or printing source text, identifiers or links. It will
exit nonzero on any failed check. The original source files are never altered.

To freeze file identity in a **PRIVATE** SHA-256 manifest outside the research
project and outside the public GitHub repository, run:

```bash
python tools/create_private_manifest.py \
  --root /home/jovyan/Looksmaxxing_scraper \
  --output /home/jovyan/BERTmaxxing_PRIVATE_source_fingerprints.json
```

This writes 21 hashes (16 source CSVs plus five saved outputs), bytes and
**current filesystem mtimes**, which are NOT independently verified historical
collection timestamps. Do **not** upload or commit this private manifest unless
its contents have been reviewed for publication separately. Do not copy any
of the underlying CSV/JSONL files to this public code folder.

## Scope and limitations

- Original forum pages were **not** collected again; the extraction code is not
  thereby validated as capturing the correct historical pages.
- Four previously compiled files were input alongside raw scraper-export CSVs;
  the 16-file replay is **not** independent reconstruction from only six pilot
  and six incremental exports.
- The historical compilation kept the *last* record by scrape timestamp,
  file mtime, and source order. It did not necessarily choose the longest or
  most complete scrape of a thread.
- The two administrative-thread exclusion identifiers are not published;
  their historical rationale is not independently reproduced by this code.
- The collector's early-June executions and later ethics-review dates require
  accurate, separately documented provenance; no code or tests authorize
  retroactively changing collection dates.
- The RoBERTa, BERTopic, stability, and manuscript figure generation
  pipelines are **not included in this stage**. All-research reproducibility
  would require additional modules and the original restricted corpus.
- This is not a substitute for ethics review or permission to collect new data.

See `docs/PROVENANCE_AND_LIMITS.md`, `docs/HISTORICAL_SOURCE_HASHES.md`
and `docs/PUBLICATION_CHECKLIST.md` before release.
