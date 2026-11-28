"""R6.3 bounded execution with separate preflight and exclusive fit claim."""
import argparse
import json
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from src.ml import research_r4 as r4
from src.ml import research_r6_asymmetric_run as impl
from src.ml.research_r6_asymmetric import CANDIDATES, OUTER_FITS
from src.ml.research_r6_preflight import require, safe, digest, load, verified, manifest, policy, train_index, folds_index, registry_summary
from src.ml.research_r6_preflight_fix import score_inventory
from src.ml.profiles import tasks, select_scope, ENDAVA
from src.ml.cv_protocol import TASKS
from src.ml.optimization_runs import provenance, finish
from scripts.run_praktikum09_r6_decision import FIX,FIX_SHA

ROOT=Path(__file__).resolve().parents[1]
CONFIG='configs/praktikum09-r6-asymmetric-run.json'
R61='runs/p097r6decision-20261127T133357Z-31b960e5'
R4='runs/p097r4-20261127T082851Z-71d5ebd9'
CACHE='runs/p097r3cache-20261127T071944Z-680a154c'
NEW_SOURCES=(CONFIG,'src/ml/research_r6_asymmetric_run.py','scripts/run_praktikum09_r6_asymmetric.py')


def prepare(root,c,p):
    policy(c)
    require(p['policy']=='endava-r6-3-asymmetric-v1' and p['outer_fit_budget']==OUTER_FITS==18 and p['reserve_not_authorized']==6 and p['deferred_inner_fit_budget']==24,'budget drift')
    require(p['candidates']==[dict(id=x.id,task=x.task,anchor=x.anchor,factors=dict(x.factors)) for x in CANDIDATES],'candidate drift')
    require(p['decisions']==['OPT-76','OPT-77','OPT-78','OPT-79'],'decision drift')
    for n,h in p['pins'].items(): verified(root,n,h)
    historical={run:manifest(root,run,h) for run,h in c['runs'].items()}
    f1=manifest(root,R61,p['r61_manifest_sha256']); report=load(verified(root,R61+'/report.json',f1['report.json']))
    f0=manifest(root,FIX,FIX_SHA); fix=load(verified(root,FIX+'/report.json',f0['report.json']))
    require(report['status']=='exploratory_not_nested_verified' and report['preflight_manifest_sha256']==FIX_SHA and report['train_sha256']==c['train_sha256'] and report['fold_sha256']==c['fold_sha256'],'R6.1 provenance')
    require(not any(report[k] for k in ('new_cv_fits','new_benchmark_fits','real_data_training','validation_read','final_test_read','freeze_authorized','deployable')),'R6.1 scope')
    require(fix['result']['eligible_for_r6_1_review'] and fix['result']['active_oracle_score_verified']==8 and fix['result']['active_urgency_serving_verified']==5,'R6.0 verification')
    require(provenance(root)['environment']==load(safe(root,R4+'/metadata.json'))['cpu_environment'],'CPU environment differs from R4')
    train_path=verified(root,c['train_path'],c['train_sha256']); truth=train_index(train_path,c)
    folds,groups=folds_index(verified(root,c['fold_path'],c['fold_sha256']),truth)
    frame=pd.read_csv(train_path,dtype=str,keep_default_na=False,encoding='utf-8-sig'); require(frame.id.tolist()==list(truth),'Train order mismatch')
    plan=pd.DataFrame({'id':frame.id,'fold':[folds[i] for i in frame.id]})
    registry=tasks(root); byid={r['id']:r for r in load(safe(root,c['registry_run']+'/registry.json'))}; registry_summary(list(byid.values()),c)
    require(len(byid)==104 and len(frame)==33995 and groups==32443,'historical scope')
    preds={}; scores={}; rows=[]
    def inspect(k,serv=None):
        r=byid[k]; run=r['run']; name='candidates/'+k+'/predictions.csv'; record='candidates/'+k+'/candidate.json'; files=historical[run]
        raw=load(verified(root,run+'/'+record,files[record])); require(all(raw[a]==r[a] for a in ('id','spec','metrics','fingerprint','run','status')),'candidate parity')
        path=verified(root,run+'/'+name,files[name]); audit,aligned=score_inventory(path,r,truth,folds,c,serv)
        require(audit['confusion_matrix_parity'],'anchor matrix mismatch')
        df=pd.read_csv(path,dtype={'id':str,'predicted':str}).set_index('id').loc[frame.id]
        require(df.predicted.tolist()==[aligned[i] for i in frame.id],'hard label mismatch')
        if k!=c['gate']:
            require(audit['oracle_scores_usable'] and (serv is None or audit['serving_scores_usable']),'anchor score mismatch')
            rows.append(r); preds[k]=df.predicted
            if serv is not None: scores[k]=df.score_0
        return df.predicted
    gate=inspect(c['gate']); serv=set(gate.index[gate=='0']); require(len(serv)==9663 and sum(truth[i][1]=='1' for i in serv)==98,'gate scope')
    inspect('R4-EC04'); inspect('R4-EU04',serv)
    for k in ('R4-EC04','R4-EU04'):
        spec=next(s for s in r4.specs() if s['id']==k); require(byid[k]['spec']=={a:b for a,b in spec.items() if a!='id'},'R4 spec drift')
    ids=load(safe(root,CACHE+'/ids.json')); require(ids==frame.id.tolist(),'BGE cache ID order')
    arrpath=verified(root,CACHE+'/S02-J02.npy',historical[CACHE]['S02-J02.npy']); array=np.load(arrpath,mmap_mode='r',allow_pickle=False)
    require(array.shape==(33995,768) and array.dtype==np.float32,'BGE cache shape/dtype')
    for i in range(0,len(array),512):
        a=array[i:i+512]; n=np.linalg.norm(a,axis=1); require(np.isfinite(a).all() and np.all((n==0)|np.isclose(n,1,atol=2e-5)),'BGE cache invalid')
    weights={}
    for k in ('R4-EC04','R4-EU04'):
        w=load(safe(root,R4+'/candidates/'+k+'/weights.json')); require([v['fold'] for v in w]==[0,1,2],'weight fold order'); weights[k]={v['fold']:v['weights'] for v in w}
    for x in CANDIDATES:
        task=registry[ENDAVA,TASKS[x.task][1]]
        for i in range(3):
            scoped,_=select_scope(frame.loc[plan.fold.ne(i)],task); y=scoped[task.task_id].to_numpy(); require(set(y)==set(task.eligible_labels),'fold classes')
            impl.weight_contract(x,y,weights[x.anchor][i])
    base=impl.evaluate(frame,registry,rows,preds,scores,gate)
    require(base['joint'][0]['correct']==26246,'baseline joint mismatch')
    ref=next(x for x in base['targets'] if x['id']=='R4-EU04')
    require(ref['oracle']['tp']==660 and ref['end_to_end']['tp']==651 and ref['end_to_end']['fp']==1044 and ref['gate_lost_u0']==15,'baseline urgency parity')
    ap=next(x for x in report['urgency'] if x['candidate']=='R4-EU04')['families']['P01']
    require(abs(ref['oracle_ap']-ap['oracle_average_precision'])<1e-12 and abs(ref['serving_ranking_ap_full_positive_denominator']-ap['serving_rank_ap_full_positive_denominator'])<1e-12,'baseline AP parity')
    return frame,plan,registry,array,weights,rows,preds,scores,gate,dict(policy=p['policy'],r61_manifest_sha256=p['r61_manifest_sha256'],r60_fix_manifest_sha256=FIX_SHA,train_sha256=c['train_sha256'],fold_sha256=c['fold_sha256'],cache_manifest_sha256=r4.CACHE_PIN,anchor_manifest_sha256=c['runs'][R4],historical_manifests=len(historical),historical_file_checks=sum(map(len,historical.values())),source_contract_pins=len(p['pins']),source_sha256={n:digest(safe(root,n)) for n in NEW_SOURCES},historical_candidates=104,historical_cv_fits=312,historical_benchmark_fits=7,planned_outer_fits=18,reserve_not_authorized=6,deferred_inner_fit_budget=24,new_cv_fits=0,new_benchmark_fits=0,new_encoder_extractions=0,validation_read=False,final_test_read=False,deployable=False,freeze_authorized=False,threshold_tuning=False)


