"""Шесть обязательных текстовых baseline. Без оптимизации и final split."""
import hashlib
import json
import math
import os
import platform
import subprocess
import warnings
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import issparse
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import confusion_matrix
from threadpoolctl import threadpool_limits

from src.ml.classifiers import make_text_classifier
from src.ml.classification_metrics import classification_metrics
from src.ml.evaluation import score
from src.ml.profiles import POLARIS, ENDAVA, tasks, select_scope
from src.text import combine_text

ROOT = Path(__file__).resolve().parents[2]
EBASE = 'data/external/endava-real'
PINS = {
    POLARIS: {'train': '5961d63c3b532e8a28c0748a8def9b3f03d9cc7349435c0750ba9da44a639e8d',
              'validation': '2c44d23ba97bd6f9d64faba81c92ce4b4116503c10be1c234266c8f8f146dfcd'},
    ENDAVA: {'train': '4f493b1f2d95b5420fc14d72b463a2ff3bef3c780adfe812fba89248991357d9',
             'validation': 'b3d2dd6241444effbc1fd2ea062829ad4296a74a9ca9646f6dd84c0e3645b054'},
}
SPECS = {POLARIS: [('priority', 'P01', 'P02', 16153, 4000)],
         ENDAVA: [('ticket_type', 'T01', 'T02', 33995, 9704), ('urgency', 'U01', 'U02', 9713, 2763)]}
LABELS = {'department': ['kb_autoresolve','engineering','sales_success','retention','security_incident'],
          'priority': ['low','medium','high','critical'], 'ticket_type': ['0','1'], 'urgency': ['0','1','2'],
          'category': ['1','3','4','5','6','7','8','9','11','12']}
OUTCOMES = ['U0','U1','U2','N/A']
REFS = {'frequency': 'runs/p09-frequency-20261126T091341Z-45852df7',
        'department': 'runs/p09-department-20261126T091344Z-872dfc04',
        'endava': EBASE+'/runs/e09-20261126T091357Z-3c14fabf'}
CONFIG = {'version': '1.0.0', 'preprocessing': 'text-join-v1', 'features': ['subject','text'],
          'seed': 42, 'max_iter': 500, 'threads': 1, 'candidates': ['P01','P02','T01','T02','U01','U02'],
          'reference_runs': REFS, 'development_sha256': PINS}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def safe(root, rel):
    """No symlink, junction or other reparse point in a relative path."""
    root = Path(root).resolve(strict=True)
    rel = Path(rel)
    require(not rel.is_absolute() and '..' not in rel.parts and bool(rel.parts), 'Unsafe path')
    p = root
    for part in rel.parts:
        p = p / part
        require(not p.is_symlink() and not getattr(p, 'is_junction', lambda: False)(), 'Link forbidden: '+str(rel))
        if p.exists():
            st = p.lstat()
            require(not getattr(st, 'st_file_attributes', 0) & 0x400, 'Reparse point forbidden')
            if p.is_file(): require(st.st_nlink==1, 'Hard-linked file forbidden')
    require(p.resolve() == p, 'Redirected path')
    return p


def digest(path):
    require(path.is_file(), 'Missing file: '+path.name)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def read_csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding='utf-8-sig')


def texts(frame):
    return pd.Series([combine_text(a,b) for a,b in zip(frame.subject,frame.text,strict=True)], index=frame.index, dtype=str)


def check_config(root):
    actual = read_json(safe(root,'configs/praktikum09-baselines.json'))
    require(json.dumps(actual,sort_keys=True)==json.dumps(CONFIG,sort_keys=True), 'Baseline configuration mismatch')
    safe(root,'contracts/domain-profiles.json')
    for (profile,target), task in tasks(root).items():
        require(list(task.eligible_labels)==LABELS[target], 'Task labels changed')
    require(read_json(safe(root,'contracts/domain-profiles.json'))['preprocessing']=='text-join-v1', 'Preprocessing mismatch')


