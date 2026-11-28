"""R6.1 exploratory decision research on existing OOF probabilities only."""
import numpy as np
from itertools import product
from src.ml.research_r6_preflight import require

MULTIPLIERS=(1.,1.25,1.5,2.,3.,4.)
FAMILIES=('P01','P02','P03')

def matrix(y,p,k):
    return np.bincount(k*y+p,minlength=k*k).reshape(k,k)

def measures(cm):
    cm=np.asarray(cm); tp=np.diagonal(cm,axis1=-2,axis2=-1); support=cm.sum(axis=-1); predicted=cm.sum(axis=-2)
    div=lambda a,b: np.divide(a,b,out=np.zeros_like(a,dtype=float),where=b!=0)
    f=div(2*tp,support+predicted)
    return dict(macro=f.mean(axis=-1),weighted=div((f*support).sum(axis=-1),support.sum(axis=-1)),accuracy=div(tp.sum(axis=-1),support.sum(axis=-1)),recall=div(tp,support),precision=div(tp,predicted),f1=f,tp=tp,fp=predicted-tp,fn=support-tp)

def category_policies(y, scores, old, labels):
    require(list(labels)==['1','3','4','5','6','7','8','9','11','12'],'category label contract')
    out=[]
    for w1,w3 in product(MULTIPLIERS,repeat=2):
        s=scores.copy(); s[:,0]*=w1; s[:,1]*=w3
        p=s.argmax(1); p=np.where(s[np.arange(len(p)),old]==s.max(1),old,p)
        cm=matrix(y,p,len(labels)); m=measures(cm); correct=p==y; was=old==y
        row=dict(w1=w1,w3=w3,macro=float(m['macro']),weighted=float(m['weighted']),accuracy=float(m['accuracy']),changed=int((p!=old).sum()),corrected=int((correct&~was).sum()),regressed=int((~correct&was).sum()),confusion_matrix=cm.tolist(),per_class_f1=m['f1'].tolist())
        out.append((row,p))
    require(out[0][0]['changed']==0,'category anchor parity')
    return out

def score_key(scores,family):
    p=scores[:,0]; rival=scores[:,1:].max(1)
    if family=='P01': return p
    if family=='P02':
        # Equivalent to relative multiplier m: p0/(p0+rival) >= 1/(1+m).
        return p/(p+rival)
    if family=='P03': return p-rival
    raise ValueError('unknown family')

def binary_ap(key,positive):
    order=np.argsort(-key,kind='stable'); k=key[order]; t=np.cumsum(positive[order]); end=np.flatnonzero(np.r_[k[1:]!=k[:-1],True]); tp=t[end]; n=end+1
    return float(np.sum(np.diff(np.r_[0,tp])*tp/n)/positive.sum()) if positive.sum() else None

def sweep(y,scores,old,oracle,serving,category_masks,family):
    """Aligned union rows: true U0/1/2/NA=3. Gate-closed oracle rows stay NA for serving.
    Full conditional and joint counts include implicit true NA, gate-closed rows.
    Caller supplies total true NA outside union via separate parameter below.
    """
    require(len(y)>0 and np.all(oracle|serving),'union coverage')
    rival=scores[:,1:].argmax(1)+1
    # Prefer historical non-U0 among tied competitors; otherwise native order.
    rival=np.where((old!=0)&(scores[np.arange(len(old)),old]==scores[:,1:].max(1)),old,rival)
    key=score_key(scores,family); order=np.argsort(-key,kind='stable'); ordered=key[order]
    ends=np.flatnonzero(np.r_[ordered[1:]!=ordered[:-1],True]); ix=np.r_[-1,ends]
    def cumulative(delta):
        cs=np.cumsum(delta[order],axis=0,dtype=np.int64)
        return np.concatenate([np.zeros_like(cs[:1]),cs[ends]],axis=0)
    n=len(y); rows=np.arange(n)
    def cms(mask,p,k):
        base=matrix(y[mask],p[mask],k); delta=np.zeros((n,k*k),dtype=np.int8); rr=rows[mask]
        delta[rr,k*y[mask]+p[mask]]-=1; delta[rr,k*y[mask]]+=1
        return base+cumulative(delta).reshape(-1,k,k)
    oc=cms(oracle,rival,3)
    conditional_base=np.where(serving,rival,3)
    cc=cms(serving,conditional_base,4)+matrix(y[~serving],conditional_base[~serving],4)
    # Outside union all are true NA and gate closed, supplied by caller in masks metadata.
    old_c=np.where(serving,old,3)
    owas=old==y; cwas=old_c==y
    def pair(mask,base,was):
        before=base==y; after=y==0
        corrected=mask&before&~was; regressed=mask&~before&was
        dc=(mask&after&~was).astype(np.int8)-corrected.astype(np.int8)
        dr=(mask&~after&was).astype(np.int8)-regressed.astype(np.int8)
        return corrected.sum()+cumulative(dc),regressed.sum()+cumulative(dr)
    # In conditional scope, non-serving rows never change from old.
    op=pair(oracle,rival,owas); cp=pair(serving,conditional_base,cwas)
    joint={}
    for name,(mask,outside_correct) in category_masks.items():
        b=mask&(conditional_base==y); d=mask&serving
        delta=(d&(y==0)).astype(np.int8)-(d&(conditional_base==y)).astype(np.int8)
        joint[name]=int(b.sum())+outside_correct+cumulative(delta)
    return dict(key=key,thresholds=np.r_[np.nan,ordered[ends]],oracle_cm=oc,conditional_cm=cc,oracle_corrected=op[0],oracle_regressed=op[1],conditional_corrected=cp[0],conditional_regressed=cp[1],joint=joint)

