import sys
from pathlib import Path
import unittest
import numpy as np
from scipy.stats import chi2_contingency
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analysis import historical_statistics as h

class StatsTests(unittest.TestCase):
    def setUp(self):
        self.obs=np.array([[11,8,2],[5,11,4],[12,3,7]],dtype=int)
    def test_chi2(self):
        q=h.association(self.obs)
        stat,p,df,expected=chi2_contingency(self.obs,correction=False)
        self.assertAlmostEqual(q['chi_square'],stat)
        self.assertAlmostEqual(q['asymptotic_p'],p)
        self.assertEqual(q['df'],df)
        np.testing.assert_allclose(q['expected'],expected)
    def test_v(self):
        q=h.association(self.obs)
        self.assertAlmostEqual(q['cramers_v'],np.sqrt(q['chi_square']/(self.obs.sum()*2)))
    def test_residuals_shape(self):
        self.assertEqual(h.association(self.obs)['adjusted_residuals'].shape,(3,3))
    def test_fixed_margin_deterministic(self):
        a=h.fixed_margin_permutation(self.obs,draws=150,seed=456)
        b=h.fixed_margin_permutation(self.obs,draws=150,seed=456)
        self.assertEqual(a,b)
    def test_fixed_margin_integer(self):
        res=h.fixed_margin_permutation(self.obs,draws=99,seed=12)
        self.assertGreaterEqual(res['p_add_one'],.01)
        self.assertLessEqual(res['p_add_one'],1)
    def test_invalid(self):
        with self.assertRaises(ValueError):h.association([[-1,0],[1,1]])
    def test_compare_to_saved_inference(self):
        r=h.association(self.obs)
        self.assertEqual(r['n'],self.obs.sum())
    def test_no_diagonal_yates(self):
        r=h.association(self.obs)
        self.assertAlmostEqual(r['chi_square'],chi2_contingency(self.obs,correction=False)[0])

if __name__=='__main__':unittest.main()
