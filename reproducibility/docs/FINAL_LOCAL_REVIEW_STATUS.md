# Final local release-candidate review — BERTmaxxing

Date: 11 December 2026 (researcher-run JupyterLab verifications).

**Status: local verification passed on saved outputs; human public-release review outstanding.**

## Evidence and bounds

| Component | Evidence from researcher-provided aggregate output | What it does *not* prove |
| --- | --- | --- |
| Historical collection/compilation | 16 selected CSV snapshots; 2,988 eligible rows → 1,363 canonical URLs; saved master and summary comparisons passed | Authentic historical mtime, original live forum capture, completeness of webpage extraction |
| Preparation/exclusion | 1,363 → 1,361; every compared value reproduced; final SHA-256 equals BERTopic input | Independent decision-making for two administrative exclusions |
| BERTopic | 29 checks, 6,450 saved chunks, 1,361×384 saved embeddings, eight topics/285 outliers, 42 pair scores and seven cross-method comparisons recalculated | Re-encoding from raw text; fresh UMAP/HDBSCAN/BERTopic fit; semantic validity of topic labels |
| RoBERTa | 41 checks, 1,361 saved threads, all 14 probability columns, 542/668/151 sentiment, 11 emotion means, joins to Phase 2 and Phase 3 | Original per-chunk prediction source; fresh inference; human-model agreement |
| Statistical results | 74 saved-results checks; chi-square p, Cramér V, expected/residual cells, 20,000 fixed-margin draws, 13 aggregate CSVs | Broader causal interpretations or accuracy of emotion labels |
| Figure replay | Researcher ran separate plotting script; 4 PNGs pixel-identical to saved originals; 12 PNG/PDF/SVG exports valid | Cross-platform pixel identity; byte-identical PDFs/SVGs; independent semantic review |
| Whole staging | 39+13+10+8 = 70 synthetic tests passed and four historical saved-data audits completed | Absence of confidential material (requires file review); full-model computation end to end |

## Priority release blockers / qualifications

**Human review required before GitHub merge:**

1. Inspect the complete staged text/code and all synthetic HTML fixtures for user-generated content, actual thread URLs and secrets. Static checks do not replace this.
2. Check the original collection period against actual research ethics approval and accurately describe any discrepancy. Avoid inventing retrospective approvals.
3. Ensure any wording about manual validation does not imply completion of annotations or interrater agreement without source evidence.
4. Clearly mark prospective scraper code as distinct from the original historical collector.
5. Compare public repository contents to this candidate before merging, so prior published preprocessing is preserved and any updated files are reviewed deliberately.
6. Confirm the 21-file private SHA-256 manifest is secured outside GitHub; if not, create it locally with `tools/create_private_manifest.py`.

**Scientific limits permitted with clear disclosure, not necessarily publication blockers:**

- No historical 480-token per-chunk RoBERTa logits/probabilities to independently replay the original averages.
- No fresh transformer embedding computation, BERTopic refit, or live re-scrape in this recovery phase.
- Exact figure rerendering depends on software and font versions.

## Next actions

1. Execute `tools/run_all_local.py --root ... --include-figures` from this package in the original JupyterLab environment.
2. Share only aggregate pass/fail printout and whether pixel identity held; never share thread-level CSVs or any raw text.
3. Complete the privacy and ethics documentation checklist, then prepare a single GitHub PR with an explicit file diff. GitHub integration is intentionally **deferred** until then.

## Integration detail recovered during pre-publication check

The previous `.gitignore` pattern `private_*/` concealed the historical `private_checks/` source-code directory. This candidate adds a narrow `!private_checks/` exception (data formats remain ignored) to prevent the four read-only audit scripts from silently being omitted during a future staged commit. Confirm all four scripts appear in `git status --short` at final PR time.
