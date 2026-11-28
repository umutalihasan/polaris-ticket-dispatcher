"""R6.4 pure train-only split, weighting and metric contracts. No I/O or GPU on import."""
import hashlib
from collections import Counter
import numpy as np
from src.ml.research_r6_preflight import require
from src.ml.research_r6_decision import matrix, measures, binary_ap

LABELS={'EC':('1','3','4','5','6','7','8','9','11','12'),'EU':('0','1','2')}
CANDIDATES=(('R6-FT01','EC','S01'),('R6-FT02','EC','S02'),('R6-FT03','EU','S01'),('R6-FT04','EU','S02'))
OUTER_FITS=12
EPOCHS=3
MAX_LENGTH=256
EFFECTIVE_BATCH=32
ATTEMPTS=((8,4,False),(4,8,False),(2,16,False),(2,16,True))


def eligible(task,truth):
    return truth[0] in LABELS['EC'] if task=='EC' else truth[1]=='0'


def label(task,truth): return truth[0 if task=='EC' else 2]


def split(task,outer,truth,folds,groups):
    """Deterministic approximately 20% inner holdout, group intact. Search uses
    only outer-train label counts, never model predictions or outer labels.
    Shared across encoders, seed candidates fixed in advance. No extra fits.
    """
    require(task in LABELS and outer in (0,1,2),'unknown task/fold')
    require(set(truth)==set(folds)==set(groups),'split identity')
    outer_train=[i for i in truth if folds[i]!=outer and eligible(task,truth[i])]
    outer_eval=[i for i in truth if folds[i]==outer and eligible(task,truth[i])]
    classes=LABELS[task]; counts=Counter(label(task,truth[i]) for i in outer_train)
    require(set(counts)==set(classes) and min(counts.values())>=2,'inner class support')
    gset=sorted({groups[i] for i in outer_train}); gcounts={g:Counter() for g in gset}
    for i in outer_train: gcounts[groups[i]][label(task,truth[i])]+=1
    best=None
    for seed in range(32):
        selected={g for g in gset if int.from_bytes(hashlib.sha256(f'R64|{task}|{outer}|{seed}|{g}'.encode()).digest()[:8],'big')%5==0}
        c=Counter()
        for g in selected: c.update(gcounts[g])
        if not all(0<c[k]<counts[k] for k in classes): continue
        # Equal influence per class, plus overall fraction penalty.
        loss=sum(abs(c[k]/counts[k]-.2) for k in classes)/len(classes)+abs(sum(c.values())/len(outer_train)-.2)
        if best is None or (loss,seed)<best[:2]: best=(loss,seed,selected)
    require(best is not None,'no valid inner split; no fit authorized')
    tr=[i for i in outer_train if groups[i] not in best[2]]; inner=[i for i in outer_train if groups[i] in best[2]]
    require(not(set(tr)&set(inner) or set(tr)&set(outer_eval) or set(inner)&set(outer_eval)),'ID leakage')
    require(not({groups[i] for i in tr}&{groups[i] for i in inner}) and not(({groups[i] for i in tr}|{groups[i] for i in inner})&{groups[i] for i in outer_eval}),'group leakage')
    return tr,inner,outer_eval,best[1]


def weight_vector(y,k):
    y=np.asarray(y,dtype=np.int64); c=np.bincount(y,minlength=k)
    require(len(c)==k and (c>0).all(),'missing class in inner fit')
    w=(len(y)/(k*c))**.75; w=w/np.dot(w,c)*len(y)
    require(np.isfinite(w).all() and np.isclose(np.dot(w,c)/len(y),1),'W03 normalization')
    return w


