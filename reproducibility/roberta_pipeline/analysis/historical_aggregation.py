"""Reconstructed historical RoBERTa probability aggregation.

These pure helpers follow the saved historical notebook code; they do not prove
which model weights/tokenizer versions were executed in 2026. No downloads.
For historical RoBERTa inference the code used 480 content tokens per span,
then softmax (3 sentiment logits) or sigmoid (11 emotion logits), followed by
an unweighted arithmetic mean of per-chunk probabilities, not mean logits.
"""
from __future__ import annotations
import numpy as np

SENTIMENT = ('negative','neutral','positive')
EMOTIONS = ('anger','anticipation','disgust','fear','joy','love','optimism',
            'pessimism','sadness','surprise','trust')
MODEL_IDS = {
    'sentiment':'cardiffnlp/twitter-roberta-base-sentiment-latest',
    'emotion':'cardiffnlp/twitter-roberta-base-emotion-multilabel-latest',
}
CHUNK_CONTENT_TOKENS = 480
MODEL_MAX_LENGTH = 512

def chunk_text_by_tokens(text, tokenizer, max_tokens=CHUNK_CONTENT_TOKENS):
    """Historical encode/slice/decode variant from the recovered notebook.

    This cannot replace the original tokenizer; provide the corresponding one.
    A later notebook also contains an overflow-tokenization variant; the
    exact historical run variant is not authenticated by saved thread scores.
    """
    if max_tokens < 1:
        raise ValueError('max_tokens must be positive')
    token_ids = tokenizer.encode(str(text), add_special_tokens=False, truncation=False)
    chunks = [tokenizer.decode(token_ids[start:start+max_tokens],
                               skip_special_tokens=True,
                               clean_up_tokenization_spaces=True)
              for start in range(0,len(token_ids),max_tokens)]
    return chunks or ['']

def softmax_probabilities(logits):
    x=np.asarray(logits,dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != len(SENTIMENT) or not np.isfinite(x).all():
        raise ValueError('sentiment logits must be a finite 2D array, three classes')
    x=x-x.max(axis=1,keepdims=True)
    y=np.exp(x)
    return y/y.sum(axis=1,keepdims=True)

def sigmoid_probabilities(logits):
    x=np.asarray(logits,dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != len(EMOTIONS) or not np.isfinite(x).all():
        raise ValueError('emotion logits must be a finite 2D array, eleven labels')
    # Numerically stable sigmoid.
    return np.where(x>=0, 1/(1+np.exp(-np.abs(x))),
                    np.exp(-np.abs(x))/(1+np.exp(-np.abs(x))))

def mean_chunk_probabilities(probabilities, expected_dimensions):
    arr=np.asarray(probabilities,dtype=np.float64)
    if arr.ndim!=2 or len(arr)==0 or arr.shape[1]!=expected_dimensions:
        raise ValueError('nonempty 2D chunk probability matrix required')
    if not (np.isfinite(arr).all() and (arr>=0).all() and (arr<=1).all()):
        raise ValueError('probabilities outside the unit interval or nonfinite')
    return arr.mean(axis=0)

def summarize_sentiment_chunk_logits(logits):
    scores=mean_chunk_probabilities(softmax_probabilities(logits),len(SENTIMENT))
    winner=int(scores.argmax())
    return {'label':SENTIMENT[winner], 'score':float(scores[winner]),
            'n_chunks':len(logits), 'probabilities':dict(zip(SENTIMENT,scores.tolist()))}

def summarize_emotion_chunk_logits(logits):
    scores=mean_chunk_probabilities(sigmoid_probabilities(logits),len(EMOTIONS))
    winner=int(scores.argmax())
    return {'dominant':EMOTIONS[winner], 'score':float(scores[winner]),
            'n_chunks':len(logits),'probabilities':dict(zip(EMOTIONS,scores.tolist()))}
