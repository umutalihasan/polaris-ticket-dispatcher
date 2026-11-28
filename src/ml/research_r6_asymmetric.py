"""R6.3 weight contract. No real data loading or experiment entrypoint here."""
from collections import Counter
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Candidate:
    id: str
    task: str
    anchor: str
    factors: tuple

CANDIDATES = (
    Candidate('R6-A01','EC','R4-EC04',(('1',2.),('3',2.))),
    Candidate('R6-A02','EC','R4-EC04',(('1',4.),('3',4.))),
    Candidate('R6-A03','EC','R4-EC04',(('1',4.),('3',2.))),
    Candidate('R6-A04','EU','R4-EU04',(('0',1.5),)),
    Candidate('R6-A05','EU','R4-EU04',(('0',2.),)),
    Candidate('R6-A06','EU','R4-EU04',(('0',3.),)),
)
LABELS={'EC':('1','3','4','5','6','7','8','9','11','12'),'EU':('0','1','2')}
OUTER_FITS=18
RESERVE_FITS=6
INNER_FITS_DEFERRED=24

def normalized_weights(y, base, factors):
    """Reweight fold-local W03 sample weights, not global label frequencies.

    base must be the actual original W03 weights for exactly the training rows.
    Does not assume historical W03 implementation details.
    """
    y=np.asarray(y); base=np.asarray(base,dtype=np.float64)
    if y.ndim!=1 or base.shape!=y.shape or not len(y): raise ValueError('weight/label alignment')
    if not np.isfinite(base).all() or (base<=0).any(): raise ValueError('invalid base weight')
    if not np.isclose(base.mean(),1.,rtol=0,atol=1e-8): raise ValueError('W03 base weights not normalized')
    if not set(factors)<=set(y.tolist()): raise ValueError('factor label absent in fold')
    if any(not np.isfinite(v) or v<=0 for v in factors.values()): raise ValueError('invalid factor')
    w=base*np.array([factors.get(k,1.) for k in y],dtype=np.float64)
    if not np.isfinite(w).all() or not np.isfinite(w.mean()) or w.mean()<=0: raise ValueError('weight overflow')
    w=w/w.mean()
    if not np.isfinite(w).all() or (w<=0).any() or not np.isclose(w.mean(),1.,rtol=0,atol=1e-12): raise ValueError('normalization failed')
    return w

def fold_masks(ids, folds, truth, task, outer, serving):
    """Exact train/OOF/serving masks over one aligned frozen train frame.
    serving is the fixed historical Type gate ID set, never true Type at serving.
    """
    if task not in LABELS or outer not in (0,1,2): raise ValueError('scope')
    if len(ids)!=len(set(ids)) or set(ids)!=set(folds) or set(ids)!=set(truth) or not set(serving)<=set(ids): raise ValueError('ID alignment')
    if set(folds.values())!={0,1,2}: raise ValueError('fold coverage')
    f=np.array([folds[i] for i in ids]); y=np.array([truth[i][0 if task=='EC' else 2] for i in ids])
    oracle=np.array([truth[i][0] in LABELS['EC'] if task=='EC' else truth[i][1]=='0' for i in ids])
    if not np.isin(y[oracle],LABELS[task]).all(): raise ValueError('native labels')
    train=(f!=outer)&oracle; evaluation=(f==outer)&oracle
    serving_mask=(f==outer)&np.array([i in serving for i in ids]) if task=='EU' else evaluation.copy()
    if set(y[train])!=set(LABELS[task]): raise ValueError('missing training class')
    return train,evaluation,serving_mask,y

def fit_weighted_classifier(estimator, X_train, y_train, base_weights, candidate):
    """Clone an explicitly supplied historical M00 estimator; one new fit.

    Caller must construct exact R4 fold-local matrices and validate provenance.
    Not an executable real-data runner. No threshold optimization here.
    """
    from sklearn.base import clone
    from sklearn.linear_model import LogisticRegression
    if candidate not in CANDIDATES: raise ValueError('candidate not approved')
    if type(estimator) is not LogisticRegression: raise ValueError('not historical LR')
    if estimator.get_params()['class_weight'] is not None: raise ValueError('double weighting prohibited')
    y=np.asarray(y_train)
    if set(y.tolist())!=set(LABELS[candidate.task]) or X_train.shape[0]!=len(y): raise ValueError('training scope')
    weights=normalized_weights(y,base_weights,dict(candidate.factors))
    model=clone(estimator)
    model.fit(X_train,y,sample_weight=weights)
    if set(model.classes_.tolist())!=set(LABELS[candidate.task]): raise ValueError('class order mismatch')
    return model,weights
