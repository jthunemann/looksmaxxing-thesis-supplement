"""Recorded parameters of the adopted November 2026 BERTmaxxing run.

Source: original full-thread sensitivity and paired-seed notebooks plus
November 3 analysis_manifest.json/settings_and_sources.json.
Historical implementation settings, not best-practice recommendations.
"""
MODEL = "all-MiniLM-L12-v2"
MODEL_MAX_TOKENS = 128
CONTENT_TOKENS_PER_CHUNK = 112
N_DOCUMENTS = 1361
N_CHUNKS = 6450
N_SPLIT_THREADS = 943
EMBEDDING_DIM = 384
SEEDS = (7, 21, 42, 73, 101, 123, 2026)
ADOPTED_SEED = 42
TOPIC_COUNTS = {-1:285, 0:284, 1:215, 2:159, 3:122,
                4:105, 5:100, 6:52, 7:39}
CORPUS_SHA256 = "62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6"
UMAP_PARAMS = {"n_neighbors":15, "n_components":5,
               "min_dist":0.0, "metric":"cosine"}
HDBSCAN_PARAMS = {"min_cluster_size":35, "min_samples":2,
                  "metric":"euclidean", "cluster_selection_method":"eom",
                  "prediction_data":True}
VECTORIZER_PARAMS = {"stop_words":"english", "ngram_range":(1,2),
                     "min_df":5, "max_df":0.8}
HISTORICAL_ENVIRONMENT = {
    "sentence-transformers":"3.0.1", "transformers":"4.41.2",
    "bertopic":"0.17.4", "umap-learn":"0.5.12",
    "hdbscan":"0.8.44", "scikit-learn":"1.7.2",
    "numpy":"1.26.4", "pandas":"2.3.3", "torch":"2.3.1+cu118",
}
