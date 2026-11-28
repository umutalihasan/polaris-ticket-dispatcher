"""R2: bounded Endava-only sparse research. Historical modules remain immutable."""
from dataclasses import asdict, dataclass
from pathlib import Path
from time import perf_counter
import io
import hashlib
import json
import warnings
import re

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import issparse
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.pipeline import Pipeline, FeatureUnion, make_pipeline
from sklearn.preprocessing import Normalizer

from src.ml.baseline96 import ROOT, PINS, LABELS, safe, require, digest, read_json, read_csv, write_json, new_run
from src.ml.profiles import ENDAVA, select_scope
from src.ml.optimization import Candidate, CONFIG, TextInput, pipeline_factory, task_metrics, rank, pareto, combination_metrics
from src.ml.optimization_runs import prediction_file, relpath, finish
from src.ml.shortlist_opt10 import audit_normalization, aligned_oof
from src.ml.resource_profile import supervised
from src.ml.cv_protocol import TASKS

POLICY='endava-r2-sparse-v1'
ANCHORS={'EC':'EC-F04-W03-R02-M00-N00','EU':'EU-F05-W03-R00-M00-N00'}
GATE='ET-F03-W04-R00-M01-N00'
SOURCES=('src/ml/research_r2.py','scripts/run_praktikum09_r2.py','configs/praktikum09-r2.json','scripts/run_praktikum09_r1.py','src/ml/shortlist_opt10.py','scripts/run_praktikum09_opt10.py')

@dataclass(frozen=True)
class ResearchCandidate:
    task: str
    feature: str
    weight: str='W03'
    reg: str='R00'
    model: str='M00'
    norm: str='N00'

    def __post_init__(self):
        require(self.task in ('EC','EU') and self.feature in MATRIX[self.task], 'Unapproved R2 feature')
        require((self.weight,self.reg,self.model,self.norm)==('W03','R02' if self.task=='EC' else 'R00','M00','N00'),'Unapproved R2 parameters')

    @property
    def id(self): return 'R2-'+self.task+self.feature

    def fingerprint(self,provenance,plan_hash):
        return hashlib.sha256(json.dumps(dict(policy=POLICY,candidate=asdict(self),branches=MATRIX[self.task][self.feature],provenance=provenance,fold_plan=plan_hash),sort_keys=True,separators=(',',':')).encode()).hexdigest()

# Each branch: field, kind, vocabulary cap, multiplier. No final union normalization.
MATRIX={
 'EC':{'01':[['subject','word',30000,.5],['body','word',60000,1.]],
       '02':[['subject','word',30000,2.],['body','word',60000,1.]],
       '03':[['subject','word',30000,1.],['body','word',60000,1.],['join','char',70000,.5]]},
 'EU':{'01':[['subject','word',30000,1.],['body','word',60000,1.]],
       '02':[['join','char',100000,1.]],
       '03':[['subject','word',30000,2.],['body','word',60000,1.]],
       '04':[['join','count',60000,1.],['join','char',100000,1.]]}}
R2_CONFIG=dict(policy=POLICY,matrix=MATRIX,folds=3,max_configs=7,max_cv_fits=21,weight='W03',regularization={'EC':'R02','EU':'R00'},model='M00',norm='N00',threads=1,timeout_seconds=180,rss_limit_bytes=2*1024**3,max_features=160000,min_df=2)

def candidates():
    return [ResearchCandidate(t,f,reg=R2_CONFIG['regularization'][t]) for t in MATRIX for f in MATRIX[t]]


def feature_factory(c):
    branches=[]; weights={}
    for i,(field,kind,cap,w) in enumerate(MATRIX[c.task][c.feature]):
        if kind=='char': v=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),min_df=2,max_features=cap)
        elif kind=='count': v=make_pipeline(CountVectorizer(ngram_range=(1,2),min_df=2,max_features=cap),Normalizer())
        else: v=TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=cap)
        name=f'branch{i}'; branches.append((name,make_pipeline(TextInput(field,c.norm),v))); weights[name]=w
    require(sum(x[2] for x in MATRIX[c.task][c.feature])<=160000,'R2 feature budget')
    return branches[0][1] if len(branches)==1 else FeatureUnion(branches,transformer_weights=weights,n_jobs=1)


