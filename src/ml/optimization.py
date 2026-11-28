"""9.7: ограниченные sparse-эксперименты; общий Task contract и метрики 9.6."""
from dataclasses import asdict, dataclass, replace
from itertools import product
from pathlib import Path
from time import perf_counter
import hashlib
import io
import json
import unicodedata
import warnings

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import issparse
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.pipeline import Pipeline, FeatureUnion, make_pipeline
from sklearn.preprocessing import Normalizer
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import ComplementNB

from src.ml.baseline96 import diagnostics, priority_extra, binary, conditional, joint_rows, require, LABELS
from src.ml.classifiers import make_text_classifier
from src.ml.profiles import select_scope, POLARIS, ENDAVA
from src.ml.cv_protocol import TASKS
from src.text import combine_text

FEATURES = {t: tuple(f'F{i:02}' for i in range(7 if t in ('EC','EU') else 4)) for t in TASKS}
ALPHAS = dict(zip(('W00','W01','W02','W03','W04'), (0,.25,.5,.75,1)))
BUDGET = {'features':31, 'weights':28, 'regularization':10, 'classifiers':10, 'normalization':2}
CONFIG = dict(version='1.0.0', folds=3, split_seed=907, feature_seed=42, threads=1,
              stages=BUDGET, max_cv_configs=81, max_full_train=10, timeout_seconds=180,
              rss_limit_bytes=2*1024**3, min_df=2, max_features={'word':60000,'char':100000,'subject':30000,'body':60000},
              weights=ALPHAS, regularization={'R00':1,'R01':1/3,'R02':3},
              classifier={'M00':'historical LR','M01':{'C':1,'dual':'auto','max_iter':5000,'tol':.0001,'random_state':42},
                          'M02':{'alpha':1.,'norm':False}}, normalization=['N00','N01'], sgd_enabled=False,
              warmup=10, single_records=200, batch_repeats=3)

@dataclass(frozen=True)
class Candidate:
    task: str
    feature: str = 'F00'
    weight: str = 'W00'
    reg: str = 'R00'
    model: str = 'M00'
    norm: str = 'N00'

    def __post_init__(self):
        require(self.task in TASKS and self.feature in FEATURES[self.task] and self.weight in ALPHAS, 'Unknown candidate')
        require(self.reg in CONFIG['regularization'] and self.model in CONFIG['classifier'], 'Unknown model/regularization')
        require(self.model == 'M00' or self.reg == 'R00', 'Classifier-specific regularization')
        require(self.norm == 'N00' or (self.norm == 'N01' and self.task in ('EC','EU')), 'Unknown normalization')

    @property
    def id(self):
        return '-'.join(asdict(self).values())

    def fingerprint(self, provenance, plan_hash):
        value = dict(candidate=asdict(self), provenance=provenance, fold_plan=plan_hash)
        return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def class_weights(y, alpha):
    counts = pd.Series(y).value_counts().sort_index()
    require(len(counts)>0 and 0<=alpha<=1, 'Invalid weighting')
    n = counts.sum()
    raw = (n / (len(counts)*counts))**alpha
    result = raw / ((raw*counts).sum()/n)
    return {str(k):float(v) for k,v in result.items()}


class TextInput(TransformerMixin, BaseEstimator):
    def __init__(self, field='join', policy='N00'):
        self.field = field
        self.policy = policy

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        def clean(s):
            return ' '.join(unicodedata.normalize('NFC', s).split()) if self.policy=='N01' else s
        a = [clean(s) for s in X.subject]
        b = [clean(s) for s in X.text]
        if self.field == 'subject': return a
        if self.field == 'body': return b
        return [combine_text(s,t) for s,t in zip(a,b,strict=True)]


def feature_factory(c):
    def branch(field='join', kind='word', maximum=60000):
        if kind == 'char':
            v=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),min_df=2,max_features=maximum)
        elif kind in ('count','binary'):
            v=make_pipeline(CountVectorizer(ngram_range=(1,2),min_df=2,max_features=maximum,binary=kind=='binary'), Normalizer())
        else:
            v=TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=maximum)
        return make_pipeline(TextInput(field,c.norm),v)
    if c.feature=='F00':
        return make_pipeline(TextInput('join',c.norm),make_text_classifier()[0])
    if c.feature=='F01': return branch()
    if c.feature=='F02': return branch(kind='char',maximum=100000)
    if c.feature=='F03': return FeatureUnion([('word',branch()),('char',branch(kind='char',maximum=100000))],n_jobs=1)
    if c.feature=='F04': return FeatureUnion([('subject',branch('subject',maximum=30000)),('body',branch('body'))],n_jobs=1)
    return branch(kind='count' if c.feature=='F05' else 'binary')


