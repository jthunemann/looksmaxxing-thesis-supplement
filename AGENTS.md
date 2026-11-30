# Instructions for AI coding agents — BERTmaxxing supplement

This is the publicly accessible supplementary website for a University of Twente MSc thesis, *BERTmaxxing: Investigating Dominant Topics and Affective Patterns in Looksmaxxing Forum Discourse Through Transformer-Based Text Mining* (2026).

Read `docs/PROJECT_CONTEXT.md` before making changes to the website, tables, or figures.

## Scientific integrity rules

- The sole adopted primary BERTopic analysis identifies **eight topics**, Topic 0 through Topic 7, with **1,076 assigned threads** and **285 outliers** out of **1,361 threads**. Do not reintroduce the superseded fourteen-topic results into the main supplement.
- Never infer topic assignments, c-TF-IDF weights, topic similarities, emotion probabilities, ARI/AMI values or hypothesis-test results from topic names or appearance. Use the verified aggregate source files in the repository, and flag anything unavailable.
- The archived thread-level RoBERTa scores were unchanged when the BERTopic clustering was revised. However, topic-level RoBERTa aggregates must reflect the eight-topic assignments.
- Emotion values are model-derived signals in language, not measurements of forum participants' internal emotional states. Do not infer demographic or clinical outcomes.
- The global sentiment summary is 49.1% neutral, 39.8% negative, and 11.1% positive. The adopted topic-sentiment test is chi-square(14, N=1076)=61.19, p<.001, Cramér's V=.169. Do not use the erroneous historical summary value V=.046.
- The seven-seed stability assessment has median pairwise ARI=.590 and AMI=.745 over 21 pairs. These quantify agreement across runs, not substantive topic validity.
- Label topic interpretation as **researcher-led interpretation and labelling**, not independently validated topics. The 72 inspected threads are not a held-out accuracy test.

## Privacy and reproducibility rules

- Do not publish raw forum posts, verbatim excerpts, usernames, profile information, thread URLs, thread identifiers, individual topic assignments, original document embeddings, or private annotation data.
- Before adding an input/output file, review its columns and contents for identifying or searchable text. A filename or a CSV extension does not imply that it is safe to publish.
- Do not publish the historical scraper or model notebooks as working reproductions until they have been inspected and provenance-checked. Clearly label any newly reconstructed code.
- Keep the original repository revision recoverable in Git history or a backup branch. Use a feature branch and pull request for significant changes, with no force-pushes or history rewriting.

## Website maintenance rules

- The GitHub Pages website is served from `index.html` and `glossary.html`, with additional files in `figures/`, `tables/`, `stability/` and `methodology/`.
- Use *Supplementary Figure S1*, *S2*, etc. for web figures, distinct from Figures 1–4 in the submitted manuscript.
- Keep navigation, iframe paths and table downloads working. The HTML figures rely on Plotly CDN; test in a browser.
- Confirm every summary number against the corresponding aggregate CSV/JSON, do not silently modify scientific results.
- Preserve the public site's clear ethical and methodological limitations statements.
- Explain material edits in pull requests and note which claims remain unverified.

## Immediate work

See `docs/NEXT_TASK.md`. The eight-topic website and Glossary G1 are committed as extracted files in the repository root and subdirectories. Keep the glossary caveats and all links intact.
