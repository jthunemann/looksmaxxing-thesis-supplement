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