def research_pipeline(c,y):
    # Reuse unchanged historical LR and partial sample-weight implementation.
    model,kwargs,weights=pipeline_factory(Candidate(c.task,'F04' if c.task=='EC' else 'F05',c.weight,c.reg,c.model,c.norm),y)
    model.set_params(features=feature_factory(c))
    return model,kwargs,weights


def fit_worker(candidate, task, train, evaluation):
    """Frames restricted by caller to train/evaluation and approved fields; no filesystem data reads."""
    scoped,_=select_scope(train,task)
    y=scoped[task.task_id].to_numpy()
    require(set(y)==set(task.eligible_labels), 'Missing train class')
    x=scoped[['subject','text']]; v=evaluation[['subject','text']]
    model, kwargs, weights=research_pipeline(candidate,y)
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
    return dict(predictions=pred.tolist(), confidence=confidence, scores=scores.tolist(), classes=classes, score_semantics=semantics,
                weights=weights, resources=dict(fit_seconds=fit_time,batch_seconds=batch,feature_count=matrix.shape[1],
                matrix_density=matrix.nnz/(matrix.shape[0]*matrix.shape[1]),zero_vectors=int((matrix.getnnz(axis=1)==0).sum()),
                single_n=len(times),single_ms={f'p{p}':float(np.percentile(times,p)) for p in (50,95,99)},serialized_bytes=buffer.tell(),convergence_warning=False))


def run_candidate(root,out,c,task,frame,plan,plan_hash,prov):
    dest=out/'candidates'/c.id; dest.mkdir(parents=True,exist_ok=False)
    row=dict(id=c.id,spec=asdict(c),fingerprint=c.fingerprint(prov,plan_hash),run=relpath(root,out),status='failed',attempted_fits=0)
    preds=[]; resources=[]; fold_metrics=[]; weights=[]
    for i in range(3):
        tr=frame.loc[plan.fold.ne(i).to_numpy()]; ev=frame.loc[plan.fold.eq(i).to_numpy()]
        cols=['id','subject','text',task.task_id]+([task.scope[0]] if task.scope else [])
        row['attempted_fits']+=1
        status,value,monitor=supervised(fit_worker,(c,task,tr[cols],ev[cols]),CONFIG['timeout_seconds'],CONFIG['rss_limit_bytes'])
        if status!='ok':
            row.update(failure=value,failed_fold=i); resources.append(dict(fold=i,status=status,**monitor)); break
        d=prediction_file(dest,ev,value,i); preds.append(d)
        scoped,_=select_scope(ev,task)
        p=d.set_index('id').loc[scoped.id,'predicted']; require(set(p)<=set(task.eligible_labels),'Unexpected label')
        fold_metrics.append(dict(fold=i,**task_metrics(c.task,scoped[task.task_id],p)))
        resources.append(dict(fold=i,status=status,**value['resources'],**monitor)); weights.append(dict(fold=i,weights=value['weights']))
    for name,value in [('resources',resources),('fold_metrics',fold_metrics),('weights',weights)]: write_json(dest/(name+'.json'),value)
    if len(fold_metrics)==3:
        d=pd.concat(preds,ignore_index=True); require(d.id.is_unique and set(d.id)==set(frame.id),'OOF incomplete')
        d=d.set_index('id').loc[frame.id].reset_index(); require(d.fold.tolist()==plan.fold.tolist(),'OOF fold mismatch')
        scoped,_=select_scope(frame,task); m=task_metrics(c.task,scoped[task.task_id],d.set_index('id').loc[scoped.id,'predicted'])
        macro=[x['macro'] for x in fold_metrics]; peaks=[r['peak_rss_bytes'] for r in resources]
        row.update(status='completed',metrics=m,fold_summary=dict(macro_mean=float(np.mean(macro)),macro_std=float(np.std(macro)),macro_min=min(macro)),resources=dict(peak_rss_bytes=max(peaks) if all(x is not None for x in peaks) else None,p95_ms=max(r['single_ms']['p95'] for r in resources),serialized_bytes=max(r['serialized_bytes'] for r in resources),fit_seconds=sum(r['fit_seconds'] for r in resources)))
        d.to_csv(dest/'predictions.csv',index=False,encoding='utf-8')
    write_json(dest/'candidate.json',row); return row


