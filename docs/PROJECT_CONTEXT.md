# BERTmaxxing — project context and analysis handoff

## Study and research question

MSc thesis, University of Twente, 2026: *BERTmaxxing: Investigating Dominant Topics and Affective Patterns in Looksmaxxing Forum Discourse Through Transformer-Based Text Mining*.

Research question: "How is looksmaxxing discussed in publicly accessible English-language forum threads, and what dominant topics and affective patterns characterize this discussion?"

Data: 1,361 publicly accessible English-language looksmaxxing forum threads. The analysis unit is the retrieved thread title, opening post and collected replies (at most ten pages per thread). Sample is observational and non-random. Corpus text and contributor identifiers are restricted and must not be published.

## Adopted BERTopic model

- Use only the eight-topic full-thread, chunk-averaged model as the primary analysis. The earlier fourteen-topic opening-focused model has been superseded.
- SentenceTransformer `all-MiniLM-L12-v2`; consecutive segments of up to 112 content tokens; normalized segment vectors, token-count-weighted mean, final L2 normalization; one 384-dimensional embedding per thread.
- UMAP: `n_neighbors=15`, `n_components=5`, `min_dist=0.0`, `metric='cosine'`, selected `random_state=42`.
- HDBSCAN: `min_cluster_size=35`, `min_samples=2`, `metric='euclidean'`, excess-of-mass cluster selection.
- c-TF-IDF topic representation uses aggregated retrieved thread text. Numeric term weights were not recovered from the supplied archives; do not invent them.
- Researcher-led topic labelling examined 9 threads per topic: 3 central, 3 random, 3 peripheral; 72 total. ChatGPT provided provisional naming suggestions, not independent topic validation.

### Topic counts

| ID | Researcher-assigned topic label | Assigned threads |
|---|---|---:|
| 0 | Pharmacological, topical, and appearance interventions | 284 |
| 1 | Attractiveness ratings, identity, and social hierarchies | 215 |
| 2 | Craniofacial structure and dental/facial modification | 159 |
| 3 | Dieting, calorie restriction, and nutrition | 122 |
| 4 | Hairstyling and grooming | 105 |
| 5 | Eyes and eye-area enhancement | 100 |
| 6 | Facial ratios and quantitative attractiveness assessment | 52 |
| 7 | Bonesmashing and proposed biological mechanisms | 39 |

Assigned = 1,076 of 1,361 (79.1%). Outliers (Topic -1) = 285 (20.9%).

## Sentiment and emotion methods

Two independent CardiffNLP RoBERTa classifiers, `twitter-roberta-base-sentiment-latest` and `twitter-roberta-base-emotion-multilabel-latest`, applied to up to 480-token chunks. Chunk probabilities averaged to thread-level outputs. Sentiment: negative/neutral/positive. Multi-label emotion scores: anger, anticipation, disgust, fear, joy, love, optimism, pessimism, sadness, surprise, trust.

Overall dominant thread-level sentiment labels: neutral 668 (49.1%), negative 542 (39.8%), positive 151 (11.1%). Topic 1: highest negative sentiment proportion (59.5%), high anger/disgust; Topic 4: highest relative positive sentiment (16.2%) and elevated optimism/joy. These are model outputs, not participant mental states.

Association: chi-square(14, N=1076)=61.185847, asymptotic p=7.26e-8, Cramér's V=.168618. One expected cell out of 24 <5 (minimum 4.24). Fixed-margin permutation, 20,000 draws: p=4.99975e-5. Exploratory adjusted standardised residuals not multiple-comparison-confirmed. A historical narrative summary mistakenly listed V=.046; it is incorrect.

## Seven-seed stability

UMAP seeds: 7, 21, 42, 73, 101, 123, 2026. Corresponding topic counts: 10, 12, 8, 10, 6, 9, 7. Across 21 unique seed pairs (outliers treated as a category): median ARI .590, median AMI .745; minimum ARI .400. Exploratory sensitivity only; not evidence that the selected topic structure is objectively correct. Original assignments have been compared and verified to match the seed-42 partition irrespective of topic label permutation.

## Provenance and restrictions

Verified numerical sources supplied by thesis author in November 2026:

- Final Phase 3 aggregate outputs (`BERTmaxxing_Phase3_outputs.zip`), plus an aggregate-only review package.
- Adopted full-thread BERTopic outputs (`bertopic_sensitivity_full_thread.zip`). Its original topic info contains verbatim `Representative_Docs` and must not be uploaded publicly.
- Paired seed stability (`bertopic_paired_seed_stability.zip`). The raw assignment files and embeddings must not be uploaded publicly.
- Verified, aggregate-only web release candidate: `BERTmaxxing_Supplement_Eight_Topic_Ready_To_Review.zip`.

The candidate site omits old similarity visualisations, numeric c-TF-IDF scores, and topic-level mean sentiment probabilities because verified corresponding source data were unavailable. Corpus-wide emotion correlations from the previous site remain *unverified*, so are not in the new main page.

Historical collection chronology versus approval date remains a separate provenance question. Do not infer collection dates from filenames and do not claim the issue resolved without original scraper logs.

## Repository layout after eight-topic update

- `index.html` — homepage and links to all supplement outputs.
- `README.md` — public overview and limitations.
- `figures/s1_topic_frequencies.html` through `s5_seed_stability.html` — five self-contained Plotly embedding pages, loading Plotly JS via CDN.
- `tables/` — aggregate, anonymisation-reviewed CSV and JSON summary/statistics files.
- `stability/` — 21 pairwise ARI/AMI comparisons, seven run counts and stability summary.
- `methodology/model_settings.json` — safe modeling settings.
- `AGENTS.md` — repository-scoped coding assistant rules (this file's sibling).
- `docs/PROJECT_CONTEXT.md` — this scientific handoff.
- `docs/NEXT_TASK.md` — next development request.

Do not commit the private corpus, archived raw model files, original notebook archives or exact thread-level data. Add reusable code only after a provenance/privacy audit.