def load_profile(root, profile):
    require(profile in PINS, 'Unknown profile')
    check_config(root)
    base = 'data' if profile == POLARIS else EBASE+'/prepared'
    # Check both paths before opening either; never glob for data files.
    paths = {n:safe(root,base+'/'+n+'.csv') for n in ('train','validation')}
    for n,p in paths.items():
        require(p.is_file() and p.stat().st_nlink==1, 'Missing or hard-linked development file')
        require(digest(p)==PINS[profile][n], 'Pinned development hash mismatch: '+n)
    if profile == POLARIS:
        from src.ml.config import FrequencyConfig
        from src.ml.dataset import load_verified_splits
        safe(root,'contracts/taxonomy.json')
        cfg=FrequencyConfig.load(safe(root,'configs/praktikum09-frequency.json'))
        tr,va,classes,h=load_verified_splits(root,cfg)
        require(h==PINS[profile] and all(set(classes[k])==set(LABELS[k]) for k in classes), 'Polaris provenance mismatch')
    else:
        from src.ml.endava_data import load_development, EXPECTED
        safe(root,'configs/endava-real.json')
        meta=read_json(safe(root,base+'/metadata.json'))
        require(meta['config']==EXPECTED and {k:meta['splits'][k]['sha256'] for k in paths}==PINS[profile], 'Endava metadata mismatch')
        tr,va,_=load_development(root)
        for f in (tr,va):
            require(set(f.ticket_type)=={'0','1'} and ((f.ticket_type=='1')==(f.urgency=='3')).all(), 'Invalid conditional labels')
            require(set(f.loc[f.ticket_type=='0','urgency'])=={'0','1','2'}, 'Urgency labels changed')
    require((len(tr),len(va))==((16153,4000) if profile==POLARIS else (33995,9704)), 'Unexpected split size')
    return tr,va


def aligned(frame, truth, target, pred_col='predicted', actual_col='actual'):
    require(frame.id.is_unique and truth.id.is_unique and set(frame.id)==set(truth.id), 'Prediction ID mismatch')
    a=frame.set_index('id').loc[truth.id]
    require(a[actual_col].tolist()==truth[target].tolist(), 'Ground truth mismatch')
    require(set(a[pred_col])<=set(LABELS[target]), 'Unknown predicted label')
    return a[pred_col].to_numpy()


def diagnostics(y,p,labels):
    y,p=np.asarray(y),np.asarray(p)
    r=classification_metrics(y,p,labels)
    cm=confusion_matrix(y,p,labels=labels)
    per=[]
    for i,label in enumerate(labels):
        tp=int(cm[i,i]); fn=int(cm[i,:].sum())-tp; fp=int(cm[:,i].sum())-tp
        n=tp+fn; den=tp+fp
        # Wilson interval; nominal only, not independence proof.
        z=1.95996398454
        if n:
            q=tp/n; d=1+z*z/n; c=(q+z*z/(2*n))/d; h=z*math.sqrt(q*(1-q)/n+z*z/(4*n*n))/d
            interval=[max(0,c-h),min(1,c+h)]
        else: interval=None
        per.append(dict(label=label,tp=tp,fn=fn,fp=fp,support=n,precision=tp/den if den else None,
                        recall=tp/n if n else None,f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0,recall_wilson95=interval))
    return dict(**r,accuracy=float(np.mean(y==p)),n=len(y),labels=list(labels),confusion_matrix=cm.tolist(),per_class=per)


def binary(y,p,positive):
    y,p=np.asarray(y)==positive,np.asarray(p)==positive
    require(y.shape==p.shape and y.ndim==1 and len(y)>0, 'Binary alignment')
    tp,fn,fp,tn=[int(a.sum()) for a in (y&p,y&~p,~y&p,~y&~p)]
    return dict(tp=tp,fn=fn,fp=fp,tn=tn,recall=tp/(tp+fn) if tp+fn else None,
                precision=tp/(tp+fp) if tp+fp else None,false_positive_rate=fp/(fp+tn) if fp+tn else None,
                predicted_positive_n=tp+fp,predicted_positive_share=(tp+fp)/len(y))


def priority_extra(y,p):
    r=binary(y,p,'critical'); order={x:i for i,x in enumerate(LABELS['priority'])}
    a=np.array([order[x] for x in y]); b=np.array([order[x] for x in p])
    return dict(**r,under=int((b<a).sum()),over=int((b>a).sum()),
                critical_to_low=int(((a==3)&(b==0)).sum()),critical_to_medium=int(((a==3)&(b==1)).sum()))


