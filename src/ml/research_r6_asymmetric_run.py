"""R6.3 train-only asymmetric learning; historical R4 features and M00 unchanged."""
import hashlib
import io
import json
import warnings
from dataclasses import asdict
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import average_precision_score
from src.ml import research_r4 as r4
from src.ml.research_r6_asymmetric import CANDIDATES, OUTER_FITS, normalized_weights, fit_weighted_classifier
from src.ml.research_r6_preflight import require
from src.ml.baseline96 import LABELS, binary, conditional, joint_rows
from src.ml.optimization import task_metrics
from src.ml.profiles import select_scope
from src.ml.cv_protocol import TASKS
from src.ml.optimization_runs import prediction_file
from src.ml.resource_profile import supervised


def anchor(c):
    require(c in CANDIDATES, 'Unapproved candidate')
    return next(s for s in r4.specs() if s['id']==c.anchor)


def weight_contract(c,y,expected):
    pipe,kwargs,base=r4.anchor_pipeline(anchor(c),y)
    require(set(kwargs)=={'classifier__sample_weight'} and pipe['classifier'].class_weight is None,'Historical W03 contract')
    require(set(base)==set(expected) and all(np.isclose(base[k],expected[k],rtol=0,atol=1e-10) for k in base),'Historical fold weights mismatch')
    w=kwargs['classifier__sample_weight']
    require(np.array_equal(w,np.array([base[str(v)] for v in y])),'Sample weight mapping mismatch')
    adjusted=normalized_weights(y,w,dict(c.factors))
    return pipe,w,dict(base=base,adjusted={str(k):float(adjusted[np.flatnonzero(y==k)[0]]) for k in sorted(set(y))},mean=float(adjusted.mean()),support={str(k):int((y==k).sum()) for k in sorted(set(y))})


def fit_worker(c,x,y,ev,a,b,expected):
    spec=anchor(c)
    require(list(x.columns)==list(ev.columns)==['subject','text'],'Unexpected input fields')
    require(set(y)==set(LABELS[TASKS[c.task][1]]),'Missing train class')
    pipe,w,weights=weight_contract(c,y,expected); features=pipe['features']
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',ConvergenceWarning); start=perf_counter()
        matrix=r4.fuse(features.fit_transform(x,y),a,spec)
        sparse_count=matrix.shape[1]-768
        model,adjusted=fit_weighted_classifier(pipe['classifier'],matrix,y,w,c)
        fit=perf_counter()-start
    require(not any(issubclass(v.category,ConvergenceWarning) for v in caught),'Convergence warning')
    del matrix,adjusted
    def transform(text,embedding): return r4.fuse(features.transform(text),embedding,spec)
    batch=[]
    for _ in range(3):
        start=perf_counter(); pred=model.predict(transform(ev,b)); batch.append(perf_counter()-start)
    m=transform(ev,b); scores=model.predict_proba(m); classes=model.classes_.tolist()
    require(np.isfinite(scores).all() and np.allclose(scores.sum(1),1) and (scores>=0).all() and (scores<=1).all(),'Invalid probabilities')
    require(np.array_equal(np.asarray(classes)[scores.argmax(1)],pred),'Argmax mismatch')
    density=m.nnz/(m.shape[0]*m.shape[1]); zeros=int((m.getnnz(axis=1)==0).sum()); count=m.shape[1]; del m
    indices=np.linspace(0,len(ev)-1,min(200,len(ev)),dtype=int)
    for i in indices[:10]: model.predict(transform(ev.iloc[[i]],b[i:i+1]))
    single=[]
    for i in indices:
        start=perf_counter(); model.predict(transform(ev.iloc[[i]],b[i:i+1])); single.append((perf_counter()-start)*1000)
    buf=io.BytesIO(); joblib.dump(dict(features=features,classifier=model,spec=spec,asymmetric=asdict(c)),buf,compress=3)
    return dict(predictions=pred.tolist(),confidence=scores.max(1).tolist(),scores=scores.tolist(),classes=classes,score_semantics='raw_probability',weights=weights,
                resources=dict(fit_seconds=fit,batch_seconds=batch,feature_count=count,sparse_features=sparse_count,dense_features=768,matrix_density=density,zero_vectors=zeros,single_n=len(single),single_ms={f'p{p}':float(np.percentile(single,p)) for p in (50,95,99)},serialized_bytes=buf.tell(),convergence_warning=False))


