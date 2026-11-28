"""Pure R6.6.B S5a/IC-W03 contracts. No estimator or GPU execution on import."""
from collections import Counter
import hashlib
import math

import numpy as np

from src.ml.research_r6_preflight import require
from src.ml.research_r6_neural import LABELS, weight_vector, metrics, selection_key
from src.ml.research_r66_audit import sampler_probabilities, describe

POLICY='endava-r66-b-s5a-icw03-v1'
CLASSES=LABELS['EC']
STAGES=('encoder','hybrid')
DIRECT='R66-B-S5A-DIRECT'
HYBRID='R66-B-S5A-HYBRID'
FLAGS=dict(validation_read=False,final_test_read=False,freeze_authorized=False,deployable=False)


def array_hash(a):
    a=np.ascontiguousarray(a)
    return hashlib.sha256(str(a.dtype).encode()+str(a.shape).encode()+a.tobytes()).hexdigest()


def make_payload(labels,groups,seed,classes=CLASSES):
    require(len(labels)==len(groups)>0,'payload row identity')
    q=sampler_probabilities(labels,groups,classes)['S5a'].astype(np.float64)
    y=np.asarray([classes.index(c) for c in labels],dtype=np.int64)
    base=weight_vector(y,len(classes))[y].astype(np.float64)
    coefficient=base/(len(y)*q)
    rng=np.random.default_rng(seed)
    orders=np.stack([rng.choice(len(y),size=len(y),replace=True,p=q) for _ in range(3)]).astype(np.int64)
    payload=dict(q=q,base_weights=base,corrected_weights=coefficient,orders=orders)
    check_payload(payload,labels,groups,classes)
    return payload


def check_payload(payload,labels,groups,classes=CLASSES):
    require(set(payload)=={'q','base_weights','corrected_weights','orders'},'sampler payload members')
    n=len(labels); q=payload['q']; w=payload['base_weights']; a=payload['corrected_weights']; order=payload['orders']
    require(n>0 and n==len(groups) and all(x.shape==(n,) and x.dtype==np.float64 for x in (q,w,a)),'sampler payload shapes/dtype')
    require(all(np.isfinite(x).all() and (x>0).all() for x in (q,w,a)) and abs(float(q.sum())-1)<1e-12,'sampler positive mass')
    require(order.shape==(3,n) and order.dtype==np.int64 and ((order>=0)&(order<n)).all(),'sampler draws contract')
    expected=sampler_probabilities(labels,groups,classes)['S5a']
    y=np.asarray([classes.index(c) for c in labels]); base=weight_vector(y,len(classes))[y]
    require(np.allclose(q,expected,rtol=0,atol=1e-12) and np.allclose(w,base,rtol=1e-12,atol=1e-12),'native S5a/W03 drift')
    require(np.allclose(a*n*q,w,rtol=1e-12,atol=1e-12),'importance correction mismatch')
    return {k:array_hash(v) for k,v in payload.items()}


def audit_parity(payload,labels,entry,classes=CLASSES):
    q,w=payload['q'],payload['base_weights']; n=len(labels)
    require(entry['draws']==3*n,'Aplus draw budget mismatch')
    for c in classes:
        mask=np.asarray(labels)==c; old=entry['by_class'][c]
        require(int(mask.sum())==old['rows'] and abs(float(q[mask].sum())-old['class_probability'])<1e-12,'Aplus class exposure mismatch')
        require(abs(float(w[mask].sum()/n)-old['objective_mass']['importance_corrected_W03'])<1e-12,'Aplus corrected loss mass mismatch')