def conditional(valid, type_pred, urgency_pred, chain):
    t=np.asarray(type_pred); u=np.asarray(urgency_pred); y=valid.ticket_type.to_numpy(); v=valid.urgency.to_numpy()
    require(len(y)==len(t)==len(u) and set(t)<={'0','1'} and set(u)<={'0','1','2'}, 'Invalid conditional predictions')
    require(set(y)<={'0','1'} and all((a=='1' and b=='3') or (a=='0' and b in ('0','1','2')) for a,b in zip(y,v,strict=True)), 'Invalid conditional truth')
    actual=np.where(y=='0',np.char.add('U',v.astype(str)),'N/A')
    pred=np.where(t=='0',np.char.add('U',u.astype(str)),'N/A')
    gate=binary(y,t,'0'); correct=int(((y=='0')&(t=='0')&(v==u)).sum())
    errors=gate['tp']-correct
    status=np.select([(y=='0')&(t=='0'),(y=='0')&(t=='1'),(y=='1')&(t=='0')],['TP','FN','FP'],default='TN')
    rows=pd.DataFrame(dict(id=valid.id.to_numpy(),chain=chain,true_type=y,predicted_type=t,
        true_urgency=np.where(y=='0',v,''),oracle_urgency_prediction=np.where(y=='0',u,''),
        conditional_urgency_prediction=np.where(t=='0',u,''),true_outcome=actual,predicted_outcome=pred,
        applicability_status=status,inference_status='offline_complete'))
    result=dict(chain=chain,gate=gate,correct_applicable=correct,wrong_urgency=errors,
                outcome=diagnostics(actual,pred,OUTCOMES),urgency_calls_simulated=gate['tp']+gate['fp'])
    require(correct+errors+gate['fn']==int((y=='0').sum()) and correct+gate['tn']==int((actual==pred).sum()),'Conditional invariant')
    return rows,result


def replay_metric(meta,target,method,y,p):
    matches=[m for m in meta['metrics'] if m['target']==target and m['method']==method]
    require(len(matches)==1,'Historical metric row missing or duplicate')
    row=score(target,method,y,p,LABELS[target]); old=matches[0]
    for k,v in row.items():
        if k in ('macro','weighted','recall') and v is not None:
            require(old[k] is not None and math.isclose(v,old[k],rel_tol=0,abs_tol=1e-12),'Historical metric mismatch: '+k)
        else: require(old[k]==v,'Historical metric mismatch: '+k)
    if 'accuracy' in old: require(math.isclose(old['accuracy'],float(np.mean(np.asarray(y)==p)),abs_tol=1e-12,rel_tol=0),'Historical accuracy mismatch')


