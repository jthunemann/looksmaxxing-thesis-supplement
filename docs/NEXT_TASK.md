# Current task — verify and review the eight-topic supplement including Glossary G1

The updated site is staged on the `update-eight-topic-supplement` branch. It replaces the prior fourteen-topic homepage, but the prior outputs remain recoverable in Git history. Do not merge to `main` without researcher review.

## Verification
1. Run `python3 tools/check_supplement.py` and investigate all failures.
2. Open `index.html` and `glossary.html` and ensure all five supplementary charts S1–S5 render on desktop and mobile. The Plotly charts load an external CDN.
3. Check all downloadable aggregate CSV and JSON files, including glossary G1's 25 entries and the 64-term coverage audit.
4. Confirm eight-topic counts (1,076 assigned, 285 outliers), full corpus (1,361), sentiment shares (49.1%, 39.8%, 11.1%), chi-square(14)=61.19, V=.169, and median ARI=.590, AMI=.745 across 21 comparisons.
5. Ensure no forum posts, verbatim excerpts, usernames, thread identifiers, direct forum links, or private embeddings are published.
6. Preserve caveats for ambiguous slang entries, especially `ed`, `class`, `medium`, `curls`, and `matrix`: do not imply their meanings were verified against original message context.
7. Clarify that the available ranked terms have no original numeric c-TF-IDF weights, and topic similarity figures have not been reconstructed.
8. Review the diff against `main` in a pull request before publication. Old figures and old tables should not remain linked from the new homepage.

## Future work (separate task)
Recover the original executed scraper and model notebooks, verify their provenance and privacy, then produce clearly documented reproducible analysis scripts. Do not publish unverified original notebooks.
