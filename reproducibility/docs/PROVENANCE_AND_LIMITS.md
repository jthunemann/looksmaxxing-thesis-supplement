# Historical lineage and verification boundaries

## Researcher's saved-file reproduction (11 December 2026)

| Stage | Saved file or role | Count | Evidence | Important limitation |
|---|---|---:|---|---|
| Historical input selection | 16 CSVs, 4 earlier compiled + 6 pilot + 6 incremental | 2,988 eligible records | User-run upstream audit passed exact saved masters and source-summary comparison | Does not recreate the actual network responses |
| Canonical URL deduplication | Master with URLs and source metadata | 1,363 unique threads | Saved master values and row order matched under the audit comparison (small numerical tolerance) | Sort uses source-file mtimes whose historical authenticity is not established |
| De-identification export | Master without direct URL columns | 1,363 threads | User-run exact comparison passed | Anonymised IDs remain restricted |
| Cleaning | analysis-ready table | 1,363 threads | User-run in-memory replay matched all saved values | Historical transformations are separate from newly designed cleanup |
| Administrative exclusion | final analysis-ready table | 1,361 threads | User-run exact comparison and final saved SHA-256 match | The identities of two excluded records were inferred from the final table for replay; exclusion reasons are not independently verified |
| Eight-topic BERTopic input | final filtered corpus | 1,361 threads | SHA-256 matches adopted model input manifest | Does not validate the subsequent BERTopic result itself |

Final saved input SHA-256:
`62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6`.

## Historical code provenance

- Historical source: `setup_and_run_scraper.ipynb`, especially cells 128–135
  (master compilation) and 146–151 with 197–204 (preparation and exclusions).
- The reconstructed `analysis/` modules implement these operations, but the
  original researchers did **not** execute these exact refactored modules at
  the time of collection.
- The original surviving `scraper_incremental.py` was byte-identical to the
  notebook snapshot (SHA-256 `66ec900ecf6169f505d25d645dc21592f046097ef9a71d58b1d944ef01a0a039`).
- Historical `scraper.py` notebook snapshot and surviving standalone file
  differed in only two top-level definitions. The substantive difference was
  `extract_message_texts_from_page`, while the pagination function changed
  documentation only. This does not prove which version produced every run.
- `prospective_scraper/` is a NEW reviewed implementation with different
  filtering/selector behaviour and must not be presented as the original
  code used to collect the thesis dataset.

## Implementation details which can affect exact reproduction

- Sixteen explicit filenames are read in the order documented by the historical
  notebook, not by scanning for every CSV in `data/processed/`.
- Query/fragment parameters and `/page-N/` suffixes are removed when canonicalising
  thread URLs; only the historical forum thread prefix remains eligible.
- The last available record is kept after sorting by parsed scraping timestamp,
  source-file modification time and source-file order. Ties may be sensitive to
  pandas sorting behaviour and preserved file metadata.
- Cleaned discussion fields have URL-like strings removed and whitespace
  normalised; the original processing did **not** apply the newer prospective
  scraper's safer text cleaning retroactively.
- The threshold of 200 characters was a diagnostic for manual inspection,
  **not** a universal automatic exclusion threshold.
- The two final exclusion identities are restricted and should remain private.

## Verification boundaries

- Two read-only user-run audits passed against the preserved private CSVs.
  The upstream audit treats small numeric float differences as equivalent;
  it is not a byte-for-byte reconstruction of every output file.
  The synthetic tests included here run against invented examples only.
- Exact outputs may differ when source CSV bytes, mtime metadata, Python/pandas
  versions, file ordering or CSV serialization behaviour change.
- The public software does not include participant accounts, text, images,
  URLs, anonymised thread-level data, cookies, credentials or embedding files.
- The ethics/collection chronology must be represented truthfully from
  contemporaneous records; prior supervisory conversations cannot justify
  fabricating retroactive approval dates or backdated observations.
- Manual interpretation of topic samples needs separately labelled review
  records if retrospectively reconstructed or newly repeated.

## Consolidated local modules (December 2026)

The final local candidate also includes `bertopic_pipeline/`, `roberta_pipeline/`,
`phase3_results_pipeline/`, and `figure_pipeline/`. These are *reconstructed*
modules and saved-output audits; they are not evidence of fresh transformer
inference, BERTopic retraining or historical online retrieval. The saved
figure-generating code was separately run by the researcher and produced four
pixel-identical PNGs in their environment. The original source may still
require independent visual review and manuscript cross-checking.

See `FINAL_LOCAL_REVIEW_STATUS.md` for the integrated evidence table and
remaining unverified components.