def old_predictions(root,profile,tr,va):
    output={}; evidence={}
    keys=('frequency','department') if profile==POLARIS else ('endava',)
    for key in keys:
        base=REFS[key]; directory=safe(root,base)
        paths={n:safe(root,base+'/'+n) for n in ('status.json','metadata.json','predictions.csv','validation.csv')}
        require(read_json(paths['status.json'])['status']=='completed','Old run incomplete')
        meta=read_json(paths['metadata.json']); d=read_csv(paths['predictions.csv']); report=read_csv(paths['validation.csv'])
        require(not report.duplicated(['target','method']).any() and len(report)==len(meta['metrics']), 'Historical report mismatch')
        for m in meta['metrics']:
            rr=report[(report.target==m['target'])&(report.method==m['method'])]
            require(len(rr)==1,'Missing historical report row')
            for k in ('macro','weighted','n','tp','fn','fp','recall') + tuple(k for k in ('accuracy','train_n') if k in m):
                v=m[k]; raw=rr.iloc[0][k]
                require((v is None and raw=='') or (v is not None and raw!='' and math.isclose(float(raw),float(v),rel_tol=0,abs_tol=1e-12)), 'Historical CSV metric mismatch')
        require(len(d)==({'frequency':4000,'department':4000,'endava':41579}[key]), 'Unexpected historical row count')
        require(meta.get('run',meta.get('run_id'))==directory.name and meta.get('deployable') is False,'Old run identity mismatch')
        h=meta.get('dataset_sha256') if profile==POLARIS else meta.get('dev_split_hashes')
        require(h==PINS[profile], 'Old run fingerprint mismatch')
        source=meta.get('source_sha256') if profile==POLARIS else meta.get('source_hashes',{})
        require(source.get('src/ml/classification_metrics.py')=='d53132e50c1a286e97af9d6649862f036e89bd2f348d3cb60b2f321642707fe2','Historical shared metrics source mismatch')
        if key!='frequency':
            require(source.get('src/ml/classifiers.py')=='ab5eb00a46f6586edb2bf1e5e9d5972e3b04516b479344fa6ba0b8d87ea93eab','Historical classifier source mismatch')
        if profile==POLARIS:
            require(meta.get('stage')==('frequency_only' if key=='frequency' else 'department_comparison'),'Historical stage mismatch')
            require(meta.get('historical_commit')=='83ed27e0e541dc9db507c82d517fffcbba3ca981','Historical split commit mismatch')
            require(meta.get('holdout_read') is False,'Old run final access flag')
            targets=('department','priority') if key=='frequency' else ('department',)
            methods=('freq',) if key=='frequency' else ('freq','text','balanced')
        else:
            require(meta.get('dataset_id')=='endava-real-v1' and meta.get('endava_test_read') is False and meta.get('polaris_data_accessed') is False,'Old Endava identity mismatch')
            require(set(meta['category_eligible'])==set(LABELS['category']), 'Old category coverage mismatch')
            require(not d.duplicated(['id','target','method']).any(),'Duplicate historical key')
            targets=('category','ticket_type','urgency'); methods=('freq','text','balanced')
        for target in targets:
            scope=va.loc[va.ticket_type=='0'] if target=='urgency' else va
            for method in methods:
                if profile==ENDAVA and target!='category' and method!='freq': continue
                if profile==POLARIS:
                    p=aligned(d,scope,target,target+'_'+method,target)
                else:
                    p=aligned(d[(d.target==target)&(d.method==method)],scope,target)
                replay_metric(meta,target,method,scope[target],p)
                if method=='freq':
                    training=tr.loc[tr.ticket_type=='0'] if target=='urgency' else tr
                    if target=='category': training=training[training.category.isin(LABELS[target])]
                    require(set(p)=={sorted(training[target].mode().tolist())[0]},'Historical mode mismatch')
                name=target+'_'+method
                if name in output: require(np.array_equal(output[name],p),'Historical frequency conflict')
                output[name]=p
        evidence[key]=dict(run=base,sha256={n:digest(p) for n,p in paths.items()},legacy_manifest=False)
    return output,evidence


def analytic_controls(tr,va,target,labels):
    p=np.array([(va[target]==k).mean() for k in labels]); q=np.array([(tr[target]==k).mean() for k in labels])
    result={}
    for name,dist in [('uniform',np.full(len(labels),1/len(labels))),('stratified',q)]:
        f=np.divide(2*p*dist,p+dist,out=np.zeros_like(p),where=p+dist>0)
        result[name]=dict(macro=float(f.mean()),weighted=float(p@f),accuracy=float(p@dist),kind='expected_confusion_not_empirical')
    return result


def probability_check(prob,classes,p):
    require(prob.shape==(len(p),len(classes)) and np.isfinite(prob).all() and (prob>=0).all() and (prob<=1).all() and np.allclose(prob.sum(axis=1),1,atol=1e-8),'Invalid probabilities')
    require(len(set(classes))==len(classes) and np.array_equal(np.asarray(classes)[prob.argmax(axis=1)],p),'Probability class order / argmax mismatch')


def new_run(root, parent, prefix):
    name=prefix+'-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
    path=safe(root,parent+'/'+name); path.mkdir(parents=True,exist_ok=False)
    write_json(path/'status.json',{'status':'running'})
    return path


def complete(out):
    require(not (out/'run_manifest.json').exists(), 'Completed run immutable')
    # Manifest is the only completion authority, published last. No reuse of interrupted runs.
    files={p.relative_to(out).as_posix():digest(safe(out,p.relative_to(out))) for p in sorted(out.rglob('*')) if p.is_file() and p.name not in ('status.json','run_manifest.json')}
    required={'metadata.json','resolved_config.json'} | ({'joint_metrics.json','conditional_metrics.json','child-run-references.json','polaris-official/validation.csv','polaris-official/predictions.csv'} if 'joint_metrics.json' in files else {'predictions.csv','validation.csv','probabilities.csv','diagnostics.json'})
    require(required<=set(files),'Incomplete output files')
    tmp=out/'run_manifest.tmp'; write_json(tmp,dict(status='completed',files=files,deployable=False))
    write_json(out/'status.json',{'status':'completed'})
    os.replace(tmp,out/'run_manifest.json')