def verify_r1(root,ref,previous,preview,rows):
    require(isinstance(ref,str) and re.fullmatch(r'runs/p097r1-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}',ref),'Invalid R1 reference')
    out=safe(root,ref); m=read_json(safe(out,'manifest.json'))
    require(m['status']=='completed' and m['deployable'] is False and read_json(safe(out,'status.json'))=={'status':'completed'},'Incomplete R1')
    require(set(m['files'])=={'metadata.json','diagnostics.json'} and {p.name for p in out.iterdir()}=={'metadata.json','diagnostics.json','status.json','manifest.json'},'R1 file set')
    for name,h in m['files'].items(): require(digest(safe(out,name))==h,'R1 digest mismatch: '+name)
    meta=read_json(safe(out,'metadata.json')); d=read_json(safe(out,'diagnostics.json')); e=preview['evidence']
    require(meta['policy']=='endava-r1-diagnostics-v1' and meta['source_run']==previous and meta['source_manifest_sha256']==e['source_manifest_sha256'],'R1 source mismatch')
    require(meta['policy_sha256']==digest(safe(root,'scripts/run_praktikum09_r1.py')) and meta['fold_hashes']==e['fold_hashes'] and meta['train_sha256']=={ENDAVA:PINS[ENDAVA]['train']},'R1 provenance mismatch')
    require(meta['verified_oof_candidates']==81 and meta['new_cv_fits']==0 and meta['validation_read'] is False and meta['final_test_read'] is False and meta['deployable'] is False,'R1 scope mismatch')
    for t in ANCHORS: require(d[t]['anchor']==ANCHORS[t] and d[t]['scope_n']=={'EC':33986,'EU':9713}[t] and d[t]['errors']=={'EC':4478,'EU':4078}[t],'R1 anchor mismatch')
    expected={r['id']:digest(safe(root,r['run']+'/candidates/'+r['id']+'/predictions.csv')) for r in rows if r['spec']['task'] in ANCHORS or r['id']==GATE}
    require(meta['source_prediction_sha256']==expected,'R1 prediction provenance mismatch')
    return digest(safe(out,'manifest.json'))


def prepare(root,previous,r1):
    require(read_json(safe(root,'configs/praktikum09-r2.json'))==R2_CONFIG,'R2 config mismatch')
    require(CONFIG['timeout_seconds']==180 and CONFIG['rss_limit_bytes']==2*1024**3,'Legacy resource contract changed')
    preview,rows,meta,frames,plans,registry=audit_normalization(previous,root)
    r1hash=verify_r1(root,r1,previous,preview,rows)
    require(set(preview['evidence']['excluded_ids'])=={'EC-F04-W03-R02-M00-N01','EU-F05-W03-R00-M00-N01'},'R2 reference equivalence changed')
    prov=dict(legacy=meta['provenance'],legacy_manifest=preview['evidence']['source_manifest_sha256'],r1_manifest=r1hash,source_sha256={p:digest(safe(root,p)) for p in SOURCES})
    hashes=preview['evidence']['fold_hashes']; specs=candidates(); require(len(specs)==7 and len({c.id for c in specs})==7,'R2 budget')
    info=dict(policy=POLICY,source_run=previous,r1_run=r1,provenance=prov,fold_hashes=hashes,planned_configs=7,max_new_cv_fits=21,validation_read=False,final_test_read=False,deployable=False)
    return info,rows,frames,plans,registry,specs