def pipeline_factory(c,y):
    weights=class_weights(y,ALPHAS[c.weight])
    weight='balanced' if c.weight=='W04' else None
    fit_kwargs={}
    if c.model=='M00':
        model=make_text_classifier()[1]
        model.set_params(C=model.C*CONFIG['regularization'][c.reg],class_weight=weight)
    elif c.model=='M01':
        model=LinearSVC(**CONFIG['classifier']['M01'],class_weight=weight)
    else:
        model=ComplementNB(**CONFIG['classifier']['M02'])
        fit_kwargs['classifier__sample_weight']=np.array([weights[v] for v in y])
    if c.model in ('M00','M01') and c.weight in ('W01','W02','W03'):
        fit_kwargs['classifier__sample_weight']=np.array([weights[str(v)] for v in y],dtype=float)
    return Pipeline([('features',feature_factory(c)),('classifier',model)]),fit_kwargs,weights


def task_metrics(task,y,p):
    target=TASKS[task][1]
    r=diagnostics(y,p,LABELS[target])
    if task=='PP': r['operational']=priority_extra(y,p)
    if task=='ET': r['operational']=binary(y,p,'0')
    return r


def fit_worker(candidate, task, train, evaluation, artifact=None):
    """Frames restricted by caller to train/evaluation and approved fields; no filesystem data reads."""
    scoped,_=select_scope(train,task)
    y=scoped[task.task_id].to_numpy()
    require(set(y)==set(task.eligible_labels), 'Missing train class')
    x=scoped[['subject','text']]; v=evaluation[['subject','text']]
    model, kwargs, weights=pipeline_factory(candidate,y)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',ConvergenceWarning)
        start=perf_counter(); model.fit(x,y,**kwargs); fit_time=perf_counter()-start
    require(not any(issubclass(w.category,ConvergenceWarning) for w in caught),'Convergence warning')
    batch=[]
    for _ in range(3):
        start=perf_counter(); pred=model.predict(v); batch.append(perf_counter()-start)
    matrix=model['features'].transform(v)
    require(issparse(matrix) and matrix.shape[1]<=160000 and np.isfinite(matrix.data).all() and (matrix.data>=0).all(),'Sparse feature contract')
    indices=np.linspace(0,len(v)-1,num=min(200,len(v)),dtype=int)
    for i in indices[:10]: model.predict(v.iloc[[i]])
    times=[]
    for i in indices:
        start=perf_counter(); model.predict(v.iloc[[i]]); times.append((perf_counter()-start)*1000)
    classes=model.classes_.tolist()
    if hasattr(model,'predict_proba'):
        scores=model.predict_proba(v)
        require(np.isfinite(scores).all() and np.allclose(scores.sum(axis=1),1) and (scores>=0).all() and (scores<=1).all(),'Invalid raw probability')
        confidence=scores.max(axis=1).tolist(); semantics='raw_probability'
        require(np.array_equal(np.array(classes)[scores.argmax(axis=1)],pred),'Probability argmax mismatch')
    else:
        scores=model.decision_function(v)
        if scores.ndim==1: scores=np.column_stack([-scores,scores])
        require(np.isfinite(scores).all(),'Nonfinite margins')
        confidence=[None]*len(v); semantics='raw_margin_confidence_null'
    buffer=io.BytesIO(); joblib.dump(model,buffer,compress=3)
    if artifact is not None: Path(artifact).write_bytes(buffer.getvalue())
    return dict(predictions=pred.tolist(), confidence=confidence, scores=scores.tolist(), classes=classes, score_semantics=semantics,
                weights=weights, resources=dict(fit_seconds=fit_time,batch_seconds=batch,feature_count=matrix.shape[1],
                matrix_density=matrix.nnz/(matrix.shape[0]*matrix.shape[1]),zero_vectors=int((matrix.getnnz(axis=1)==0).sum()),
                single_n=len(times),single_ms={f'p{p}':float(np.percentile(times,p)) for p in (50,95,99)},serialized_bytes=buffer.tell(),convergence_warning=False))


def eligible(row):
    return row['status']=='completed' and (row['spec']['task']!='PP' or row['metrics']['operational']['recall']>=.8)


def operational(task,m):
    if task=='PP': return (m['operational']['recall'],-m['operational']['under'])
    if task=='ET': return (m['operational']['recall'],m['operational']['precision'] or 0)
    if task=='PD':
        p={r['label']:r['recall'] for r in m['per_class']}; return (p['security_incident'],p['retention'])
    return ()


