import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analysis import historical_aggregation as h

class SimpleTokenizer:
    def encode(self,text,**kwargs): return list(text.encode('ascii'))
    def decode(self,token_ids,**kwargs): return bytes(token_ids).decode('ascii')

class HistoricalAggregationTests(unittest.TestCase):
    def test_sentiment_probabilities_normalized(self):
        p=h.softmax_probabilities([[1,2,0],[2,1,-1]])
        np.testing.assert_allclose(p.sum(axis=1),[1,1])
    def test_sigmoid_zero_half(self):
        np.testing.assert_allclose(h.sigmoid_probabilities(np.zeros((2,11))),.5)
    def test_average_probabilities_not_logits(self):
        x=np.array([[4,0,0],[0,0,1.0]])
        expected=h.softmax_probabilities(x).mean(axis=0)
        np.testing.assert_allclose(list(h.summarize_sentiment_chunk_logits(x)['probabilities'].values()), expected)
        self.assertFalse(np.allclose(expected,h.softmax_probabilities(x.mean(axis=0,keepdims=True))[0]))
    def test_label_argmax(self):
        r=h.summarize_sentiment_chunk_logits([[1,2,0]])
        self.assertEqual(r['label'],'neutral')
    def test_multi_label(self):
        logits=np.zeros((3,11));logits[:,4]=4
        r=h.summarize_emotion_chunk_logits(logits)
        self.assertEqual((r['dominant'],r['n_chunks']),('joy',3))
    def test_chunking(self):
        x='x'*961
        c=h.chunk_text_by_tokens(x,SimpleTokenizer())
        self.assertEqual(list(map(len,c)),[480,480,1])
    def test_empty_text(self):
        self.assertEqual(h.chunk_text_by_tokens('',SimpleTokenizer()),[''])
    def test_bad_probs(self):
        with self.assertRaises(ValueError):h.mean_chunk_probabilities([[1.1,0,0]],3)
    def test_empty_chunks_fail(self):
        with self.assertRaises(ValueError):h.mean_chunk_probabilities(np.empty((0,3)),3)
    def test_sentiment_model_definition(self):
        self.assertIn('cardiffnlp/',h.MODEL_IDS['sentiment'])

if __name__=='__main__':unittest.main()