def candidate(root,out,c,frame,plan,task,array,expected,prov,record_attempt):
    dest=out/'candidates'/c.id; dest.mkdir(parents=True,exist_ok=False)
    spec=dict(task=c.task,anchor=c.anchor,factors=dict(c.factors),r4_spec=anchor(c))
    fp=hashlib.sha256(json.dumps(dict(spec=spec,provenance=prov),sort_keys=True).encode()).hexdigest()
    row=dict(id=c.id,spec=spec,fingerprint=fp,run=out.relative_to(root).as_posix(),status='failed',attempted_fits=0)
    preds=[]; resources=[]; fold_metrics=[]; weights=[]
    index=pd.Series(np.arange(len(frame)),index=frame.id)
    for i in range(3):
        tr=frame.loc[plan.fold.ne(i).to_numpy()]; ev=frame.loc[plan.fold.eq(i).to_numpy()]; scoped,_=select_scope(tr,task)
        require(set(scoped[task.task_id])==set(task.eligible_labels),'Missing class')
        y=scoped[task.task_id].to_numpy(); a=array[index.loc[scoped.id].to_numpy()]; b=array[index.loc[ev.id].to_numpy()]
        record_attempt(c.id,i); row['attempted_fits']+=1
        status,value,monitor=supervised(fit_worker,(c,scoped[['subject','text']],y,ev[['subject','text']],a,b,expected[i]),180,2*1024**3)
        del a,b
        if status!='ok':
            row.update(failure=value,failed_fold=i); resources.append(dict(fold=i,status=status,**monitor)); break
        d=prediction_file(dest,ev,value,i); preds.append(d); eligible,_=select_scope(ev,task)
        fold_metrics.append(dict(fold=i,**task_metrics(c.task,eligible[task.task_id],d.set_index('id').loc[eligible.id,'predicted'])))
        resources.append(dict(fold=i,status=status,**value['resources'],**monitor)); weights.append(dict(fold=i,**value['weights']))
    for name,value in [('resources',resources),('fold_metrics',fold_metrics),('weights',weights)]: r4.write(dest/(name+'.json'),value)
    if len(fold_metrics)==3:
        d=pd.concat(preds,ignore_index=True); require(d.id.is_unique and set(d.id)==set(frame.id),'OOF coverage'); d=d.set_index('id').loc[frame.id].reset_index(); require(d.fold.tolist()==plan.fold.tolist(),'OOF fold alignment')
        scoped,_=select_scope(frame,task); m=task_metrics(c.task,scoped[task.task_id],d.set_index('id').loc[scoped.id,'predicted']); macro=[x['macro'] for x in fold_metrics]; peaks=[x['peak_rss_bytes'] for x in resources]
        row.update(status='completed',metrics=m,fold_summary=dict(macro_mean=float(np.mean(macro)),macro_std=float(np.std(macro)),macro_min=min(macro)),resources=dict(peak_rss_bytes=max(peaks) if all(x is not None for x in peaks) else None,p95_ms=max(x['single_ms']['p95'] for x in resources),serialized_bytes=max(x['serialized_bytes'] for x in resources),fit_seconds=sum(x['fit_seconds'] for x in resources),latency_scope='cached embedding + sparse transform + classifier, not end-to-end'))
        d.to_csv(dest/'predictions.csv',index=False,encoding='utf-8')
    r4.write(dest/'candidate.json',row); return row


def evaluate(frame,registry,rows,predictions,score0,gate):
    """All frames and predictions already ID aligned. No tuning or fitting."""
    cat,_=select_scope(frame,registry[r4.ENDAVA,'category']); eu,_=select_scope(frame,registry[r4.ENDAVA,'urgency'])
    by={r['id']:r for r in rows}; ids=list(by); p={k:predictions[k].loc[frame.id].to_numpy() for k in ids}
    g=gate.loc[frame.id].to_numpy(); scope=frame.ticket_type.to_numpy()=='0'; serving=g=='0'; union=scope|serving
    require((int(scope.sum()),int(serving.sum()),int(union.sum()))==(9713,9663,9811),'Serving scope drift')
    target=[]; paired=[]; cond=[]; joint=[]; outcomes={}
    for k in ids:
        r=by[k]; t=r['spec']['task']; f=cat if t=='EC' else eu; y=f[TASKS[t][1]].to_numpy(); pp=predictions[k].loc[f.id].to_numpy()
        require(task_metrics(t,y,pp)==r['metrics'],'OOF metric mismatch '+k)
        ref='R4-EC04' if t=='EC' else 'R4-EU04'; a=predictions[ref].loc[f.id].to_numpy(); ac=a==y; bc=pp==y
        paired.append(dict(id=k,anchor=ref,n=len(y),both_correct=int((ac&bc).sum()),anchor_only_correct=int((ac&~bc).sum()),challenger_only_correct=int((~ac&bc).sum()),both_wrong=int((~ac&~bc).sum()),prediction_disagreement=int((a!=pp).sum()),macro_delta=r['metrics']['macro']-by[ref]['metrics']['macro']))
        q=dict(id=k,task=t,macro=r['metrics']['macro'],weighted=r['metrics']['weighted'],accuracy=r['metrics']['accuracy'],macro_pass=r['metrics']['macro']>=.72)
        if t=='EU':
            rr,m=conditional(frame,g,p[k],r4.GATE+'+'+k); cond.append(m); outcomes[k]=rr.set_index('id'); truth=frame.urgency.to_numpy(); actual=truth=='0'; e2e=serving&(p[k]=='0')
            oracle=binary(truth[scope],p[k][scope],'0'); end=binary(actual,e2e,True)
            raw=score0[k].loc[frame.id].to_numpy(float); require(np.isfinite(raw[union]).all(),'Missing union scores')
            q.update(oracle=oracle,end_to_end=end,gate_lost_u0=int((actual&~serving).sum()),oracle_ap=float(average_precision_score(actual[scope],raw[scope])),serving_ranking_ap_full_positive_denominator=float(average_precision_score(actual[serving],raw[serving])*actual[serving].sum()/actual.sum()),conditional_macro=m['outcome']['macro'],recalls_pass=oracle['recall']>=.8 and end['recall']>=.8,guardrails_pass=oracle['precision'] is not None and oracle['precision']>=.4 and oracle['false_positive_rate']<=.15)
            q['all_urgency_targets_pass']=q['macro_pass'] and q['recalls_pass']
        target.append(q)
    for ck in (k for k in ids if by[k]['spec']['task']=='EC'):
        for uk,rr in outcomes.items():
            x=rr.loc[cat.id]; _,m=joint_rows(cat.id,cat.category,predictions[ck].loc[cat.id],x.true_outcome,x.predicted_outcome,ck+'+'+r4.GATE+'+'+uk)
            joint.append(dict(category=ck,urgency=uk,**m))
    return dict(targets=target,paired=paired,conditional=cond,joint=joint)
