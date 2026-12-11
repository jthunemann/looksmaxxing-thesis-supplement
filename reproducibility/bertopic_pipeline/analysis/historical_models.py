"""Original BERTopic and cluster-only model configurations; no automatic fitting."""
import numpy as np
from .historical_config import UMAP_PARAMS,HDBSCAN_PARAMS,VECTORIZER_PARAMS


def build_bertopic(seed=42, verbose=True):
    """Full BERTopic refit only when explicitly called; may be expensive.

    The original model receives *precomputed* full-thread embeddings;
    it does not encode documents internally. Fit with .fit_transform(docs,
    embeddings=vectors) explicitly, not during package verification.
    """
    from bertopic import BERTopic
    from umap import UMAP
    from hdbscan import HDBSCAN
    from sklearn.feature_extraction.text import CountVectorizer
    return BERTopic(
        embedding_model=None,
        umap_model=UMAP(**UMAP_PARAMS,random_state=int(seed)),
        hdbscan_model=HDBSCAN(**HDBSCAN_PARAMS),
        vectorizer_model=CountVectorizer(**VECTORIZER_PARAMS),
        calculate_probabilities=True,
        verbose=verbose,
    )


def cluster_only(vectors, seed):
    """Exact order in seven-seed study: UMAP.fit, UMAP.transform, HDBSCAN.fit_predict.

    Keyword generation/BERTopic.fit_transform were *not* used in seed tests.
    Requires optional UMAP/HDBSCAN packages; run only on approved data.
    """
    from umap import UMAP
    from hdbscan import HDBSCAN
    reducer=UMAP(**UMAP_PARAMS,random_state=int(seed))
    reducer.fit(vectors)
    projected=reducer.transform(vectors)
    clusterer=HDBSCAN(**HDBSCAN_PARAMS)
    return np.asarray(clusterer.fit_predict(projected),dtype=np.int32)


def similarity(labels_a,labels_b):
    from sklearn.metrics import adjusted_rand_score, adjusted_mutual_info_score
    return (float(adjusted_rand_score(labels_a,labels_b)),
            float(adjusted_mutual_info_score(labels_a,labels_b)))


def pairwise_seed_scores(labels_by_seed, seeds):
    """Across-seed pairs for the old and full embedding methods.

    labels_by_seed={seed:{'old':1d_array, 'full':1d_array}}; returns aggregate
    dictionaries, never individual topic assignments.
    """
    from itertools import combinations
    results=[]
    for method in ('old','full'):
        for a,b in combinations(seeds,2):
            ari,ami=similarity(labels_by_seed[a][method],labels_by_seed[b][method])
            results.append({'method':method,'seed_a':int(a),'seed_b':int(b),
                            'ARI':ari,'AMI':ami})
    return results