def exposure(payload,labels,groups,classes=CLASSES):
    n=len(labels); flat=payload['orders'].reshape(-1); count=np.bincount(flat,minlength=n)
    q=payload['q']; by_class={}
    for c in classes:
        mask=np.asarray(labels)==c; support=int(mask.sum())
        by_class[c]=dict(rows=support,groups=len({g for y,g in zip(labels,groups) if y==c}),
            draws=int(count[mask].sum()),unique_records=int((count[mask]>0).sum()),
            unique_groups=len({groups[j] for j in np.flatnonzero(mask & (count>0))}),
            multiplicity=describe(count[mask]),expected_draws=float(3*n*q[mask].sum()),
            expected_exposure_multiplier=float(n*q[mask].sum()/support))
    return dict(seed_selection=False,epochs=3,draws=3*n,unique_rows=int((count>0).sum()),
        unique_groups=len({groups[j] for j in np.flatnonzero(count>0)}),
        per_epoch=[dict(epoch=e+1,unique_rows=len(set(order.tolist())),
                       unique_groups=len({groups[j] for j in order})) for e,order in enumerate(payload['orders'])],
        by_class=by_class,concentration_is_independent_sample_count=False)


def schedule(step,total):
    require(1<=step<=total,'scheduler step bounds')
    warm=max(1,int(.1*total))
    return min(step/warm,max(0.,(total-step+1)/max(1,total-warm)))


def loss_value(per_example_loss,weights):
    loss=np.asarray(per_example_loss,dtype=float); weights=np.asarray(weights,dtype=float)
    require(loss.shape==weights.shape and loss.ndim==1 and len(loss)>0 and np.isfinite(loss).all()
            and np.isfinite(weights).all() and (weights>0).all(),'loss inputs')
    return float(np.dot(loss,weights)/len(loss))


class Budget:
    def __init__(self): self.attempts=[]

    def record(self,stage,fold):
        expected=[(s,f) for f in (0,1,2) for s in STAGES]
        require(len(self.attempts)<6 and (stage,fold)==expected[len(self.attempts)],'fit budget/order/duplicate violation')
        self.attempts.append((stage,fold)); return len(self.attempts)


def paired(truth,ids,new,old):
    require(set(new)>=set(ids) and set(old)>=set(ids),'paired prediction coverage')
    return {c:dict(support=sum(truth[i][0]==c for i in ids),
        corrected=sum(truth[i][0]==c and new[i]==c and old[i]!=c for i in ids),
        regressed=sum(truth[i][0]==c and new[i]!=c and old[i]==c for i in ids),
        changed=sum(truth[i][0]==c and new[i]!=old[i] for i in ids)) for c in CLASSES}


def metric(truth,ids,prob):
    require(set(ids)==set(prob),'Category metric coverage')
    a=np.asarray([prob[i] for i in ids]); require(a.shape==(len(ids),len(CLASSES)) and np.isfinite(a).all()
        and ((a>=0)&(a<=1)).all() and np.allclose(a.sum(1),1,atol=1e-6,rtol=0),'Category probabilities')
    return metrics([CLASSES.index(truth[i][0]) for i in ids],a.argmax(1),CLASSES)


def geometry_health(array,train_ids,eval_ids,truth,fold):
    # Bounded post-fit descriptive readout, no extra classifier or hyperparameter search.
    selected=[(j,i) for j,i in enumerate(eval_ids) if truth[i][0] in ('1','3','12')]
    train=np.asarray(array[:len(train_ids)]); valid=np.linalg.norm(train,axis=1)>0
    y=np.asarray([truth[i][0] for i in train_ids]); out={}
    for c in ('1','3','12'):
        margins=[]; same5=0; valid_n=0; chosen=[(j,i) for j,i in selected if truth[i][0]==c]
        for j,i in chosen:
            q=array[len(train_ids)+j]
            if np.linalg.norm(q)==0: continue
            sims=np.clip(train@q,-1,1); sims[~valid]=-np.inf
            same=sims[(y==c)&valid]; other=sims[(y!=c)&valid]
            if not len(same) or not len(other): continue
            order=np.argsort(-sims,kind='stable')[:5]; valid_n+=1
            same5+=int((y[order]==c).any()); margins.append(float(same.max()-other.max()))
        out[c]=dict(queries=len(chosen),valid_queries=valid_n,top5_any_same=same5,margin=describe(margins))
    return dict(fold=fold,space='new_fold_checkpoint_only',by_class=out,new_KNN_classifier=False)