def main():
    parser=argparse.ArgumentParser(); mode=parser.add_mutually_exclusive_group(required=True); mode.add_argument('--preflight',action='store_true'); mode.add_argument('--run',action='store_true'); args=parser.parse_args()
    root=ROOT; p=load(safe(root,CONFIG)); c=load(safe(root,'configs/praktikum09-r6-preflight.json'))
    data=(root/'data').resolve(); allowed=(root/c['train_path']).resolve(); runs=(root/'runs').resolve(); write_roots=[]
    def guard(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes,os.PathLike)): return
        path=Path(os.fsdecode(args[0])).resolve(); flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
        writing=bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if path.is_relative_to(data) and (path!=allowed or writing): raise PermissionError('R6 DATA ACCESS BLOCKED')
        if writing and path.is_relative_to(runs) and not any(path.is_relative_to(x) for x in write_roots): raise PermissionError('HISTORICAL RUN WRITE BLOCKED')
    sys.addaudithook(guard)
    frame,plan,registry,array,weights,anchors,preds,scores,gate,meta=prepare(root,c,p)
    if args.preflight:
        print(json.dumps(meta,indent=2)); print('R6_3_PREFLIGHT_OK_NO_FIT'); return
    claim=r4.safe(root,'runs/p097r6asym-claims'); claim.mkdir(exist_ok=True); lock=r4.safe(claim,p['r61_manifest_sha256']+'.lock'); write_roots.append(lock.resolve())
    with lock.open('x',encoding='utf-8') as f: f.write(p['policy']+'\n')
    # Allocate a fresh output before allowing any writes there.
    from datetime import datetime,timezone
    from uuid import uuid4
    out=r4.safe(root,'runs/p097r6asym-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]); out.mkdir(exist_ok=False); write_roots.append(out.resolve())
    meta.update(run=out.relative_to(root).as_posix(),real_data_training=True,attempted_fits=0,completed_fits=0,completed_configs=0,failed_configs=0)
    rows=[]; attempts=[]
    def record_attempt(key,fold):
        require(len(attempts)<OUTER_FITS and (key,fold) not in attempts,'fit budget')
        attempts.append((key,fold)); meta['attempted_fits']=meta['new_cv_fits']=len(attempts); r4.write(out/'attempts.json',attempts); r4.write(out/'metadata.json',meta)
        print('FIT:',key,'fold',fold,flush=True)
    try:
        r4.write(out/'metadata.json',meta); r4.write(out/'status.json',{'status':'running'})
        for x in CANDIDATES:
            row=impl.candidate(root,out,x,frame,plan,registry[ENDAVA,TASKS[x.task][1]],array,weights[x.anchor],meta['source_sha256'],record_attempt); rows.append(row)
            resources=load(out/'candidates'/x.id/'resources.json'); meta['completed_fits']+=sum(v['status']=='ok' for v in resources)
            meta['completed_configs']=sum(r['status']=='completed' for r in rows); meta['failed_configs']=sum(r['status']!='completed' for r in rows); r4.write(out/'metadata.json',meta); r4.write(out/'registry.json',rows)
            print(row['status'],x.id,flush=True)
            if row['status']!='completed': raise RuntimeError('Candidate failed; no automatic retry: '+x.id+' '+str(row.get('failure')))
            df=pd.read_csv(out/'candidates'/x.id/'predictions.csv',dtype={'id':str,'predicted':str}).set_index('id'); preds[x.id]=df.predicted
            if x.task=='EU': scores[x.id]=df.score_0
        result=impl.evaluate(frame,registry,anchors+rows,preds,scores,gate); result.update(status='exploratory_not_nested_verified',policy=p['policy'],new_cv_fits=len(attempts),validation_read=False,final_test_read=False,freeze_authorized=False)
        require(meta['attempted_fits']==meta['completed_fits']==18 and len(result['joint'])==16,'completed budget mismatch')
        require(all(digest(safe(root,n))==h for n,h in meta['source_sha256'].items()),'source drift')
        for n,h in p['pins'].items(): verified(root,n,h)
        for n,h in ((c['train_path'],c['train_sha256']),(c['fold_path'],c['fold_sha256']),(CACHE+'/S02-J02.npy',load(safe(root,CACHE+'/manifest.json'))['files']['S02-J02.npy'])): verified(root,n,h)
        r4.write(out/'report.json',result); finish(out)
    except BaseException:
        r4.write(out/'status.json',{'status':'failed'}); print('Failed run:',out,flush=True); raise
    print(json.dumps(dict(run=meta['run'],manifest_sha256=digest(out/'manifest.json'),attempted_fits=meta['attempted_fits'],completed_fits=meta['completed_fits'],targets=result['targets']),indent=2)); print('R6_3_ASYMMETRIC_COMPLETE_NO_VALIDATION')

if __name__=='__main__': main()
