"""Pure Phase 3 statistics reconstructed from verified historic source code.

No research data are bundled here. Reproduces saved contingency-test logic on
user-supplied count tables; all observed thread labels must originate from the
restricted saved master file, never synthetic claims of real content.
"""
from __future__ import annotations
import numpy as np
from scipy.stats import chi2_contingency

PERMUTATION_SEED=20261114
PERMUTATION_DRAWS=20000

def association(observed):
    obs=np.asarray(observed,dtype=np.int64)
    if obs.ndim!=2 or min(obs.shape)<2 or np.any(obs<0) or obs.sum()==0:
        raise ValueError('nonnegative, nonempty two-way contingency table required')
    chi2,p,df,expected=chi2_contingency(obs,correction=False)
    n=int(obs.sum())
    v=np.sqrt(chi2/(n*min(obs.shape[0]-1,obs.shape[1]-1)))
    row_m=obs.sum(axis=1)/n
    col_m=obs.sum(axis=0)/n
    residuals=(obs-expected)/np.sqrt(expected*(1-row_m[:,None])*(1-col_m[None,:]))
    return {'chi_square':float(chi2),'asymptotic_p':float(p),'df':int(df),
            'n':n,'cramers_v':float(v),'expected':expected,
            'adjusted_residuals':residuals,
            'cells_expected_below_5':int((expected<5).sum())}

def fixed_margin_permutation(observed,draws=PERMUTATION_DRAWS,seed=PERMUTATION_SEED):
    """Faithful fixed-margin label permutation + add-one correction."""
    obs=np.asarray(observed,dtype=np.int64)
    if not isinstance(draws,int) or draws<=0:raise ValueError('draws must be a positive integer')
    stats=association(obs)
    r,c=obs.shape
    expected=stats['expected']
    stat=stats['chi_square']
    row_index=np.repeat(np.arange(r,dtype=np.int16),obs.sum(axis=1))
    col_index=np.concatenate([np.full(int(obs[:,j].sum()),j,dtype=np.int16) for j in range(c)])
    rng=np.random.default_rng(seed)
    exceed=0
    for _ in range(draws):
        perm=rng.permutation(col_index)
        tab=np.bincount(row_index*c+perm,minlength=r*c).reshape(r,c)
        val=((tab-expected)**2/expected).sum()
        if val>=stat-1e-12:exceed+=1
    return {'p_add_one':(exceed+1)/(draws+1),'exceedances':int(exceed),
            'draws':int(draws),'seed':int(seed)}
