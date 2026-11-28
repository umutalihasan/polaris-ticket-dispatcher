"""Additive evidence-only rerun. No GPU rerun or fit."""
import json
import os
import sys
import uuid
from pathlib import Path
from datetime import datetime,timezone
from src.ml.research_r6_preflight import load, digest, require, safe, verified, policy
from src.ml.research_r6_preflight_fix import evidence

ROOT=Path(__file__).resolve().parents[1]
PINS={
 'configs/praktikum09-r6-preflight.json':'d48435685de9bbb3241d37db350083e5143f7065a322b890748a0e64f989c3cd',
 'src/ml/research_r6_preflight.py':'4fcb5ded480cead26e39d3034d7e3cbc363659cd27575c56280d06a3d7ff790b',
 'scripts/run_praktikum09_r6_preflight.py':'bd84f819b42c11117008e58c2824c8efc0fcb30a2ee9dea77e30dfe3e98c996e',
}
SOURCES=tuple(PINS)+('src/ml/research_r6_preflight_fix.py','scripts/run_praktikum09_r6_preflight_fix.py')


def main():
    require(len(sys.argv)==1,'evidence-only runner takes no arguments')
    for n,h in PINS.items(): verified(ROOT,n,h)
    c=load(safe(ROOT,next(iter(PINS)))); policy(c)
    data=(ROOT/'data').resolve(); allowed=(ROOT/c['train_path']).resolve()
    runs=(ROOT/'runs').resolve(); active_output=None
    def guard(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes,os.PathLike)): return
        path=Path(os.fsdecode(args[0])).resolve()
        flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
        writing=bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if path.is_relative_to(data) and (path!=allowed or writing): raise PermissionError('R6 DATA ACCESS BLOCKED')
        if writing and path.is_relative_to(runs) and (active_output is None or not path.is_relative_to(active_output)): raise PermissionError('HISTORICAL RUN WRITE BLOCKED')
    sys.addaudithook(guard)
    sources={n:digest(safe(ROOT,n)) for n in SOURCES}
    result=evidence(ROOT,c)
    require(sources=={n:digest(safe(ROOT,n)) for n in SOURCES},'source drift')
    reports=result['score_inventory']; active=[x for x in reports if x['active_reference']]
    result['all_active_oracle_scores_verified']=len(active)==8 and all(x['oracle_scores_usable'] for x in active)
    result['all_active_urgency_serving_scores_verified']=sum(x['task']=='EU' and x['serving_scores_usable'] for x in active)==5
    result['eligible_for_r6_1_review']=result['all_active_oracle_scores_verified'] and result['all_active_urgency_serving_scores_verified'] and result['fixed_gate']['hard_labels_verified']
    # Eligibility is not authorization; no threshold search in this runner.
    report=dict(policy='endava-r6-preflight-v2-schema-fix-v1',base_policy=c['policy'],mode='evidence',new_cv_fits=0,new_benchmark_fits=0,real_data_training=False,synthetic_optimizer_steps=0,validation_read=False,final_test_read=False,deployable=False,freeze_authorized=False,source_sha256=sources,previous_gpu_smoke_rerun=False,result=result)
    base=ROOT/'runs'; require(base.is_dir() and not base.is_symlink() and not getattr(base.lstat(),'st_file_attributes',0)&0x400,'unsafe runs directory')
    run=base/('p097r6preflightfix-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]); run.mkdir(exist_ok=False); active_output=run.resolve()
    report['run']=run.relative_to(ROOT).as_posix(); out=run/'report.json'; out.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    (run/'manifest.json').write_text(json.dumps({'status':'completed','deployable':False,'files':{'report.json':digest(out)}},indent=2)+'\n',encoding='utf-8')
    summary={k:result[k] for k in ('manifest_count','manifest_file_checks','source_checks','inventory_counts','inventory_status_counts','fixed_gate','score_verified_candidates','active_oracle_score_verified','active_urgency_serving_verified','eligible_for_r6_1_review','threshold_research_ready')}
    summary['active_candidates']=[{k:x.get(k) for k in ('id','status','raw_score_semantics_counts','oracle_score_audit','serving_score_audit','u0_end_to_end')} for x in active]
    summary.update(run=report['run'],manifest_sha256=digest(run/'manifest.json'),new_cv_fits=0,new_benchmark_fits=0,validation_read=False,final_test_read=False)
    print(json.dumps(summary,ensure_ascii=True,indent=2,allow_nan=False)); print('R6_PREFLIGHT_FIX_REPORT_OK_NO_REAL_FIT')

if __name__=='__main__': main()