def baseline_urgency(y,old,oracle,serving,outside_na,category_masks):
    conditional=np.where(serving,old,3); cc=matrix(y,conditional,4); cc[3,3]+=outside_na
    return matrix(y[oracle],old[oracle],3),cc,{name:int((mask&(conditional==y)).sum())+outside for name,(mask,outside) in category_masks.items()}

def curve_rows(candidate,family,result,outside_na):
    oc=result['oracle_cm']; cc=result['conditional_cm'].copy(); cc[:,3,3]+=outside_na
    om=measures(oc); cm=measures(cc)
    for i,t in enumerate(result['thresholds']):
        otp=int(om['tp'][i,0]); ofp=int(om['fp'][i,0]); etp=int(cm['tp'][i,0]); efp=int(cm['fp'][i,0]); on=int(oc[i,0].sum()); en=int(cc[i,0].sum())
        yield dict(candidate=candidate,family=family,point=i,threshold=None if i==0 else float(t),oracle_macro=float(om['macro'][i]),oracle_weighted=float(om['weighted'][i]),oracle_accuracy=float(om['accuracy'][i]),oracle_tp=otp,oracle_fp=ofp,oracle_fn=on-otp,oracle_recall=float(om['recall'][i,0]),oracle_precision=otp/(otp+ofp) if otp+ofp else None,oracle_fpr=ofp/int(oc[i,1:].sum()),e2e_tp=etp,e2e_fp=efp,e2e_fn=en-etp,e2e_recall=float(cm['recall'][i,0]),e2e_precision=etp/(etp+efp) if etp+efp else None,e2e_fpr=efp/int(cc[i,1:].sum()),conditional_macro=float(cm['macro'][i]),conditional_weighted=float(cm['weighted'][i]),conditional_accuracy=float(cm['accuracy'][i]),u0_f1=float(om['f1'][i,0]),u1_f1=float(om['f1'][i,1]),u2_f1=float(om['f1'][i,2]),oracle_corrected=int(result['oracle_corrected'][i]),oracle_regressed=int(result['oracle_regressed'][i]),conditional_corrected=int(result['conditional_corrected'][i]),conditional_regressed=int(result['conditional_regressed'][i]),**{'joint_'+n:int(v[i]) for n,v in result['joint'].items()})

def recall_ok(r): return r['oracle_recall']>=.8 and r['e2e_recall']>=.8

def guard_ok(r): return (r['oracle_precision'] or 0)>=.4 and r['oracle_fpr']<=.15

def summarize_curve(rows):
    # Stable first point on ties; selection is EXPLORATORY only.
    def best(items,key): return max(items,key=key,default=None)
    quality=lambda r:(r['oracle_macro'],r['e2e_recall'],r['e2e_precision'] or 0,-r['e2e_fp'])
    feasible=[r for r in rows if recall_ok(r)]
    guarded=[r for r in feasible if guard_ok(r)]
    return dict(points=len(rows),recall_feasible=len(feasible),working_guardrail_feasible=len(guarded),all_quality_targets=sum(r['oracle_macro']>=.72 for r in feasible),all_quality_and_working_guardrails=sum(r['oracle_macro']>=.72 for r in guarded),best_macro=best(rows,quality),best_macro_at_both_recalls=best(feasible,quality),best_precision_at_both_recalls=best(feasible,lambda r:(r['e2e_precision'] or 0,*quality(r))),best_oracle_precision_at_both_recalls=best(feasible,lambda r:(r['oracle_precision'] or 0,*quality(r))),best_oracle_precision_at_oracle_recall=best((r for r in rows if r['oracle_recall']>=.8),lambda r:(r['oracle_precision'] or 0,*quality(r))),best_e2e_precision_at_e2e_recall=best((r for r in rows if r['e2e_recall']>=.8),lambda r:(r['e2e_precision'] or 0,*quality(r))),best_macro_with_working_guardrails=best(guarded,quality))