def verify_run(root, rel, suite=False):
    out=safe(root,rel); m=read_json(safe(root,rel+'/run_manifest.json'))
    require(m['status']=='completed' and m.get('deployable') is False and read_json(safe(root,rel+'/status.json'))['status']=='completed','Incomplete run')
    required={'metadata.json','resolved_config.json'} | ({'joint_metrics.json','conditional_metrics.json','child-run-references.json','polaris-official/validation.csv','polaris-official/predictions.csv'} if suite else {'predictions.csv','validation.csv','probabilities.csv','diagnostics.json'})
    require(required<=set(m['files']),'Manifest missing required files')
    for name,h in m['files'].items():
        require(digest(safe(root,rel+'/'+name))==h,'Run digest mismatch: '+name)
    return out


def factory_parameters():
    result={}
    for method,weight in [('text',None),('balanced','balanced')]:
        model=make_text_classifier(weight)
        result[method]={type(step).__name__: {k:(v if isinstance(v,(str,int,float,bool,type(None))) else repr(v)) for k,v in step.get_params().items()} for _,step in model.steps}
    return result


def provenance(root):
    for path in ('runs/p96-local-probe/predictions.csv',EBASE+'/runs/p96-local-probe/predictions.csv'):
        ignored=subprocess.run(['git','check-ignore','--no-index','-q',path],cwd=root).returncode
        require(ignored==0,'Local run output must be Git-ignored: '+path)
    files=['src/text.py','src/data_pipeline.py','src/ml/profiles.py','src/ml/classifiers.py','src/ml/classification_metrics.py','src/ml/evaluation.py','src/ml/dataset.py','src/ml/endava_data.py','src/ml/config.py','src/ml/baseline96.py','configs/praktikum09-baselines.json','contracts/domain-profiles.json','contracts/taxonomy.json','configs/praktikum09-frequency.json','configs/endava-real.json','requirements-lock.txt','scripts/run_praktikum09_priority.py','scripts/run_endava_conditional.py','scripts/evaluate_praktikum09_joint.py']
    return dict(source_sha256={f:digest(safe(root,f)) for f in files},git_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
                factory_parameters=factory_parameters(),environment={**{k:version(k) for k in ('numpy','pandas','scipy','scikit-learn','joblib','threadpoolctl')},'python':platform.python_version(),'platform':platform.platform()},threads=1)


def preflight(profile,root=ROOT):
    tr,va=load_profile(root,profile); _,refs=old_predictions(root,profile,tr,va)
    provenance(root)
    for target,_,_,nt,nv in SPECS[profile]:
        task=tasks(root)[profile,target]; a,sa=select_scope(tr,task); b,sb=select_scope(va,task)
        require(len(a)==nt and len(b)==nv and sa['unsupported_n']==sb['unsupported_n']==0 and set(a[target])==set(b[target])==set(LABELS[target]),'Scope mismatch')
    print(json.dumps(dict(profile=profile,train=len(tr),validation=len(va),reference_runs=list(refs),status='PREFLIGHT_OK_NO_FIT'),ensure_ascii=False,indent=2))


