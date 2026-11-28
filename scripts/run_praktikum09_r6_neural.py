"""R6.4 offline controller and isolated worker. No external split access."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime,timezone
from uuid import uuid4
from collections import Counter
import numpy as np
from src.ml.research_r6_preflight import require, safe, digest, verified, load, manifest, train_index, folds_index, read_csv, column, policy, registry_summary
from src.ml.research_r6_preflight_fix import score_inventory
from src.ml.research_r6_neural import CANDIDATES, LABELS, OUTER_FITS, ATTEMPTS, EPOCHS, EFFECTIVE_BATCH, split, eligible, label, evaluate, metrics, joint
from src.ml.research_r3_contract import MODELS, RESERVE, VRAM_CAP
from src.ml.research_r3_encoder import snapshot, env_check, offline

ROOT=Path(__file__).resolve().parents[1]
CONFIG='configs/praktikum09-r6-neural.json'
R60='runs/p097r6preflightfix-20261127T131927Z-cdd5dd99'
R61='runs/p097r6decision-20261127T133357Z-31b960e5'
R63='runs/p097r6asym-20261127T140238Z-2f5743fb'
R63PIN='81fbb0697e71a762bc63b72b9535c073583c9df66d305c6dc6966443b3806cc4'
SOURCES=(CONFIG,'src/ml/research_r6_neural.py','src/ml/research_r6_neural_gpu.py','scripts/run_praktikum09_r6_neural.py')
SMOKE_PREFIX='p097r6neural-smoke'
RUN_PREFIX='p097r6neural'


def dump(p,obj):
    with p.open('x',encoding='utf-8') as f: json.dump(obj,f,indent=2,sort_keys=True,allow_nan=False); f.write('\n')


def new_run(prefix):
    base=ROOT/'runs'; require(base.is_dir() and not base.is_symlink() and not getattr(base.lstat(),'st_file_attributes',0)&0x400,'unsafe runs directory')
    p=base/(prefix+'-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]); p.mkdir(exist_ok=False); return p


def source_hashes(): return {n:digest(safe(ROOT,n)) for n in SOURCES}


def flags(): return dict(validation_read=False,final_test_read=False,freeze_authorized=False,deployable=False)


def publish(run,report):
    dump(run/'report.json',report)
    files={p.relative_to(run).as_posix():digest(p) for p in sorted(run.rglob('*')) if p.is_file()}
    dump(run/'manifest.json',dict(status='completed',deployable=False,files=files))
    return digest(run/'manifest.json')


def config():
    c=load(safe(ROOT,CONFIG)); require(c['policy']=='endava-r6-4-neural-v1' and c['decisions']==['OPT-80','OPT-81','OPT-82','OPT-83'],'policy drift')
    require(c['candidates']==[list(x) for x in CANDIDATES] and c['outer_training_budget']==OUTER_FITS==12 and c['inner_fit_budget_deferred']==24 and c['classical_reserve_untouched']==6,'budget drift')
    require(c['epochs']==EPOCHS and c['effective_batch']==EFFECTIVE_BATCH and c['attempts']==[list(x) for x in ATTEMPTS],'training policy drift')
    for n,h in c['source_pins'].items(): verified(ROOT,n,h)
    return c


def evidence(c):
    old=load(safe(ROOT,'configs/praktikum09-r6-preflight.json')); policy(old)
    historical={r:manifest(ROOT,r,h) for r,h in old['runs'].items()}
    require(len(historical)==14,'historical manifest count')
    for r in (R60,R61,R63): historical[r]=manifest(ROOT,r,c['recent_manifests'][r])
    require(c['recent_manifests'][R63]==R63PIN,'R6.3 pin')
    m=load(verified(ROOT,R63+'/metadata.json',historical[R63]['metadata.json']))
    require(m['completed_fits']==m['attempted_fits']==18 and m['completed_configs']==6 and m['failed_configs']==0,'R6.3 incomplete')
    require(not any(m[x] for x in ('validation_read','final_test_read','freeze_authorized','deployable','threshold_tuning')),'historical scope')
    require(m['train_sha256']==old['train_sha256'] and m['fold_sha256']==old['fold_sha256'],'historical split drift')
    for n,h in m['source_sha256'].items(): verified(ROOT,n,h)
    rr=old['registry_run']; registry=load(verified(ROOT,rr+'/registry.json',historical[rr]['registry.json'])); registry_summary(registry,old)
    return old,historical,{x['id']:x for x in registry}


def input_data(old,gate_path):
    path=verified(ROOT,old['train_path'],old['train_sha256']); truth=train_index(path,old); _,rows=read_csv(path); data={r['id']:r for r in rows}; require(list(data)==list(truth),'train order')
    path=verified(ROOT,old['fold_path'],old['fold_sha256']); folds,ng=folds_index(path,truth); h,rows=read_csv(path); i=column(h,('id','row_id','ticket_id')); g=column(h,('group','group_id','group_key','group_hash','group_sha256','group_fingerprint','group_sha','group_digest','text_group')); groups={r[i]:r[g] for r in rows}; require(ng==32443,'group count')
    path=verified(ROOT,gate_path['path'],gate_path['sha256']); audit,gate=score_inventory(path,gate_path['candidate'],truth,folds,old)
    require(audit['confusion_matrix_parity'] and len(gate)==33995,'gate parity'); serving={i for i in gate if gate[i]=='0'}
    require(len(serving)==9663 and sum(truth[i][1]=='1' for i in serving)==98 and sum(truth[i][2]=='0' and i not in serving for i in truth)==15,'gate drift')
    return truth,data,folds,groups,gate


def gate_ref(old,historical,reg):
    r=reg[old['gate']]; name='candidates/'+r['id']+'/predictions.csv'; return dict(path=r['run']+'/'+name,sha256=historical[r['run']][name],candidate=r)


def snapshot_check(c,key):
    path,m=snapshot(ROOT,key); require(digest(safe(path,'snapshot.json'))==c['snapshot_pins'][key],'pretrained snapshot differs from R3 cache')
    return m


def split_record(task,outer,truth,folds,groups,gate):
    tr,iv,ov,seed=split(task,outer,truth,folds,groups)
    serving={i for i in truth if task=='EU' and gate[i]=='0' and folds[i]==outer}
    union=set(ov)|serving; eval_ids=[i for i in truth if i in union]
    sha=lambda xs: __import__('hashlib').sha256(json.dumps(xs,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
    info=dict(task=task,fold=outer,seed_index=seed,fit_rows=len(tr),inner_rows=len(iv),outer_oracle_rows=len(ov),outer_prediction_rows=len(eval_ids),fit_id_sha256=sha(tr),inner_id_sha256=sha(iv),outer_id_sha256=sha(eval_ids),fit_support=dict(Counter(label(task,truth[i]) for i in tr)),inner_support=dict(Counter(label(task,truth[i]) for i in iv)))
    return info,tr,iv,eval_ids


def prepare(c):
    old,history,reg=evidence(c); gr=gate_ref(old,history,reg); truth,data,folds,groups,gate=input_data(old,gr)
    splits=[split_record(t,f,truth,folds,groups,gate)[0] for t in LABELS for f in range(3)]
    return dict(source_sha256=source_hashes(),historical_manifests={**old['runs'],**c['recent_manifests']},manifest_file_checks=sum(map(len,history.values())),train_sha256=old['train_sha256'],fold_sha256=old['fold_sha256'],gate_sha256=gr['sha256'],splits=splits,snapshot_pins=c['snapshot_pins']),old,history,reg,gr,(truth,data,folds,groups,gate)


def run_child(args):
    env=os.environ.copy(); env.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    return subprocess.run([sys.executable,'-m','scripts.run_praktikum09_r6_neural',*args],cwd=ROOT,env=env).returncode


def ref_path(ref,prefix):
    require(re.fullmatch(r'runs/'+re.escape(prefix)+r'-\d{8}T\d{6}Z-[a-f0-9]{8}',ref) is not None,'invalid run reference')
    p=ROOT/ref; require(p.is_dir() and not p.is_symlink() and not getattr(p.lstat(),'st_file_attributes',0)&0x400,'unsafe run path'); return p


def smoke_main(c):
    env_check(); run=new_run(SMOKE_PREFIX); reports={}; sources=source_hashes()
    for key in MODELS:
        snapshot_check(c,key); attempts=[]
        for idx,a in enumerate(ATTEMPTS):
            name=f'{key}-G{idx+1:02}.json'; code=run_child(['--smoke-worker',key,str(idx),'--run-ref',run.relative_to(ROOT).as_posix()]); r=load(safe(run,name)); attempts.append(r)
            if code==0:
                require(r['status']=='passed' and r['attempt']==list(a),'smoke mismatch'); break
            require(code==42 and r['status']=='memory_blocked','non-memory smoke failure; no fallback')
        require(attempts[-1]['status']=='passed','no safe GPU configuration')
        reports[key]=dict(attempts=attempts,selected=attempts[-1]['attempt'])
    require(sources==source_hashes(),'source drift')
    report=dict(policy=c['policy'],kind='pretrained_smoke',source_sha256=sources,snapshot_pins=c['snapshot_pins'],encoders=reports,real_data_training=False,train_read=False,new_cv_fits=0,**flags()); sha=publish(run,report)
    print(json.dumps(dict(run=run.relative_to(ROOT).as_posix(),manifest_sha256=sha,encoders=reports),indent=2)); print('R6_4_PRETRAINED_SMOKE_OK_NO_REAL_FIT')


def smoke_worker(c,key,idx,ref):
    from src.ml.research_r6_neural_gpu import smoke,MemoryBudgetError
    import torch
    run=ref_path(ref,SMOKE_PREFIX); path=run/f'{key}-G{idx+1:02}.json'; require(not path.exists() and not (run/'manifest.json').exists(),'smoke attempt exists')
    snapshot_check(c,key)
    try: result=smoke(ROOT,key,ATTEMPTS[idx]); code=0
    except (torch.cuda.OutOfMemoryError,MemoryBudgetError) as e: result=dict(status='memory_blocked',encoder=key,attempt=list(ATTEMPTS[idx]),error=type(e).__name__); code=42
    dump(path,result); return code


def smoke_receipt(ref,c):
    p=ref_path(ref,SMOKE_PREFIX); m=load(safe(p,'manifest.json')); require(m['status']=='completed' and m['deployable'] is False,'smoke incomplete')
    require(set(m['files'])=={x.name for x in p.iterdir() if x.is_file() and x.name!='manifest.json'},'smoke file set')
    for n,h in m['files'].items(): verified(p,n,h)
    r=load(safe(p,'report.json')); require(r['policy']==c['policy'] and r['kind']=='pretrained_smoke' and r['source_sha256']==source_hashes() and r['snapshot_pins']==c['snapshot_pins'] and not any(r[x] for x in ('real_data_training','train_read','new_cv_fits','validation_read','final_test_read')),'smoke receipt provenance')
    selected={}
    for key in MODELS:
        item=r['encoders'][key]; a=tuple(item['selected']); require(a in ATTEMPTS,'smoke config'); i=ATTEMPTS.index(a)
        attempts=item['attempts']; require(len(attempts)==i+1 and all(attempts[j]==load(safe(p,f'{key}-G{j+1:02}.json')) and attempts[j]['attempt']==list(ATTEMPTS[j]) for j in range(i+1)),'smoke attempt parity')
        require(all(x['status']=='memory_blocked' for x in attempts[:-1]),'invalid fallback history')
        final=attempts[-1]; require(final['status']=='passed' and final['pretrained_checkpoint'] and final['encoder_update'] and final['head_update'] and final['synthetic_optimizer_steps']==2 and final['min_sampled_free_vram_bytes']>=RESERVE and final['peak_reserved_bytes']<=final['allocator_cap_bytes']<=VRAM_CAP,'unsafe smoke receipt')
        selected[key]=list(a)
    return dict(run=ref,manifest_sha256=digest(safe(p,'manifest.json')),selected=selected)


def worker(c,ref,cid,outer):
    from src.ml.research_r6_neural_gpu import fit
    run=ref_path(ref,RUN_PREFIX); plan=load(safe(run,'plan.json')); require(plan['source_sha256']==source_hashes(),'source drift')
    require(not (run/'manifest.json').exists(),'completed run')
    candidate=next(x for x in CANDIDATES if x[0]==cid); _,task,key=candidate; dest=run/'candidates'/cid/f'fold{outer}'; require(dest.is_dir(),'attempt directory')
    claim=load(safe(dest,'attempt.json')); global_claim=load(safe(ROOT,'runs/p097r6neural-claim-v1.json')); require(global_claim=={'run':ref,'budget':OUTER_FITS},'global claim mismatch'); require(claim['candidate']==cid and claim['fold']==outer and claim['plan_sha256']==digest(safe(run,'plan.json')) and claim['attempt']==3*next(j for j,x in enumerate(CANDIDATES) if x[0]==cid)+outer+1,'attempt mismatch'); require(not (dest/'checkpoint.safetensors').exists() and not (dest/'result.json').exists(),'attempt already executed')
    # Exclusive worker-start receipt prevents direct accidental double invocation.
    dump(dest/'worker-start.json',dict(candidate=cid,fold=outer))
    old=load(safe(ROOT,'configs/praktikum09-r6-preflight.json')); require(old['train_sha256']==plan['train_sha256'] and old['fold_sha256']==plan['fold_sha256'],'split pin')
    truth,data,folds,groups,gate=input_data(old,plan['gate_ref']); rec,tr,iv,ov=split_record(task,outer,truth,folds,groups,gate)
    require(rec in plan['splits'],'split drift'); snapshot_check(c,key)
    # Only subject/text and inner labels are supplied to model fit; outer labels stripped.
    def row(i,with_label):
        r={'subject':data[i]['subject'],'text':data[i]['text']}
        if with_label: r['category' if task=='EC' else 'urgency']=label(task,truth[i])
        return r
    a=tuple(plan['smoke']['selected'][key]); seed=90400+outer+(100 if task=='EU' else 0)
    scores,res=fit(ROOT,key,task,LABELS[task],[row(i,True) for i in tr],[row(i,True) for i in iv],[row(i,False) for i in ov],a,seed,dest/'checkpoint.safetensors')
    require(np.isfinite(scores).all() and ((scores>=0)&(scores<=1)).all() and np.allclose(scores.sum(1),1,atol=1e-6,rtol=0),'outer probability')
    with (dest/'predictions.csv').open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f); w.writerow(['id','fold','predicted','confidence','score_semantics',*['score_'+x for x in LABELS[task]]]);
        for i,s in zip(ov,scores): w.writerow([i,outer,LABELS[task][int(s.argmax())],float(s.max()),'raw_probability',*map(float,s)])
    ix=[j for j,i in enumerate(ov) if eligible(task,truth[i])]; y=[LABELS[task].index(label(task,truth[ov[j]])) for j in ix]; metric=metrics(y,scores[ix].argmax(1),LABELS[task]);
    dump(dest/'result.json',dict(candidate=cid,task=task,encoder=key,fold=outer,split=rec,outer=metric,training=res,attempt=list(a),seed=seed,checkpoint_sha256=digest(dest/'checkpoint.safetensors'),prediction_sha256=digest(dest/'predictions.csv'),status='completed',**flags()))
    print('FOLD_COMPLETE',cid,outer,metric['macro'],flush=True); return 0


def historical_predictions(id,task,history,reg,truth,folds,gate,old):
    r=reg[id]; name='candidates/'+id+'/predictions.csv'; path=verified(ROOT,r['run']+'/'+name,history[r['run']][name]); audit,p=score_inventory(path,r,truth,folds,old,{i for i in gate if gate[i]=='0'} if task=='EU' else None)
    require(audit['confusion_matrix_parity'],'historical comparison parity')
    return p if task=='EC' else {i:p[i] if gate[i]=='0' else '3' for i in truth}


def run_main(c,smoke_ref):
    env_check(); smoke=smoke_receipt(smoke_ref,c); info,old,history,reg,gr,inputs=prepare(c); truth,data,folds,groups,gate=inputs
    for key in MODELS: snapshot_check(c,key)
    require(__import__('shutil').disk_usage(ROOT).free>=4*1024**3,'4 GiB free disk required for checkpoints')
    # Claim global to this approved experiment, immutable on failure (no retries).
    run=new_run(RUN_PREFIX); base=ROOT/'runs'; claim=base/'p097r6neural-claim-v1.json'; dump(claim,dict(run=run.relative_to(ROOT).as_posix(),budget=OUTER_FITS))
    info.update(smoke=smoke,gate_ref=gr,**flags()); dump(run/'plan.json',info); plan_sha=digest(run/'plan.json')
    rows=[]; attempts=[]; preds={}; cats={}; urs={}
    cats['R4-EC04']=historical_predictions('R4-EC04','EC',history,reg,truth,folds,gate,old); urs['R4-EU04']=historical_predictions('R4-EU04','EU',history,reg,truth,folds,gate,old)
    require(joint(truth,cats['R4-EC04'],urs['R4-EU04'])['correct']==26246,'historical joint parity')
    # Include R6-A02 classical quality reference, immutable R6.3 manifest.
    ar='candidates/R6-A02/predictions.csv'; _,oldrows=read_csv(verified(ROOT,R63+'/'+ar,history[R63][ar])); require(len(oldrows)==len(truth) and {r['id'] for r in oldrows}==set(truth) and all(int(r['fold'])==folds[r['id']] for r in oldrows),'A02 OOF alignment'); cats['R6-A02']={r['id']:r['predicted'] for r in oldrows}
    require(abs(metrics([LABELS['EC'].index(truth[i][0]) for i in truth if eligible('EC',truth[i])],[LABELS['EC'].index(cats['R6-A02'][i]) for i in truth if eligible('EC',truth[i])],LABELS['EC'])['macro']-load(verified(ROOT,R63+'/candidates/R6-A02/candidate.json',history[R63]['candidates/R6-A02/candidate.json']))['metrics']['macro'])<1e-12,'A02 macro parity')
    # Free text dictionary in controller; training workers independently read pinned train.
    del data,inputs
    for cid,task,key in CANDIDATES:
        prob={}; fold_reports=[]
        for outer in range(3):
            require(len(attempts)<OUTER_FITS,'fit budget exhausted'); dest=run/'candidates'/cid/f'fold{outer}'; dest.mkdir(parents=True,exist_ok=False)
            a=dict(candidate=cid,fold=outer,attempt=len(attempts)+1,plan_sha256=plan_sha); dump(dest/'attempt.json',a); attempts.append(a)
            print('FIT',cid,'fold',outer,flush=True)
            code=run_child(['--fit-worker',cid,str(outer),'--run-ref',run.relative_to(ROOT).as_posix()]); require(code==0,'worker failed; no automatic retry; preserve claim')
            r=load(safe(dest,'result.json')); require(r['status']=='completed' and r['candidate']==cid and r['fold']==outer and digest(safe(dest,'checkpoint.safetensors'))==r['checkpoint_sha256'] and digest(safe(dest,'predictions.csv'))==r['prediction_sha256'],'worker output parity'); fold_reports.append(r)
            _,ps=read_csv(safe(dest,'predictions.csv'))
            expected={i for i in truth if folds[i]==outer and (eligible(task,truth[i]) or (task=='EU' and gate[i]=='0'))}; require(len(ps)==len(expected) and {q['id'] for q in ps}==expected,'fold prediction coverage')
            for q in ps:
                i=q['id']; require(i not in prob and i in truth and folds[i]==outer and int(q['fold'])==outer,'prediction identity'); s=[float(q['score_'+l]) for l in LABELS[task]]; require(q['predicted']==LABELS[task][int(np.argmax(s))],'argmax mismatch'); prob[i]=s
            ids=[q['id'] for q in ps if eligible(task,truth[q['id']])]; check=metrics([LABELS[task].index(label(task,truth[i])) for i in ids],[int(np.argmax(prob[i])) for i in ids],LABELS[task]); require(check==r['outer'],'fold metric parity')
        ev,p=evaluate(task,truth,gate,prob); preds[cid]=p; (cats if task=='EC' else urs)[cid]=p
        prev=cats['R4-EC04'] if task=='EC' else urs['R4-EU04']; ids=[i for i in truth if eligible('EC',truth[i])] if task=='EC' else list(truth); j=0 if task=='EC' else 2
        paired=dict(corrected=sum(prev[i]!=truth[i][j] and p[i]==truth[i][j] for i in ids),regressed=sum(prev[i]==truth[i][j] and p[i]!=truth[i][j] for i in ids),scope_n=len(ids))
        report=dict(id=cid,task=task,encoder=key,metrics=ev,paired=paired,folds=fold_reports); rows.append(report); dump(run/'candidates'/cid/'candidate.json',report)
    require(len(attempts)==OUTER_FITS and source_hashes()==info['source_sha256'],'execution count/source drift')
    report=dict(policy=c['policy'],status='exploratory_inner_checkpoint_only_not_nested_model_selection',run=run.relative_to(ROOT).as_posix(),new_cv_fits=OUTER_FITS,new_benchmark_fits=0,inner_model_fits=0,inner_checkpoint_evaluations=OUTER_FITS*EPOCHS,real_data_training=True,attempts=attempts,smoke=smoke,candidates=rows,joint=[dict(category=k,urgency=u,**joint(truth,x,y)) for k,x in cats.items() for u,y in urs.items()],train_sha256=info['train_sha256'],fold_sha256=info['fold_sha256'],source_sha256=info['source_sha256'],historical_fit_count=337,classical_reserve_untouched=6,deferred_nested_inner_fit_budget=24,**flags())
    sha=publish(run,report); print(json.dumps(dict(run=report['run'],manifest_sha256=sha,new_cv_fits=12,candidates=[dict(id=r['id'],macro=r['metrics']['oracle']['macro'],u0_e2e=r['metrics'].get('end_to_end_u0')) for r in rows]),indent=2)); print('R6_4_NEURAL_COMPLETE_NO_VALIDATION')


def main():
    offline(); p=argparse.ArgumentParser(); g=p.add_mutually_exclusive_group(required=True); g.add_argument('--preflight',action='store_true'); g.add_argument('--smoke',action='store_true'); g.add_argument('--run',action='store_true'); g.add_argument('--smoke-worker',nargs=2); g.add_argument('--fit-worker',nargs=2); p.add_argument('--smoke-run'); p.add_argument('--run-ref'); a=p.parse_args(); c=config()
    if a.smoke_worker:
        k,i=a.smoke_worker; require(k in MODELS and i.isdigit() and int(i)<len(ATTEMPTS),'invalid smoke worker'); return smoke_worker(c,k,int(i),a.run_ref)
    if a.fit_worker:
        k,i=a.fit_worker; require(k in {x[0] for x in CANDIDATES} and i in ('0','1','2'),'invalid fit worker'); return worker(c,a.run_ref,k,int(i))
    if a.preflight:
        env_check(); info,*_=prepare(c)
        for k in MODELS: snapshot_check(c,k)
        print(json.dumps(dict(**info,**flags(),new_cv_fits=0,real_data_training=False),indent=2)); print('R6_4_PREFLIGHT_OK_NO_REAL_FIT')
    elif a.smoke: smoke_main(c)
    else:
        require(a.smoke_run,'explicit successful smoke run reference required'); run_main(c,a.smoke_run)
    return 0

if __name__=='__main__': sys.exit(main())
