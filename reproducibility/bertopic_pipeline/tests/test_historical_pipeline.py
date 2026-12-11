import unittest
import re
import numpy as np
from sklearn.preprocessing import normalize
from analysis.historical_embeddings import make_chunks,aggregate_chunk_embeddings
from analysis.historical_models import similarity,pairwise_seed_scores
from analysis.historical_config import (MODEL,MODEL_MAX_TOKENS,CONTENT_TOKENS_PER_CHUNK,
    N_DOCUMENTS,N_CHUNKS,N_SPLIT_THREADS,EMBEDDING_DIM,SEEDS,TOPIC_COUNTS)

class FakeFastTokenizer:
    is_fast=True
    def __call__(self,text,add_special_tokens=False,truncation=False,return_offsets_mapping=False):
        m=list(re.finditer(r'\S+',text))
        return {'input_ids':list(range(len(m))),
                'offset_mapping':[(x.start(),x.end()) for x in m]}
    def num_special_tokens_to_add(self,pair=False):return 2
    def encode(self,text,add_special_tokens=True,truncation=False):
        return list(range(len(re.findall(r'\S+',text))+(2 if add_special_tokens else 0)))

class TestConfig(unittest.TestCase):
    def test_recorded_config(self):
        self.assertEqual(MODEL,'all-MiniLM-L12-v2')
        self.assertEqual((MODEL_MAX_TOKENS,CONTENT_TOKENS_PER_CHUNK),(128,112))
        self.assertEqual((N_DOCUMENTS,N_CHUNKS,N_SPLIT_THREADS,EMBEDDING_DIM),(1361,6450,943,384))
        self.assertEqual(sum(TOPIC_COUNTS.values()),N_DOCUMENTS)
        self.assertEqual(len(SEEDS),7)

class TestChunking(unittest.TestCase):
    def setUp(self):self.tok=FakeFastTokenizer()
    def test_short_thread_preserved(self):
        x=make_chunks([' hello   there  '],self.tok,model_limit=32,content_tokens_per_chunk=16)
        self.assertEqual(x.texts,[' hello   there  ']);self.assertEqual(x.weights.tolist(),[2]);self.assertEqual(x.original_token_lengths.tolist(),[4])
    def test_long_thread_covered_without_loss(self):
        doc=' '.join(f'word{i}' for i in range(40))
        x=make_chunks([doc],self.tok,model_limit=32,content_tokens_per_chunk=16)
        self.assertEqual(x.chunks_per_thread.tolist(),[3]);self.assertEqual(x.weights.tolist(),[16,16,8])
        self.assertEqual(x.original_token_lengths.tolist(),[42]);self.assertEqual(x.max_actual_chunk_length,18)
    def test_multiple_threads_index_alignment(self):
        docs=['one two',' '.join('w'+str(i) for i in range(40))]
        x=make_chunks(docs,self.tok,model_limit=32,content_tokens_per_chunk=16)
        self.assertEqual(x.thread_indices.tolist(),[0,1,1,1]);self.assertEqual(x.chunks_per_thread.tolist(),[1,3])
    def test_empty_thread_fails(self):
        with self.assertRaises(ValueError):make_chunks([' '],self.tok,model_limit=32,content_tokens_per_chunk=16)
    def test_slow_tokenizer_fails(self):
        self.tok.is_fast=False
        with self.assertRaises(ValueError):make_chunks(['hello'],self.tok)

class TestWeightedVectors(unittest.TestCase):
    def test_weighted_average_and_l2_norm(self):
        x=np.array([[1.,0.],[0.,1.],[1.,0.]],dtype=np.float32)
        r=aggregate_chunk_embeddings(x,[0,0,1],[1,3,2],2)
        self.assertEqual(r.shape,(2,2))
        np.testing.assert_allclose(r[0],np.array([1.,3.])/np.sqrt(10),atol=1e-6)
        np.testing.assert_allclose(r[1],np.array([1.,0.]),atol=1e-6)
        self.assertEqual(r.dtype,np.float32)
    def test_missing_thread_fails(self):
        with self.assertRaises(ValueError):aggregate_chunk_embeddings([[1.,0.]],[0],[1],2)
    def test_negative_weight_fails(self):
        with self.assertRaises(ValueError):aggregate_chunk_embeddings([[1.,0.]],[0],[-1],1)
    def test_rejects_nonfinite_vector(self):
        with self.assertRaises(ValueError):aggregate_chunk_embeddings([[float('nan'),0.]],[0],[1],1)

class TestStability(unittest.TestCase):
    def test_topic_id_permutation_is_same_partition(self):
        a=[-1,-1,0,0,1,1];b=[99,99,-1,-1,13,13]
        ari,ami=similarity(a,b)
        self.assertAlmostEqual(ari,1);self.assertAlmostEqual(ami,1)
    def test_pair_count_and_values(self):
        x={s:{'old':[0,0,1,1,2,2],'full':[0,0,1,1,2,2]} for s in (7,21,42)}
        r=pairwise_seed_scores(x,(7,21,42))
        self.assertEqual(len(r),6);self.assertTrue(all(abs(v['ARI']-1)<1e-10 for v in r))
    def test_changed_partition_detected(self):
        ari,ami=similarity([0,0,1,1],[0,1,0,1])
        self.assertLess(ari,1);self.assertLess(ami,1)

if __name__=='__main__':unittest.main()