def fit_profile(profile,root=ROOT):
    tr,va=load_profile(root,profile); old,evidence=old_predictions(root,profile,tr,va); prov=provenance(root)
    spec=tasks(root)
    for target,_,_,nt,nv in SPECS[profile]:
        task=spec[profile,target]; a,sa=select_scope(tr,task); b,sb=select_scope(va,task)
        require(len(a)==nt and len(b)==nv and sa['unsupported_n']==sb['unsupported_n']==0 and set(a[target])==set(b[target])==set(LABELS[target]),'Scope mismatch')
    xva=texts(va); metrics=[]; details={}; predictions=[]; probabilities=[]; allpred={}; controls={}
    out=new_run(root,'runs' if profile==POLARIS else EBASE+'/runs','p09-priority' if profile==POLARIS else 'e09-conditional')
    try:
        (out/'models').mkdir()
        with threadpool_limits(limits=1):
            for target,first,second,nt,nv in SPECS[profile]:
                task=spec[profile,target]; a,sa=select_scope(tr,task); b,sb=select_scope(va,task)
                require(len(a)==nt and len(b)==nv and sa['unsupported_n']==sb['unsupported_n']==0,'Scope mismatch')
                labels=LABELS[target]; require(set(a[target])==set(b[target])==set(labels),'Support mismatch')
                xtr=texts(a); mask=va.id.isin(b.id).to_numpy()
                controls[target]=analytic_controls(a,b,target,labels)
                if target=='priority': controls[target]['always_critical']=diagnostics(b[target],np.repeat('critical',len(b)),labels) | {'critical':priority_extra(b[target],np.repeat('critical',len(b)))}
                if target=='ticket_type': controls[target]['always_type0']=binary(b[target],np.repeat('0',len(b)),'0')
                for candidate,method,weight in [(first,'text',None),(second,'balanced','balanced')]:
                    model=make_text_classifier(weight); start=perf_counter()
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter('always',ConvergenceWarning); model.fit(xtr,a[target])
                    fit=perf_counter()-start; start=perf_counter(); p=model.predict(xva); elapsed=perf_counter()-start
                    start=perf_counter(); prob=model.predict_proba(xva); probability_seconds=perf_counter()-start; classes=model.classes_.tolist(); require(set(classes)==set(labels),'Fitted class mismatch'); probability_check(prob,classes,p)
                    y=b[target].to_numpy(); sub=p[mask]; require(len(sub)==nv,'Oracle alignment')
                    row=score(target,method,y,sub,labels); row.update(candidate=candidate,accuracy=float(np.mean(y==sub)),train_n=nt); metrics.append(row)
                    d=diagnostics(y,sub,labels)
                    if target=='priority': d['critical']=priority_extra(y,sub)
                    if target=='ticket_type': d['applicability']=binary(y,sub,'0')
                    start=perf_counter(); z=model[0].transform(xva); transform_seconds=perf_counter()-start; require(issparse(z),'Dense features forbidden')
                    model_file=out/'models'/(candidate+'.joblib'); joblib.dump(model,model_file,compress=3)
                    # Reload only our own newly written artifact, never historical joblib.
                    restored=joblib.load(model_file); require(np.array_equal(restored.predict(xva.iloc[np.flatnonzero(mask)[:1]]),sub[:1]),'Artifact reload mismatch')
                    d.update(fit_seconds=fit,full_validation_predict_seconds=elapsed,full_validation_probability_seconds=probability_seconds,full_validation_transform_seconds=transform_seconds,full_validation_n=len(va),vocabulary_size=len(model[0].vocabulary_),validation_nnz=int(z.nnz),validation_zero_vectors=int((z.getnnz(axis=1)==0).sum()),artifact_bytes=model_file.stat().st_size,n_iter=model[-1].n_iter_.tolist(),convergence_warning=any(issubclass(w.category,ConvergenceWarning) for w in caught),peak_rss='NOT_MEASURED',classes=classes)
                    details[candidate]=d; allpred[candidate]=p
                    predictions.append(pd.DataFrame(dict(id=b.id.to_numpy(),target=target,method=method,candidate=candidate,actual=y,predicted=sub)))
                    probabilities.append(pd.DataFrame(dict(id=va.id.to_numpy(),candidate=candidate,target=target,**{f'p_{c}':prob[:,i] for i,c in enumerate(classes)},predicted=p,raw_class_probability=prob.max(axis=1),scope=np.where(mask,'standalone','offline_only'))))
                    del model,restored,z,prob
        pd.DataFrame(metrics).to_csv(out/'validation.csv',index=False); pd.concat(predictions,ignore_index=True).to_csv(out/'predictions.csv',index=False)
        pd.concat(probabilities,ignore_index=True).to_csv(out/'probabilities.csv',index=False)
        paired={}
        for target,a,b,_,_ in SPECS[profile]:
            scope=va[va.ticket_type=='0'] if target=='urgency' else va; mask=va.id.isin(scope.id).to_numpy(); y=scope[target].to_numpy(); p=allpred[a][mask]; q=allpred[b][mask]
            paired[target]=dict(corrected=int(((p!=y)&(q==y)).sum()),regressed=int(((p==y)&(q!=y)).sum()),changed=int((p!=q).sum()))
            pd.DataFrame(dict(id=scope.id.to_numpy(),actual=y,standard=p,balanced=q)).to_csv(out/(target+'-paired.csv'),index=False)
        write_json(out/'diagnostics.json',dict(candidates=details,analytic_controls=controls,paired=paired))
        if profile==ENDAVA:
            chains=[]; chain_metrics=[]
            for k,t,u in [('G00',old['ticket_type_freq'],np.repeat('1',len(va))),('G01',allpred['T01'],allpred['U01']),('G02',allpred['T01'],allpred['U02']),('G03',allpred['T02'],allpred['U01']),('G04',allpred['T02'],allpred['U02'])]:
                if k=='G00': u=np.repeat(old['urgency_freq'][0],len(va))
                f,m=conditional(va,t,u,k); chains.append(f); chain_metrics.append(m)
            pd.concat(chains,ignore_index=True).to_csv(out/'conditional_predictions.csv',index=False); write_json(out/'conditional_metrics.json',chain_metrics)
        write_json(out/'resolved_config.json',CONFIG)
        write_json(out/'metadata.json',dict(profile_id=profile,run=out.name,development_sha256=PINS[profile],reference_evidence=evidence,metrics=metrics,deployable=False,holdout_read=False,endava_test_read=False,**prov))
        complete(out)
    except BaseException:
        write_json(out/'status.json',{'status':'failed'}); raise
    print(json.dumps(dict(run=out.relative_to(root).as_posix(),metrics=metrics),ensure_ascii=False,indent=2))
    return out