def rank(rows):
    return sorted((r for r in rows if eligible(r)),key=lambda r:(-r['metrics']['macro'], *(-x for x in operational(r['spec']['task'],r['metrics'])),
            -r['metrics']['weighted'],r['resources']['serialized_bytes'],r['id']))


def axes(row):
    r=row['resources']; m=row['metrics']; mem=r['peak_rss_bytes']
    if mem is None: return None
    return (m['macro'],m['weighted'],*operational(row['spec']['task'],m),-mem,-r['p95_ms'],-r['serialized_bytes'])


def pareto(rows):
    rows=[r for r in rows if eligible(r) and axes(r) is not None]
    return [r for r in rows if not any(all(a>=b for a,b in zip(axes(s),axes(r))) and any(a>b for a,b in zip(axes(s),axes(r))) for s in rows if s['id']!=r['id'])]


def task_rows(rows,task): return [r for r in rows if r['spec']['task']==task]


def best(rows):
    r=rank(rows); require(bool(r),'No eligible candidate; stop stage')
    return Candidate(**r[0]['spec'])


def stage_candidates(stage, rows):
    if stage=='features':
        return [Candidate(t,f) for t in TASKS for f in FEATURES[t]]+[Candidate(t,weight='W04') for t in TASKS]
    result=[]
    for t in TASKS:
        subset=task_rows(rows,t)
        if stage=='weights':
            standard=[r for r in subset if r['spec']['weight']=='W00']
            top=rank(standard); require(bool(top),'No feature candidate')
            selected=top[:1]
            if t in ('EC','EU'):
                other=[r for r in rank(pareto(standard)) if r['id']!=top[0]['id']] or top[1:]
                if other: selected.append(max(other,key=lambda r:(r['metrics']['weighted'],r['metrics']['macro'],r['id'])))
            result.extend(replace(Candidate(**r['spec']),weight=w) for r in selected for w in ALPHAS if w!='W00')
        elif stage=='regularization':
            c=best(subset); result.extend(replace(c,reg=r) for r in ('R01','R02'))
        elif stage=='classifiers':
            c=best(subset); result.extend(replace(c,model=m,reg='R00') for m in ('M01','M02'))
        elif stage=='normalization' and t in ('EC','EU'):
            result.append(replace(best(subset),norm='N01'))
    require(len(result)<=BUDGET[stage],'Stage budget exceeded')
    return result


def shortlist(rows):
    result=[]; reasons={}
    for t in TASKS:
        r=rank(task_rows(rows,t)); require(bool(r),'No eligible shortlist candidate')
        result.append(r[0]); reasons[r[0]['id']]='primary_oof_quality'
        p=[s for s in rank(pareto(task_rows(rows,t))) if s['id']!=r[0]['id']]
        # Alternative must improve at least one measured dimension versus primary.
        a=axes(r[0]); p=[s for s in p if a is not None and any(x>y for x,y in zip(axes(s),a))]
        if p: result.append(p[0]); reasons[p[0]['id']]='non_dominated_tradeoff'
    return result,reasons


def combination_metrics(frames, selected, predictions, registry):
    """ID-indexed predictions for every profile row; exact scope intersections."""
    out_joint=[]; out_cond=[]
    by={t:[r['id'] for r in selected if r['spec']['task']==t] for t in TASKS}
    def pred(c,f):
        s=predictions[c]; require(s.index.is_unique and set(f.id)<=set(s.index),'Missing prediction IDs')
        return s.loc[f.id].to_numpy()
    p=frames[POLARIS]
    for a,b in product(by['PD'],by['PP']):
        _,m=joint_rows(p.id,p.department,pred(a,p),p.priority,pred(b,p),a+'+'+b); out_joint.append(dict(profile_id=POLARIS,**m))
    e=frames[ENDAVA]; scoped,_=select_scope(e,registry[ENDAVA,'category'])
    for a,b in product(by['ET'],by['EU']):
        rr,m=conditional(e,pred(a,e),pred(b,e),a+'+'+b); out_cond.append(m)
        rr=rr.set_index('id').loc[scoped.id]
        for c in by['EC']:
            _,m=joint_rows(scoped.id,scoped.category,pred(c,scoped),rr.true_outcome,rr.predicted_outcome,c+'+'+a+'+'+b)
            out_joint.append(dict(profile_id=ENDAVA,**m))
    return out_cond,out_joint