def metrics(y,p,labels):
    y=np.asarray(y,dtype=np.int64); p=np.asarray(p,dtype=np.int64); k=len(labels)
    require(y.shape==p.shape and y.ndim==1 and len(y)>0 and ((y>=0)&(y<k)&(p>=0)&(p<k)).all(),'metric scope')
    cm=matrix(y,p,k); m=measures(cm)
    per=[]
    for j,l in enumerate(labels):
        tp=int(m['tp'][j]); fp=int(m['fp'][j]); fn=int(m['fn'][j]); tn=len(y)-tp-fp-fn
        per.append(dict(label=l,support=tp+fn,tp=tp,fp=fp,fn=fn,tn=tn,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,f1=float(m['f1'][j]),false_positive_rate=fp/(fp+tn) if fp+tn else None))
    return dict(n=len(y),labels=list(labels),macro=float(m['macro']),weighted=float(m['weighted']),accuracy=float(m['accuracy']),confusion_matrix=cm.tolist(),per_class=per)


def selection_key(task,m,epoch):
    """Inner-only checkpoint policy; no historical gate on inner holdout (its
    fold models could have seen the outer eval). Epoch tie prefers earliest."""
    if task=='EC': return (m['macro'],m['weighted'],-epoch)
    u0=m['per_class'][0]; r=u0['recall'] or 0.
    return (m['macro']>=.72 and r>=.8,r>=.8,m['macro'],r,m['weighted'],-epoch)


def evaluate(task,truth,gate,prob):
    """Map id to raw probabilities, exact oracle + serving union. No threshold fit."""
    labels=LABELS[task]; ids=[i for i in truth if eligible(task,truth[i])]
    scope=set(ids); serving={i for i in truth if gate[i]=='0'} if task=='EU' else set()
    require(set(prob)==scope|serving,'prediction union coverage')
    a=np.asarray([prob[i] for i in ids],dtype=float)
    require(a.shape==(len(ids),len(labels)) and np.isfinite(a).all() and ((a>=0)&(a<=1)).all() and np.allclose(a.sum(1),1,atol=1e-6,rtol=0),'probability contract')
    y=np.asarray([labels.index(label(task,truth[i])) for i in ids]); p=a.argmax(1)
    m=metrics(y,p,labels); out=dict(oracle=m,macro_pass=m['macro']>=.72)
    pred={i:labels[int(np.argmax(v))] for i,v in prob.items()}
    if task=='EU':
        require(all(len(prob[i])==3 and np.isfinite(prob[i]).all() and min(prob[i])>=0 and max(prob[i])<=1 and abs(sum(prob[i])-1)<=1e-6 for i in serving),'serving scores')
        yy=np.asarray([int(truth[i][2]) for i in truth]); pp=np.asarray([int(pred[i]) if i in serving else 3 for i in truth]); cond=metrics(yy,pp,('0','1','2','N/A'))
        u=m['per_class'][0]; e=cond['per_class'][0]; rr=np.array([truth[i][2]=='0' for i in serving],dtype=bool); ss=np.array([prob[i][0] for i in serving]); ap=binary_ap(ss,rr)
        out.update(conditional=cond,oracle_ap=binary_ap(a[:,0],y==0),serving_rank_ap_full_positive_denominator=ap*int(rr.sum())/int((yy==0).sum()) if ap is not None else None,gate_lost_u0=int(((yy==0)&np.array([i not in serving for i in truth])).sum()),oracle_u0=u,end_to_end_u0=e,recalls_pass=(u['recall'] or 0)>=.8 and (e['recall'] or 0)>=.8,guardrails_pass=(u['precision'] or 0)>=.4 and u['false_positive_rate']<=.15)
        out['all_urgency_targets_pass']=out['macro_pass'] and out['recalls_pass']
        pred={i:pred[i] if i in serving else '3' for i in truth}
    return out,pred


def joint(truth,cat,urg):
    ids=[i for i in truth if eligible('EC',truth[i])]
    require(set(cat)>=set(ids) and set(urg)==set(truth),'joint coverage')
    n=sum(cat[i]==truth[i][0] and urg[i]==truth[i][2] for i in ids)
    return dict(n=len(ids),correct=n,accuracy=n/len(ids))