def joint_rows(ids, actual_a,pred_a,actual_b,pred_b,name):
    a,b,c,d=map(np.asarray,(actual_a,pred_a,actual_b,pred_b))
    require(len(ids)==len(a)==len(b)==len(c)==len(d) and len(ids)>0 and len(set(ids))==len(ids),'Joint alignment')
    left=a==b; right=c==d; both=left&right
    return pd.DataFrame(dict(id=ids,combination=name,left_correct=left,right_correct=right,joint_correct=both)),dict(combination=name,n=len(ids),correct=int(both.sum()),accuracy=float(both.mean()),left_only=int((left&~right).sum()),right_only=int((~left&right).sum()),both_wrong=int((~left&~right).sum()))


def new_predictions(root,rel,profile,va,evidence):
    parent='runs/' if profile==POLARIS else EBASE+'/runs/'
    prefix='p09-priority-' if profile==POLARIS else 'e09-conditional-'
    require(rel.startswith(parent+prefix) and '/' not in rel[len(parent):] and '\\' not in rel,'Unexpected run location')
    out=verify_run(root,rel); meta=read_json(out/'metadata.json')
    require(meta['profile_id']==profile and meta['run']==out.name and meta['development_sha256']==PINS[profile] and meta['reference_evidence']==evidence and meta['deployable'] is False,'New run provenance mismatch')
    require(read_json(out/'resolved_config.json')==CONFIG,'New run config mismatch')
    d=read_csv(out/'predictions.csv'); probs=read_csv(out/'probabilities.csv'); result={}; full={}
    require(not d.duplicated(['id','candidate']).any() and not probs.duplicated(['id','candidate']).any(),'Duplicate candidate predictions')
    expected={x for _,a,b,_,_ in SPECS[profile] for x in (a,b)}
    require(set(d.candidate)==set(probs.candidate)==expected,'Unexpected candidate set')
    for target,a,b,_,_ in SPECS[profile]:
        scope=va[va.ticket_type=='0'] if target=='urgency' else va
        for candidate,method in [(a,'text'),(b,'balanced')]:
            p=d[d.candidate==candidate]; q=probs[probs.candidate==candidate]
            require(set(p.target)==set(q.target)=={target} and set(p.method)=={method},'Candidate target mismatch')
            result[candidate]=aligned(p,scope,target)
            replay_metric(meta,target,method,scope[target],result[candidate])
            require(set(q.id)==set(va.id),'Full probability ID mismatch'); q=q.set_index('id').loc[va.id]
            classes=read_json(out/'diagnostics.json')['candidates'][candidate]['classes']; require(set(classes)==set(LABELS[target]),'Probability labels mismatch')
            matrix=q[['p_'+c for c in classes]].to_numpy(dtype=float)
            probability_check(matrix,classes,q.predicted.to_numpy())
            require(np.allclose(q.raw_class_probability.astype(float),matrix.max(axis=1),atol=1e-12,rtol=0),'Raw score mismatch')
            mask=va.id.isin(scope.id).to_numpy(); require(np.array_equal(q.predicted.to_numpy()[mask],result[candidate]),'Probability prediction mismatch')
            require(q.scope.tolist()==np.where(mask,'standalone','offline_only').tolist(),'Probability scope mismatch')
            full[candidate]=q.predicted.to_numpy()
    return result,full,meta


