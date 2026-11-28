"""Manual zero-fit R6.6.A+ audit. No training or model inference modes."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import sys
from time import monotonic
from uuid import uuid4

for _name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[_name]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
sys.dont_write_bytecode=True

import numpy as np
import psutil

from src.ml.research_r6_preflight import require, safe, verified, digest, load
from src.ml.research_r6_neural import LABELS, eligible, label
from src.ml.research_r6_hybrid import scopes
from src.ml.research_r66_audit import POLICY, FLAGS, query_ids, geometry_part, geometry_summary, sampling_report, paired_disagreements
from src.ml.research_r66_audit_text import exact_views, template_profiles, candidate_pairs, near_relations, text_structure
from src.ml.research_r66_audit_io import ROOT, CLAIM, COMPLETION, configuration, source_hashes, dump, guard, Inputs
from src.ml.resource_profile import supervised

OUTPUTS = {'plan.json','geometry.json','category-errors.json','private-neighbours.jsonl',
    'text-structure.json','availability.json','private-workflow-evidence.jsonl','duplicates-exact.json',
    'private-exact-conflicts.json','duplicates-near.json','private-near-relations.jsonl',
    'urgency-errors.json','sampling.json','summary.json','progress.jsonl','resources.json'}


def run_path(ref):
    require(isinstance(ref,str) and re.fullmatch(r'runs/p097r66audit-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'audit run reference')
    parent=ROOT/'runs'; st=parent.lstat()
    require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'runs parent identity')
    path=ROOT/ref; st=path.lstat()
    require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400
            and path.resolve().is_relative_to(parent.resolve()),'audit run identity')
    return path


def jsonl(path,rows):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        for row in rows:
            stream.write(json.dumps(row,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n')


class Progress:
    def __init__(self,run=None):
        self.run=run; self.start=monotonic(); self.last=0.; self.process=psutil.Process(); self.peak=0

    def __call__(self,stage,quiet=False):
        now=monotonic(); self.peak=max(self.peak,self.process.memory_info().rss)
        require(self.peak<=2*1024**3,'audit sampled RSS limit')
        require(now-self.start<=1200,'audit wall limit')
        if quiet and now-self.last<5: return
        rec=dict(stage=stage,elapsed_seconds=now-self.start,sampled_rss_bytes=self.peak)
        if self.run:
            with (self.run/'progress.jsonl').open('a',encoding='utf-8',newline='\n') as stream:
                stream.write(json.dumps(rec,sort_keys=True)+'\n')
        print('R66_AUDIT_PROGRESS',stage,flush=True); self.last=now


def worker(mode,ref):
    run=run_path(ref) if ref else None
    guard([run] if run else [],allow_train=True)
    progress=Progress(run)
    try:
        c,design,environment=configuration(); progress('input verification')
        data=Inputs(design,progress); plan=data.plan(environment)
        if mode=='preflight':
            return dict(policy=POLICY,source_sha256=plan['source_sha256'],verified_input_files=len(plan['input_sha256']),
                train_rows=len(data.truth),category_rows=33986,urgency_oracle_rows=9713,
                sampling_inner_rows={str(f):len(ids) for f,ids in data.inner.items()},**FLAGS)
        require(run is not None,'run destination missing'); dump(run/'plan.json',plan)
        queries={t:query_ids(t,data.truth,data.groups) for t in LABELS}; selected={t:set(v) for t,v in queries.items()}
        records=[]; matrices=[]
        array,ids=data.cache(); index={i:j for j,i in enumerate(ids)}
        for task in LABELS:
            for fold in (0,1,2):
                tr,_=scopes(task,fold,data.truth,data.folds,data.gate)
                q=[(i,index[i]) for i in queries[task] if data.folds[i]==fold]
                rec,matrix=geometry_part(array,[index[i] for i in tr],q,ids,data.truth,data.groups,task,fold,'E0',data.wrong[task],progress)
                records.extend(rec); matrices.append(matrix); progress(f'E0 {task} fold={fold} complete')
        structure,availability,workflow=text_structure(data.data,data.truth,array,ids,data.pred,progress)
        dump(run/'text-structure.json',structure); dump(run/'availability.json',availability)
        jsonl(run/'private-workflow-evidence.jsonl',workflow); del array,structure,availability,workflow
        for task in LABELS:
            for fold in (0,1,2):
                array,ids=data.cache(task,fold); tr,ev=scopes(task,fold,data.truth,data.folds,data.gate)
                q=[(i,len(tr)+j) for j,i in enumerate(ev) if i in selected[task]]
                rec,matrix=geometry_part(array,list(range(len(tr))),q,ids,data.truth,data.groups,task,fold,'E1',data.wrong[task],progress)
                records.extend(rec); matrices.append(matrix); del array
                progress(f'E1 {task} fold={fold} complete')
        dump(run/'geometry.json',dict(by_class=geometry_summary(records),fold_distributions=matrices,
            new_classifier_metrics=False,semantic_bins=[.95,.99],**FLAGS))
        jsonl(run/'private-neighbours.jsonl',records)
        dump(run/'category-errors.json',dict(references=list(data.pred['EC']),by_class=data.commons['EC'],
            historical_metrics={cid:data.sealed[cid] for cid in data.pred['EC']},
            template_profiles=template_profiles(data.data,data.truth,data.groups),
            paired_disagreements=paired_disagreements('EC',data.truth,data.pred['EC']),**FLAGS))
        exact,private_exact=exact_views(data.data,data.truth)
        dump(run/'duplicates-exact.json',exact); dump(run/'private-exact-conflicts.json',private_exact)
        tc=design['text_relations']
        pool,coverage=candidate_pairs(data.data,data.groups,records,tc['large_block_pair_cap'],tc['global_candidate_pair_cap'],progress)
        relations,pairs=near_relations(data.data,data.truth,data.groups,pool,progress)
        dump(run/'duplicates-near.json',dict(coverage=coverage,relations=relations,**FLAGS))
        jsonl(run/'private-near-relations.jsonl',pairs); del pool,pairs,records
        progress('duplicate audit complete')
        dump(run/'urgency-errors.json',data.urgency_report()); progress('urgency audit complete')
        sampling={}
        for fold,inner in sorted(data.inner.items()):
            sampling[str(fold)]=sampling_report([label('EC',data.truth[i]) for i in inner],[data.groups[i] for i in inner],
                LABELS['EC'],design['sampling']['simulation_seeds'],progress)
        dump(run/'sampling.json',dict(folds=sampling,selected_policy=None,selected_loss=None,**FLAGS))
        data.history.recheck(progress)
        require(source_hashes()==plan['source_sha256'],'audit source changed during execution')
        progress('all modules complete')
        summary=dict(policy=POLICY,status='completed_zero_fit_train_only_exploratory',
            completed_97_fits=361,unused_nested_inner_fits=24,modules=['Q1_geometry','Q2_category','Q3_duplicates','Q4_text','Q5_availability','Q6_urgency','sampling'],
            geometry_queries={t:len(v) for t,v in queries.items()},sampler_variants=9,
            ai_provenance='qualitative_only_not_human_verified_or_ground_truth',manual_csv_required=False,
            B_configuration_selected=False,B_training_authorized=False,B_proposed_fits=6,**FLAGS)
        dump(run/'summary.json',summary)
        return dict(outputs=sorted(OUTPUTS-{'resources.json'}),summary=summary,source_sha256=plan['source_sha256'])
    except Exception as exc:
        if isinstance(exc,ValueError): print('R66_AUDIT_CONTRACT_ERROR',str(exc),flush=True)
        if run and not (run/'failure.json').exists():
            # All custom ValueError messages are fixed contract diagnostics, not ticket contents.
            dump(run/'failure.json',dict(status='failed_no_retry',error_type=type(exc).__name__,
                reason=str(exc) if isinstance(exc,ValueError) else 'inspect exception type and latest progress',**FLAGS))
        raise


def inspect_existing(verify=False):
    claim=load(safe(ROOT,CLAIM)); require(claim['policy']==POLICY,'claim policy'); run=run_path(claim['run'])
    if not (ROOT/COMPLETION).exists():
        out=dict(run=claim['run'],status='incomplete_or_failed_no_automatic_retry',new_fits=0)
        if (run/'failure.json').exists(): out['failure']=load(safe(run,'failure.json'))
        require(not verify,'completion receipt absent; preserve partial run and inspect --status')
        return out
    receipt=load(safe(ROOT,COMPLETION)); require(receipt['policy']==POLICY and receipt['run']==claim['run'],'completion identity')
    m=load(verified(run,'manifest.json',receipt['manifest_sha256']))
    require(m['status']=='completed' and set(m['files'])==OUTPUTS and m['policy']==POLICY,'audit manifest contract')
    require(all(m[k]==v for k,v in FLAGS.items()),'manifest scope flags')
    for name,pin in m['files'].items(): verified(run,name,pin)
    plan=load(safe(run,'plan.json')); summary=load(safe(run,'summary.json'))
    require(plan['source_sha256']==claim['source_sha256']==source_hashes(),'source drift since audit')
    require(summary['completed_97_fits']==361 and summary['unused_nested_inner_fits']==24
            and all(summary[k]==v for k,v in FLAGS.items()) and summary['B_training_authorized'] is False,'summary accounting/scope')
    require(plan['source_sha256']==m['source_sha256'],'manifest source provenance')
    return dict(run=claim['run'],status='completed',manifest_sha256=receipt['manifest_sha256'],
                verified_files=len(OUTPUTS),verification_scope='sealed_outputs_and_current_sources_no_data_or_metric_recalculation',**FLAGS)


def main():
    p=argparse.ArgumentParser(description=__doc__); mode=p.add_mutually_exclusive_group(required=True)
    for name in ('preflight','run','verify','status'): mode.add_argument('--'+name,action='store_true')
    args=p.parse_args(); c,design,environment=configuration()
    if args.verify or args.status:
        guard([],allow_train=False)
        if not (ROOT/CLAIM).exists():
            require(not args.verify,'audit claim absent')
            print('R66_AUDIT_NOT_STARTED'); return
        report=inspect_existing(args.verify); print(json.dumps(report,indent=2,ensure_ascii=False))
        print('R66_AUDIT_VERIFY_OK_NO_FIT' if args.verify else 'R66_AUDIT_STATUS_NO_FIT'); return
    if args.run and (ROOT/CLAIM).exists():
        guard([],allow_train=False); report=inspect_existing(False)
        print(json.dumps(report,indent=2)); print('R66_AUDIT_EXISTING_RUN_NO_RETRY'); return
    ref=None; run=None
    if args.run:
        require(not (ROOT/COMPLETION).exists(),'orphan completion receipt')
        parent=ROOT/'runs'; st=parent.lstat()
        require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'runs parent identity')
        ref='runs/p097r66audit-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
        run=ROOT/ref; run.mkdir(exist_ok=False)
        dump(ROOT/CLAIM,dict(policy=POLICY,run=ref,source_sha256=source_hashes(),**FLAGS))
    budget=design['proposed_resource_budget']
    status,value,resources=supervised(worker,('preflight' if args.preflight else 'run',ref),
        timeout=budget['wall_budget_seconds'],rss_limit=budget['sampled_RSS_limit_bytes'])
    if status!='ok':
        if run:
            if not (run/'failure.json').exists(): dump(run/'failure.json',dict(status='failed_no_retry',error_type=value,resources=resources,**FLAGS))
            print('R66_AUDIT_FAILED_PRESERVED',ref,value,flush=True)
        else: print('R66_AUDIT_PREFLIGHT_FAILED',value,flush=True)
        raise SystemExit(1)
    if args.preflight:
        print(json.dumps(dict(result=value,resources=resources),indent=2)); print('R66_AUDIT_PREFLIGHT_OK_NO_FIT'); return
    require(set(value['outputs'])==OUTPUTS-{'resources.json'} and source_hashes()==value['source_sha256'],'audit output/source drift')
    dump(run/'resources.json',dict(**resources,compute_scope='CPU zero-fit diagnostics; not inference benchmark'))
    files={name:digest(safe(run,name)) for name in sorted(OUTPUTS)}
    dump(run/'manifest.json',dict(policy=POLICY,status='completed',files=files,source_sha256=value['source_sha256'],**FLAGS))
    pin=digest(safe(run,'manifest.json')); dump(ROOT/COMPLETION,dict(policy=POLICY,run=ref,manifest_sha256=pin,**FLAGS))
    print(json.dumps(dict(run=ref,manifest_sha256=pin,summary=value['summary']),indent=2))
    print('R66_AUDIT_COMPLETE_TRAIN_ONLY_ZERO_FIT',flush=True)


if __name__=='__main__':
    main()
