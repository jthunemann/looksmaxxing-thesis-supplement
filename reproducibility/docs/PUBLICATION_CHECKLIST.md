# Before publishing this package on GitHub

- [ ] Run synthetic tests and review fixture contents (no real posts).
- [ ] Run the two read-only private audits in JupyterLab; preserve results privately.
- [ ] Create the 21-file private SHA-256 manifest outside any synced Git repository.
- [ ] Review the current source for passwords, tokens, cookies, true thread URLs,
      original forum messages, individual IDs, hidden HTML metadata, and logs.
- [ ] Confirm only synthetic fixtures and executable/public source code are staged.
- [ ] Do not upload `.env`, private CSVs/JSONL files, notebook outputs, PDFs,
      original source-data snapshots, or the private provenance manifest.
- [ ] Clearly mark `prospective_scraper/` as a later code improvement, and
      do not claim that it collected the original research corpus.
- [ ] Do not claim the historical internet scrape or ethical approval dates were
      established solely by this software. Document any discrepancies honestly.
- [ ] Review and explain the historical source-file mtimes and duplicate policy.
- [ ] Confirm the release is consistent with the final Methods and supplement.
- [ ] Use a new feature branch or Pull Request, not an unreviewed overwrite of
      existing supplementary files or the GitHub Pages site.

**Privacy default:** If unsure whether a file contains user-generated
content, a direct thread link, or individual data, exclude it pending review.

## Final cross-pipeline review (uncompleted; check manually)
- [ ] Verify `figure_pipeline/` draws the figure content corresponding to the final manuscript; inspect generated visual files before replacing manuscript figures.
- [ ] Inspect each staged code file and fictional HTML fixture for personal data and actual scraped text/URLs. A passing static preflight is insufficient.
- [ ] Distinguish all saved-results verification from new transformer inference or fresh model fits in the online supplement and thesis.
- [ ] Resolve the documented collection/ethics chronology and excluded-record decision provenance using contemporaneous evidence, without backdating.
- [ ] Confirm the private 21-file SHA-256 manifest exists **outside** the public Git repository; never publish raw entries without review.
- [ ] Review overlapping files already on GitHub (preprocessing); make a PR showing the actual diff rather than overwriting whole repository.
- [ ] Ensure generated local figure directories, artifacts, notebook data, local logs, and Python caches are excluded.
- [ ] Decide whether research code requires any additional provenance footnote concerning unverified human annotation or historical RoBERTa chunk predictions.