def aggregate(polaris_run,endava_run,root=ROOT):
    # No fitting. Both development scopes checked independently; no cross-profile ID join.
    pt,pv=load_profile(root,POLARIS); et,ev=load_profile(root,ENDAVA)
    po,pe=old_predictions(root,POLARIS,pt,pv); eo,ee=old_predictions(root,ENDAVA,et,ev)
    pn,_,pm=new_predictions(root,polaris_run,POLARIS,pv,pe); en,ef,em=new_predictions(root,endava_run,ENDAVA,ev,ee)
    official=pv[['id','department','priority']].copy()
    for k in ('department_freq','priority_freq','department_text'): official[k]=po[k]
    official['priority_text']=pn['P01']; official['priority_balanced']=pn['P02']
    rows=[]
    for target,method in [('department','freq'),('department','text'),('priority','freq'),('priority','text'),('priority','balanced')]:
        rows.append(score(target,method,official[target],official[target+'_'+method],LABELS[target]))
    joints=[]; stats=[]
    def add(profile,ids,aa,ap,ba,bp,key):
        f,m=joint_rows(ids,aa,ap,ba,bp,key); f.insert(0,'profile_id',profile); m['profile_id']=profile; joints.append(f); stats.append(m)
    add(POLARIS,pv.id,pv.department,po['department_freq'],pv.priority,po['priority_freq'],'D00+P00')
    for name,method in [('D01','text'),('D02','balanced')]:
        for candidate in ('P01','P02'): add(POLARIS,pv.id,pv.department,po['department_'+method],pv.priority,pn[candidate],name+'+'+candidate)
    chain_specs=[('G00',eo['ticket_type_freq'],np.repeat(eo['urgency_freq'][0],len(ev))),('G01',ef['T01'],ef['U01']),('G02',ef['T01'],ef['U02']),('G03',ef['T02'],ef['U01']),('G04',ef['T02'],ef['U02'])]
    chain_frames=[]; chain_metrics=[]
    for key,t,u in chain_specs:
        f,m=conditional(ev,t,u,key); chain_frames.append(f); chain_metrics.append(m)
        for name,method in ([('E00','freq')] if key=='G00' else [('E01','text'),('E02','balanced')]):
            add(ENDAVA,ev.id,ev.category,eo['category_'+method],f.true_outcome,f.predicted_outcome,name+'+'+key)
    require(len(stats)==14,'Joint coverage mismatch')
    out=new_run(root,'runs','p09-baseline-suite')
    try:
        (out/'polaris-official').mkdir()
        official.to_csv(out/'polaris-official/predictions.csv',index=False); pd.DataFrame(rows).to_csv(out/'polaris-official/validation.csv',index=False)
        # Preserve actual error examples by ID and labels; no customer text in exported evidence.
        errors=official.loc[official.priority!=official.priority_text,['id','priority','priority_text','priority_balanced']]
        errors.to_csv(out/'polaris-official/priority-errors.csv',index=False)
        pd.concat(joints,ignore_index=True).to_csv(out/'joint_predictions.csv',index=False); write_json(out/'joint_metrics.json',stats)
        pd.concat(chain_frames,ignore_index=True).to_csv(out/'conditional_predictions.csv',index=False); write_json(out/'conditional_metrics.json',chain_metrics)
        write_json(out/'child-run-references.json',dict(polaris=polaris_run,endava=endava_run,reference_evidence={**pe,**ee},child_manifests={r:digest(safe(root,r+'/run_manifest.json')) for r in (polaris_run,endava_run)}))
        write_json(out/'metadata.json',dict(run=out.name,kind='derived_evaluation_only',development_sha256=PINS,deployable=False,holdout_read=False,endava_test_read=False,**provenance(root)))
        write_json(out/'resolved_config.json',CONFIG); complete(out)
    except BaseException:
        write_json(out/'status.json',{'status':'failed'}); raise
    print(json.dumps(dict(run=out.relative_to(root).as_posix(),joint=stats),ensure_ascii=False,indent=2)); return out