def comparisons(root,old,new,frames,plans,registry):
    frame=frames[ENDAVA]; plan=plans[ENDAVA]; byid={r['id']:r for r in old+new}; pred={}; results=[]
    for key in list(ANCHORS.values())+[GATE]+[r['id'] for r in new if r['status']=='completed']:
        r=byid[key]; t=r['spec']['task']; pred[key],_=aligned_oof(root,r,plan,LABELS[TASKS[t][1]])
    for r in new:
        if r['status']!='completed': continue
        t=r['spec']['task']; target=TASKS[t][1]; scoped,_=select_scope(frame,registry[ENDAVA,target]); y=scoped.set_index('id')[target]; a=pred[ANCHORS[t]].loc[y.index]; b=pred[r['id']].loc[y.index]; ac=a.eq(y); bc=b.eq(y)
        require(task_metrics(t,y,b)==r['metrics'],'R2 OOF metrics mismatch')
        results.append(dict(id=r['id'],anchor=ANCHORS[t],n=len(y),both_correct=int((ac&bc).sum()),anchor_only_correct=int((ac&~bc).sum()),challenger_only_correct=int((~ac&bc).sum()),both_wrong=int((~ac&~bc).sum()),prediction_disagreement=int(a.ne(b).sum()),macro_delta=r['metrics']['macro']-byid[ANCHORS[t]]['metrics']['macro'],weighted_delta=r['metrics']['weighted']-byid[ANCHORS[t]]['metrics']['weighted']))
    # Isolate each new task against the unchanged other anchor and gate.
    selected=[byid[k] for k in list(ANCHORS.values())+[GATE]]
    cond,joint=combination_metrics(frames,selected,pred,registry)
    for r in new:
        if r['status']!='completed': continue
        other='EU' if r['spec']['task']=='EC' else 'EC'
        cc,jj=combination_metrics(frames,[r,byid[ANCHORS[other]],byid[GATE]],pred,registry)
        if r['spec']['task']=='EU': cond+=cc
        joint+=jj
    return results,cond,joint


def run(previous,r1,root=ROOT,preflight=False):
    root=Path(root).resolve(); info,old,frames,plans,registry,specs=prepare(root,previous,r1)
    if preflight: return info
    # One exclusive claim for this approved historical source, even if an attempt fails.
    claim=safe(root,'runs/p097r2-claims'); claim.mkdir(exist_ok=True)
    key=info['provenance']['legacy_manifest']; lock=safe(claim,key+'.lock')
    with lock.open('x',encoding='utf-8') as f: f.write(r1+'\n')
    out=new_run(root,'runs','p097r2'); rows=[]
    try:
        write_json(out/'metadata.json',info)
        for c in specs:
            require(sum(r['attempted_fits'] for r in rows)+3<=21,'R2 fit budget')
            print('FIT:',c.id,flush=True)
            r=run_candidate(root,out,c,registry[ENDAVA,TASKS[c.task][1]],frames[ENDAVA],plans[ENDAVA],info['fold_hashes'][ENDAVA],info['provenance']); rows.append(r)
            print(r['status'],c.id,flush=True)
        paired,cond,joint=comparisons(root,old,rows,frames,plans,registry)
        ranking=[]; front=[]
        excluded={'EC-F04-W03-R02-M00-N01','EU-F05-W03-R00-M00-N01'}
        for t in ANCHORS:
            pool=[r for r in old+rows if r['spec']['task']==t and r['id'] not in excluded]
            for i,r in enumerate(rank(pool),1): ranking.append(dict(task=t,rank=i,id=r['id'],macro=r['metrics']['macro'],weighted=r['metrics']['weighted'],**r['resources']))
            front.extend(dict(task=t,id=r['id']) for r in pareto(pool))
        pd.DataFrame(ranking).to_csv(out/'ranking.csv',index=False); pd.DataFrame(front).to_csv(out/'pareto_frontier.csv',index=False)
        write_json(out/'registry.json',rows); write_json(out/'paired_metrics.json',paired); write_json(out/'conditional_metrics.json',cond); write_json(out/'joint_metrics.json',joint)
        info.update(attempted_fits=sum(r['attempted_fits'] for r in rows),completed_configs=sum(r['status']=='completed' for r in rows),failed_configs=sum(r['status']!='completed' for r in rows)); write_json(out/'metadata.json',info); finish(out)
    except BaseException:
        write_json(out/'status.json',{'status':'failed'}); raise
    return out
