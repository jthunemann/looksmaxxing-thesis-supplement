# Provenance, method and limits

## Historical evidence consulted

- `BERTmaxxing_full_thread_sensitivity_JupyterLab_128token_fixed.ipynb`
  (recorded notebook source code, model configuration, chunking, embedding
  aggregation and BERTopic fit).
- `BERTmaxxing_paired_seed_stability_REISSUED.ipynb`
  (paired input alignment, exact seed list, cluster-only procedure, 42 pairs).
- `analysis_manifest.json` of historical run
  `run_20261103_111630_544888`.
- `settings_and_sources.json` of seed study
  `run_20261103_141221_626560_02abb3`.
- Researcher-provided private offline audit output: **29 PASS / 0 failures**.

## Original adopted pipeline (not necessarily bitwise reproducible today)

1. Load and align the 1,361 saved `document` rows and historical baseline
   assignments (the latter were used for *comparison*, not adopted as topics).
2. Load SentenceTransformer `all-MiniLM-L12-v2`, effective max length 128.
   Split only documents exceeding the 128-token model limit; make sequential
   112-content-token windows using fast-tokenizer character offsets and an
   explicit retokenization check at boundaries. Short threads stay intact.
3. Embed all 6,450 chunks (`normalize_embeddings=True`, batch size 16), compute
   per-thread token-count weighted means and L2-normalise the 1,361 outputs to
   384-dimensional vectors (float32).
4. Fit BERTopic with *precomputed* embeddings, seed-42 UMAP
   (15 neighbours, 5 dims, cosine, min_dist=0), HDBSCAN
   (min_cluster_size=35, min_samples=2, Euclidean, eom, prediction_data=True),
   CountVectorizer (English stopwords, 1–2 grams, min_df=5, max_df=.8),
   `calculate_probabilities=True`.
5. Save eight assigned topic categories and -1 outliers. The saved distribution
   is 284/215/159/122/105/100/52/39 assigned, plus 285 outliers.
6. Seven-seed cluster-only study: seeds 7, 21, 42, 73, 101, 123, 2026.
   For each seed and each of two *saved embedding matrices*, run UMAP.fit,
   then UMAP.transform, then HDBSCAN.fit_predict. No BERTopic keywords are
   generated in this study. Compare partitions using label-invariant ARI/AMI.

The baseline 14-topic partition is discussed as an earlier model only. The
seed-42 partitions match with ARI 1.0 despite differing numerical cluster IDs.
The non-split baseline's recorded **23.804% token coverage** concerns potential
coverage using a 128-token limit without chunking; it does not imply 76.196%
of the final chunked corpus was discarded.

## Limits and scientific integrity

- The saved corpus and embedding files were **not** independently generated
  from raw web pages during this audit. No live collection was repeated.
- The 29 checks independently recalculated metrics from saved assignments,
  but did not re-encode tokens, refit BERTopic or rerun UMAP/HDBSCAN.
- Code was reconstructed from notebook *source*; tests here validate synthetic
  behaviour. Dependency, CPU/GPU and library versions can change new results.
- Topic IDs are arbitrary. A label-permutation-invariant metric is required
  to compare independently fitted clusters.
- Researcher-assigned topic labels and psychological interpretation are not
  independently validated by ARI, AMI, or topic frequency agreement.
- Early-June data provenance and later formal ethics approval must be
  documented with actual dates, independently of these reproducibility tests.
- The public script contains output path patterns and aggregate counts, but
  **no private corpus rows, direct forum links, or per-thread assignments**.

## Recorded software environment (manifest, not automatically installed)

Sentence-transformers 3.0.1; Transformers 4.41.2; BERTopic 0.17.4;
umap-learn 0.5.12; hdbscan 0.8.44; scikit-learn 1.7.2;
NumPy 1.26.4; pandas 2.3.3; torch 2.3.1+cu118.

These are historical versions; installation of the optional model stack
should be handled separately and only when a new fit is authorised.
