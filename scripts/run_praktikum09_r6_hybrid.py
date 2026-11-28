"""R6.4.H CPU controller / isolated semantic inference worker; six fits maximum."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
from src.ml.research_r6_preflight import require,safe,digest,verified,load,manifest,read_csv
from src.ml.research_r6_hybrid import CANDIDATES,BUDGET,R64,PIN,POLICY,spec,scopes,id_hash,checkpoint_path,check_checkpoint,validate_array,probabilities,Budget
from src.ml.research_r6_neural import LABELS,eligible,label,evaluate,metrics,joint
from scripts import run_praktikum09_r6_neural as neural
ROOT=Path(__file__).resolve().parents[1]
CONFIG='configs/praktikum09-r6-hybrid.json'
PREFIX='p097r6hybrid'
SOURCES=(CONFIG,'src/ml/research_r6_hybrid.py','src/ml/research_r6_hybrid_gpu.py','scripts/run_praktikum09_r6_hybrid.py')

def hashes(): return {n:digest(safe(ROOT,n)) for n in SOURCES}

def config():
    c=load(safe(ROOT,CONFIG)); require(c['policy']==POLICY and c['decisions']==['OPT-84','OPT-85','OPT-86','OPT-87'] and c['candidates']==[list(x) for x in CANDIDATES] and c['budget']==BUDGET and c['neural_manifest']==PIN,'policy drift')
    for n,h in c['source_pins'].items(): verified(ROOT,n,h)
    return c

def guard(old,writes):
    data=(ROOT/'data').resolve(); allowed=(ROOT/old['train_path']).resolve(); runs=(ROOT/'runs').resolve()
    def hook(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes,os.PathLike)): return
        p=Path(os.fsdecode(args[0])).resolve(); f=args[2] if len(args)>2 and isinstance(args[2],int) else 0
        writing=bool(f&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if p.is_relative_to(data) and (p!=allowed or writing): raise PermissionError('R6 DATA ACCESS BLOCKED')
        if writing and p.is_relative_to(runs) and not any(p.is_relative_to(x) for x in writes): raise PermissionError('HISTORICAL RUN WRITE BLOCKED')
    sys.addaudithook(hook)

def evidence(old):
    files=manifest(ROOT,R64,PIN); plan=load(safe(ROOT,R64+'/plan.json')); report=load(safe(ROOT,R64+'/report.json'))
    require(len(files)==66 and report['run']==R64 and report['new_cv_fits']==12 and report['inner_checkpoint_evaluations']==36 and report['classical_reserve_untouched']==6 and report['deferred_nested_inner_fit_budget']==24,'R6.4 budget drift')
    require(report['status']=='exploratory_inner_checkpoint_only_not_nested_model_selection','R6.4 status')
    for r in (plan,report):
        require(r['train_sha256']==old['train_sha256'] and r['fold_sha256']==old['fold_sha256'] and not any(r[k] for k in ('validation_read','final_test_read','freeze_authorized','deployable')),'R6.4 split/scope')
        for n,h in r['source_sha256'].items(): verified(ROOT,n,h)
    require(plan['source_sha256']==report['source_sha256'],'R6.4 source parity')
    return files,plan,report

def identities(files,plan,truth,folds,groups,gate):
    records=[]
    for cid,task,ft,anchor in CANDIDATES:
        for f in range(3):
            rec,tr,iv,ev=neural.split_record(task,f,truth,folds,groups,gate)
            require(rec in plan['splits'],'historical inner split mismatch')
            result=load(safe(ROOT,R64+f'/candidates/{ft}/fold{f}/result.json'))
            h=check_checkpoint(cid,f,result,rec,files); a,b=scopes(task,f,truth,folds,gate)
            require(set(a)==set(tr)|set(iv) and b==ev,'outer scope mismatch')
            records.append(dict(candidate=cid,task=task,fold=f,checkpoint=checkpoint_path(cid,f),checkpoint_sha256=h,train_rows=len(a),eval_rows=len(b),train_ids=id_hash(a),eval_ids=id_hash(b),selected_epoch=result['training']['selected_epoch']))
    return records

def child(python,args):
    env=os.environ.copy(); env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    return subprocess.run([str(python),'-m','scripts.run_praktikum09_r6_hybrid',*args],cwd=ROOT,env=env,timeout=1800,check=True)

def worker(old,ref,cid,f):
    from src.ml.research_r6_hybrid_gpu import extract
    run=neural.ref_path(ref,PREFIX); dest=run/'candidates'/cid/f'fold{f}'; require(dest.is_dir() and not (dest/'embeddings.npy').exists(),'worker already executed')
    require(not (run/'manifest.json').exists(),'run sealed')
    plan=load(safe(run,'plan.json')); require(plan['source_sha256']==hashes() and plan['neural_manifest']==PIN,'worker source/manifest drift')
    rec=next(r for r in plan['folds'] if (r['candidate'],r['fold'])==(cid,f)); _,task,ft,_=spec(cid)
    nm=load(verified(ROOT,R64+'/manifest.json',PIN)); hp=load(verified(ROOT,R64+'/plan.json',nm['files']['plan.json']))
    truth,data,folds,groups,gate=neural.input_data(old,hp['gate_ref']); split,*_=neural.split_record(task,f,truth,folds,groups,gate)
    result=load(verified(ROOT,R64+f'/candidates/{ft}/fold{f}/result.json',nm['files'][f'candidates/{ft}/fold{f}/result.json']))
    require(split in hp['splits'] and check_checkpoint(cid,f,result,split,nm['files'])==rec['checkpoint_sha256'],'worker checkpoint lineage')
    cp=verified(ROOT,R64+'/'+rec['checkpoint'],rec['checkpoint_sha256']); require(rec['checkpoint']==checkpoint_path(cid,f),'worker checkpoint path')
    a,b=scopes(task,f,truth,folds,gate); require(id_hash(a)==rec['train_ids'] and id_hash(b)==rec['eval_ids'],'worker ID drift')
    neural.snapshot_check(neural.config(),'S02'); neural.dump(dest/'extraction-start.json',rec)
    stats=extract(ROOT,cp,len(LABELS[task]),[data[i] for i in a+b],dest/'embeddings.npy')
    require(digest(cp)==rec['checkpoint_sha256'],'checkpoint changed during extraction')
    neural.dump(dest/'extraction.json',dict(**rec,**stats,array_sha256=digest(dest/'embeddings.npy'),encoder_training=False)); return 0

def main():
    p=argparse.ArgumentParser(); mode=p.add_mutually_exclusive_group(required=True); mode.add_argument('--preflight',action='store_true'); mode.add_argument('--run',action='store_true'); mode.add_argument('--extract-worker',nargs=2); mode.add_argument('--gpu-check',action='store_true'); p.add_argument('--semantic-python'); p.add_argument('--run-ref'); a=p.parse_args()
    old=load(safe(ROOT,'configs/praktikum09-r6-preflight.json')); writes=[]
    if a.extract_worker:
        run=neural.ref_path(a.run_ref,PREFIX); writes.append(run.resolve())
    guard(old,writes); c=config()
    if a.gpu_check:
        from src.ml.research_r3_encoder import env_check,gpu_init
        env_check(); neural.snapshot_check(neural.config(),'S02'); t,cap=gpu_init(); print('SEMANTIC_GPU_OK',cap); return 0
    if a.extract_worker: return worker(old,a.run_ref,a.extract_worker[0],int(a.extract_worker[1]))
    require(a.semantic_python,'explicit semantic Python required'); python=Path(a.semantic_python).resolve(strict=True); require(python.is_file(),'semantic Python missing')
    from scripts import run_praktikum09_r6_asymmetric as asym
    from src.ml import research_r4 as r4
    from src.ml.resource_profile import supervised
    import pandas as pd
    files,hp,hr=evidence(old); historical63=manifest(ROOT,neural.R63,neural.R63PIN); truth,data,folds,groups,gate=neural.input_data(old,hp['gate_ref']); records=identities(files,hp,truth,folds,groups,gate)
    # Exact R4 CPU dependency and anchor parity through existing R6.3 preflight.
    frame,plan,registry,array,weights,anchors,preds,scores,gseries,meta=asym.prepare(ROOT,old,load(safe(ROOT,asym.CONFIG))); del array,data
    require(frame.id.tolist()==list(truth) and gseries.loc[frame.id].tolist()==[gate[i] for i in frame.id],'reference alignment')
    child(python,['--gpu-check']); info=dict(policy=POLICY,decisions=c['decisions'],source_sha256=hashes(),neural_manifest=PIN,folds=records,train_sha256=old['train_sha256'],fold_sha256=old['fold_sha256'],gate_sha256=hp['gate_sha256'],new_encoder_training=0,planned_fits=BUDGET,**neural.flags())
    if a.preflight:
        print(json.dumps(info,indent=2)); print('R6_4_H_PREFLIGHT_OK_NO_FIT'); return 0
    require(__import__('shutil').disk_usage(ROOT).free>=1024**3,'1 GiB free disk required')
    run=neural.new_run(PREFIX); writes.append(run.resolve()); claim=ROOT/'runs'/'p097r6hybrid-claim-v1.json'; writes.append(claim.resolve()); neural.dump(claim,dict(run=run.relative_to(ROOT).as_posix(),budget=BUDGET)); neural.dump(run/'plan.json',info)
    budget=Budget(); rows=[]; cats={'R4-EC04':preds['R4-EC04'].to_dict()}; urs={'R4-EU04':{i:preds['R4-EU04'].loc[i] if gate[i]=='0' else '3' for i in truth}}
    require(joint(truth,cats['R4-EC04'],urs['R4-EU04'])['correct']==26246,'baseline joint')
    indexed=frame.set_index('id'); ref=run.relative_to(ROOT).as_posix()
    for cid,task,ft,anchor in CANDIDATES:
        prob={}; fold_reports=[]; s=next(x for x in r4.specs() if x['id']==anchor)
        for f in range(3):
            rec=next(r for r in records if (r['candidate'],r['fold'])==(cid,f)); dest=run/'candidates'/cid/f'fold{f}'; dest.mkdir(parents=True,exist_ok=False)
            print('EXTRACT',cid,'fold',f,flush=True); child(python,['--extract-worker',cid,str(f),'--run-ref',ref]); er=load(safe(dest,'extraction.json')); require(all(er[k]==v for k,v in rec.items()) and not er['encoder_training'],'extraction receipt')
            a,b=scopes(task,f,truth,folds,gate); ap=verified(dest,'embeddings.npy',er['array_sha256']); arr=np.load(ap,mmap_mode='r',allow_pickle=False); validate_array(arr,len(a)+len(b))
            x=indexed.loc[a,['subject','text']]; ev=indexed.loc[b,['subject','text']]; y=np.asarray([label(task,truth[i]) for i in a]); _,kw,w=r4.anchor_pipeline(s,y); expected=weights[anchor][f]; require(set(w)==set(expected) and all(abs(w[k]-expected[k])<1e-10 for k in w),'W03 parity')
            count=budget.record(cid,f); neural.dump(dest/'attempt.json',dict(candidate=cid,fold=f,attempt=count)); print('FIT',cid,'fold',f,flush=True)
            status,v,monitor=supervised(r4.fit_hybrid,(s,x,y,ev,np.array(arr[:len(a)]),np.array(arr[len(a):])),180,2*1024**3); del arr
            require(status=='ok','classifier fit failed; no automatic retry: '+str(v) if status!='ok' else '')
            require(v['weights']==w,'fit weights differ'); q=probabilities(v,task,len(b)); require(not set(prob)&set(b),'duplicate prediction'); prob.update(zip(b,q.tolist()))
            ix=[j for j,i in enumerate(b) if eligible(task,truth[i])]; labs=LABELS[task]; m=metrics([labs.index(label(task,truth[b[j]])) for j in ix],q[ix].argmax(1),labs)
            with (dest/'predictions.csv').open('x',encoding='utf-8',newline='') as fh:
                wr=csv.writer(fh); wr.writerow(['id','fold','predicted','confidence','score_semantics',*['score_'+l for l in labs]])
                for i,row in zip(b,q): wr.writerow([i,f,labs[int(row.argmax())],float(row.max()),'raw_probability',*map(float,row)])
            rr=dict(**rec,outer=m,weights=w,extraction=er,resources=dict(**v['resources'],**monitor),status='completed'); neural.dump(dest/'result.json',rr); fold_reports.append(rr); print('FOLD_COMPLETE',cid,f,m['macro'],flush=True)
        e,pred=evaluate(task,truth,gate,prob); (cats if task=='EC' else urs)[cid]=pred
        prior=cats['R4-EC04'] if task=='EC' else urs['R4-EU04']; ids=[i for i in truth if eligible(task,truth[i])] if task=='EC' else list(truth); j=0 if task=='EC' else 2
        pair=dict(corrected=sum(prior[i]!=truth[i][j] and pred[i]==truth[i][j] for i in ids),regressed=sum(prior[i]==truth[i][j] and pred[i]!=truth[i][j] for i in ids),scope_n=len(ids))
        row=dict(id=cid,task=task,encoder_source=ft,anchor=anchor,metrics=e,paired=pair,folds=fold_reports); rows.append(row); neural.dump(run/'candidates'/cid/'candidate.json',row)
    require(len(budget.attempts)==BUDGET and hashes()==info['source_sha256'],'fit/source drift'); verified(ROOT,R64+'/manifest.json',PIN); verified(ROOT,old['train_path'],old['train_sha256']); verified(ROOT,old['fold_path'],old['fold_sha256'])
    references={r['id']:r['metrics'] for r in hr['candidates']}
    for k in ('R6-A02','R6-A06'):
        n=f'candidates/{k}/candidate.json'; references[k]=load(verified(ROOT,neural.R63+'/'+n,historical63[n]))['metrics']
    report=dict(reference_metrics=references,policy=POLICY,status='exploratory_not_nested_verified',run=ref,new_cv_fits=BUDGET,new_encoder_training=0,new_benchmark_fits=0,classical_reserve_remaining=0,deferred_nested_inner_fit_budget=24,historical_fit_count=349,attempts=budget.attempts,candidates=rows,joint=[dict(category=k,urgency=u,**joint(truth,x,y)) for k,x in cats.items() for u,y in urs.items()],source_sha256=hashes(),neural_manifest=PIN,train_sha256=old['train_sha256'],fold_sha256=old['fold_sha256'],**neural.flags()); sha=neural.publish(run,report)
    print(json.dumps(dict(run=ref,manifest_sha256=sha,new_cv_fits=BUDGET,candidates=[dict(id=r['id'],macro=r['metrics']['oracle']['macro'],u0_e2e=r['metrics'].get('end_to_end_u0'),oracle_ap=r['metrics'].get('oracle_ap')) for r in rows]),indent=2)); print('R6_4_H_COMPLETE_NO_VALIDATION'); return 0

if __name__=='__main__': sys.exit(main())
