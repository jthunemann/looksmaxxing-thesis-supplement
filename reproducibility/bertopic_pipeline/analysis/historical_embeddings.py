"""Pure-functions reconstruction of original full-thread embedding code.

The original notebook's effective 128-token model input uses 112-content-token
non-overlapping windows for threads over the limit. Short threads stay intact.
No models are downloaded or loaded by importing this file.

Important: tokenizer offsets are required and boundary tokenization is checked;
the content-token count used for weighting may differ from re-tokenized chunk
length after a boundary correction (as in the saved implementation).
"""
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Chunks:
    texts: list[str]
    thread_indices: np.ndarray
    weights: np.ndarray
    chunks_per_thread: np.ndarray
    original_token_lengths: np.ndarray
    max_actual_chunk_length: int


def make_chunks(documents, tokenizer, model_limit=128, content_tokens_per_chunk=112):
    if model_limit < 32 or content_tokens_per_chunk < 1:
        raise ValueError("Invalid model chunk-size configuration")
    if not getattr(tokenizer, 'is_fast', False):
        raise ValueError("Original method requires a fast tokenizer with offset mappings")
    chunk_texts=[]; thread_indices=[]; weights=[]; counts=[]; lengths=[]
    for thread_idx, text in enumerate(documents):
        tokenized=tokenizer(text, add_special_tokens=False,
                            truncation=False, return_offsets_mapping=True)
        offsets=tokenized['offset_mapping']
        content_length=len(tokenized['input_ids'])
        lengths.append(content_length + tokenizer.num_special_tokens_to_add(pair=False))
        if not offsets:
            raise ValueError(f"Empty token sequence at positional index {thread_idx}")
        if lengths[-1] <= model_limit:
            pieces=[(text,max(content_length,1))]
        else:
            pieces=[]
            start_idx=0
            while start_idx < content_length:
                end_idx=min(start_idx+content_tokens_per_chunk,content_length)
                start_char=0 if start_idx == 0 else offsets[start_idx][0]
                end_char=len(text) if end_idx==content_length else offsets[end_idx][0]
                piece=text[start_char:end_char]
                actual_len=len(tokenizer.encode(piece,add_special_tokens=True,truncation=False))
                while actual_len > model_limit and end_idx > start_idx+1:
                    end_idx-=1
                    end_char=len(text) if end_idx==content_length else offsets[end_idx][0]
                    piece=text[start_char:end_char]
                    actual_len=len(tokenizer.encode(piece,add_special_tokens=True,truncation=False))
                if actual_len > model_limit or not piece.strip():
                    raise ValueError(f"Cannot fit non-empty chunk at positional index {thread_idx}")
                pieces.append((piece,end_idx-start_idx))
                start_idx=end_idx
            if sum(w for _,w in pieces)!=content_length:
                raise AssertionError('Chunk token coverage mismatch')
        counts.append(len(pieces))
        for piece,weight in pieces:
            chunk_texts.append(piece)
            thread_indices.append(thread_idx)
            weights.append(weight)
    arr_indices=np.asarray(thread_indices,dtype=np.int32)
    arr_weights=np.asarray(weights,dtype=np.float32)
    arr_counts=np.asarray(counts,dtype=np.int32)
    arr_lengths=np.asarray(lengths,dtype=np.int32)
    if not np.all(arr_weights>0) or sum(arr_counts)!=len(chunk_texts):
        raise AssertionError('Missing or invalid chunk weights')
    max_actual=max(len(tokenizer.encode(p,add_special_tokens=True,truncation=False)) for p in chunk_texts)
    if max_actual > model_limit:
        raise AssertionError('A piece exceeds the model limit')
    return Chunks(chunk_texts,arr_indices,arr_weights,arr_counts,arr_lengths,max_actual)


def aggregate_chunk_embeddings(embeddings, thread_indices, weights, n_threads):
    """Token-weight mean of *pre-normalised* chunk vectors, then thread L2 normalise.

    Historical notebook encoded with normalize_embeddings=True, then used
    float64 weighted aggregation and sklearn.preprocessing.normalize,
    finally casting to float32. This function mirrors those operations.
    """
    from sklearn.preprocessing import normalize
    embs=np.asarray(embeddings)
    idx=np.asarray(thread_indices,dtype=np.int32)
    w=np.asarray(weights,dtype=np.float32)
    if embs.ndim!=2 or len(embs)!=len(idx) or len(idx)!=len(w):
        raise ValueError('Chunk embedding/index/weight shape mismatch')
    if n_threads<1 or (idx<0).any() or (idx>=n_threads).any() or not np.isfinite(embs).all() or not np.isfinite(w).all() or (w<=0).any():
        raise ValueError('Invalid embeddings, indices, or weights')
    vectors=np.zeros((n_threads,embs.shape[1]),dtype=np.float64)
    total_weights=np.zeros(n_threads,dtype=np.float64)
    np.add.at(vectors,idx,embs*w[:,None])
    np.add.at(total_weights,idx,w)
    if not np.all(total_weights>0):
        raise ValueError('At least one thread has no chunks')
    vectors/=total_weights[:,None]
    result=normalize(vectors,norm='l2',axis=1).astype(np.float32)
    if not np.isfinite(result).all() or (np.linalg.norm(result,axis=1)==0).any():
        raise ValueError('Degenerate thread vector')
    return result


def encode_with_historical_model(chunk_texts, model_name='all-MiniLM-L12-v2', batch_size=16):
    """EXPLICIT MODEL EXECUTION: may download weights; never called by the audit.

    Set USE_TF=0 / USE_TORCH=1 / USE_FLAX=0 before importing transformer
    libraries (as in the historical notebook); call only with research approval.
    """
    import os
    os.environ['USE_TF']='0';os.environ['USE_TORCH']='1';os.environ['USE_FLAX']='0'
    from sentence_transformers import SentenceTransformer
    model=SentenceTransformer(model_name)
    vectors=model.encode(chunk_texts,show_progress_bar=True,batch_size=batch_size,
                         convert_to_numpy=True,normalize_embeddings=True)
    return np.asarray(vectors),model
