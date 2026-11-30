# BERTmaxxing — eight-topic supplementary analysis

This folder is a publication candidate for the GitHub Pages supplement of a 2026 University of Twente MSc thesis. The adopted analysis has eight topics (N = 1,076 assigned of 1,361 total).

## Contents
- `index.html`: homepage with interactive supplementary figures S1–S5 and a link to the glossary.
- `glossary.html`: supplementary glossary G1, with 25 selected specialist terms from Table 1 and ambiguity warnings.
- `figures/`: Plotly-based HTML visualisations. They use the Plotly CDN at runtime.
- `tables/`: aggregate topic, sentiment, emotion and inferential outputs plus `glossary_selected_terms.csv` and `top_term_coverage_audit.csv`.
- `stability/`: seven-seed exploratory cluster stability results.
- `methodology/`: public, identifying-free modelling settings.

## Provenance and caveats
The aggregate tables come from final Phase 3 results and adopted full-thread/stability archive outputs. The former 14-topic outputs are superseded. No individual thread IDs, texts, URLs, representative documents or embeddings are provided. The archived original notebooks are not reconstructed here.

The topic terms are ranked, but original c-TF-IDF weights were not recovered. Similarity maps and topic-level mean sentiment probabilities are not reproduced. ARI and AMI assess stability, not topic validity.

## Publication checklist
- Check ethics and access restrictions prior to publication.
- Compare downloaded aggregate CSVs to the thesis figures.
- Test live Plotly visualisations and download links after GitHub Pages deploys.
- Preserve the earlier repository commit/branch before replacing the website.
- Audit historical scraper and analysis code before any public code release.

## Supplementary glossary (G1)

The glossary gives selective, reader-friendly explanations of exactly 25 of the original 64 ranked Table 1 terms. It is not a word-frequency table or a validation of how each term was used in all threads. The 64-term coverage audit makes omissions transparent. Context-dependent terms (notably `ed`, `medium`, `class`, `curls`, and `matrix`) should be checked against anonymised local excerpts if a more definitive explanation is needed. No forum thread URLs or direct quotations are published.
