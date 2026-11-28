"""R6.1: deterministic zero-fit discovery, never validation/final test."""
import csv
import json
import os
import sys
import uuid
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from src.ml.research_r6_preflight import (require, verified, safe, digest, load, manifest, policy, train_index, folds_index, expected_ids, registry_summary, read_csv)
from src.ml.research_r6_preflight_fix import score_inventory
from src.ml.research_r6_decision import (category_policies, measures, matrix, sweep, curve_rows, summarize_curve, binary_ap, baseline_urgency, FAMILIES, MULTIPLIERS)
ROOT=Path(__file__).resolve().parents[1]
FIX='runs/p097r6preflightfix-20261127T131927Z-cdd5dd99'
FIX_SHA='d2f8e79729f19147b0a2b3f5a0c1405d61442c53cf64cb58a4303df6383c0793'
PINS={
 'configs/praktikum09-r6-preflight.json':'d48435685de9bbb3241d37db350083e5143f7065a322b890748a0e64f989c3cd',
 'src/ml/research_r6_preflight.py':'4fcb5ded480cead26e39d3034d7e3cbc363659cd27575c56280d06a3d7ff790b',
 'scripts/run_praktikum09_r6_preflight.py':'bd84f819b42c11117008e58c2824c8efc0fcb30a2ee9dea77e30dfe3e98c996e',
 'src/ml/research_r6_preflight_fix.py':'0fc095233cffb6a2ac3010077c8a2e26d4829780a619ddcb5119cd3beff74e3d',
 'scripts/run_praktikum09_r6_preflight_fix.py':'2e72929cdae4e6582f953b71ec9aedb999b8b934b31726508630026733014a60',
}
D_IDS=('R2-EC01','R4-EC01','R4-EC04','EU-F05-W03-R00-M00-N00','EU-F05-W04-R00-M00-N00','R3-EU04','R4-EU01','R4-EU04')

def dumps(v): return json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
def serial_metrics(cm):
    m=measures(cm)
    return {k:v.tolist() for k,v in m.items()}|{'confusion_matrix':cm.tolist()}
def choose_category(rows):
    return max(rows,key=lambda x:(x[0]['macro'],x[0]['weighted'],-x[0]['changed'],-x[0]['w1'],-x[0]['w3']))

def main():
    require(len(sys.argv)==1,'R6.1 accepts no arguments')
    for n,h in PINS.items(): verified(ROOT,n,h)
    c=load(safe(ROOT,next(iter(PINS)))); policy(c)
    require(tuple(c['decision_candidates'])==D_IDS,'active shortlist mismatch')
    data=(ROOT/'data').resolve(); allowed=(ROOT/c['train_path']).resolve(); runs=(ROOT/'runs').resolve(); active_output=None
    def guard(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes,os.PathLike)): return
        path=Path(os.fsdecode(args[0])).resolve(); flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
        writing=bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if path.is_relative_to(data) and (path!=allowed or writing): raise PermissionError('R6 DATA ACCESS BLOCKED')
        if writing and path.is_relative_to(runs) and (active_output is None or not path.is_relative_to(active_output)): raise PermissionError('HISTORICAL RUN WRITE BLOCKED')
    sys.addaudithook(guard)
    fixfiles=manifest(ROOT,FIX,FIX_SHA); fix=load(verified(ROOT,FIX+'/report.json',fixfiles['report.json']))
    require(fix['policy']=='endava-r6-preflight-v2-schema-fix-v1' and fix['run']==FIX,'wrong preflight report')
    require(fix['source_sha256']==PINS and not any(fix[k] for k in ('real_data_training','validation_read','final_test_read','freeze_authorized','new_cv_fits','new_benchmark_fits')),'preflight scope/provenance')
    pre=fix['result']; require(pre['eligible_for_r6_1_review'] and pre['active_oracle_score_verified']==8 and pre['active_urgency_serving_verified']==5 and pre['inventory_status_counts']=={'SCORE_COLUMNS_VERIFIED':63,'SCORE_POLICY_REVIEW':3},'preflight not eligible')
    old_reports={x['id']:x for x in pre['score_inventory']}; require(len(old_reports)==66,'inventory identity')
    manifests={r:manifest(ROOT,r,h) for r,h in c['runs'].items()}
    for n,h in c['sources'].items(): verified(ROOT,n,h)
    train=train_index(verified(ROOT,c['train_path'],c['train_sha256']),c); folds,ng=folds_index(verified(ROOT,c['fold_path'],c['fold_sha256']),train)
    rr=c['registry_run']; reg=load(verified(ROOT,rr+'/registry.json',manifests[rr]['registry.json'])); registry_summary(reg,c); byid={r['id']:r for r in reg}
    sources={n:digest(safe(ROOT,n)) for n in (*PINS,'src/ml/research_r6_decision.py','scripts/run_praktikum09_r6_decision.py')}
    def inspect(id,serv=None):
        r=byid[id]; run=r['run']; name='candidates/'+id+'/predictions.csv'; record='candidates/'+id+'/candidate.json'; files=manifests[run]; old=old_reports[id]
        require(old['historical_run']==run and old['prediction_sha256']==files[name] and old['candidate_metadata_sha256']==files[record],'preflight candidate pin mismatch')
        meta=load(verified(ROOT,run+'/'+record,files[record])); require(all(meta.get(k)==r[k] for k in ('id','spec','metrics','fingerprint','run','status')),'metadata parity')
        path=verified(ROOT,run+'/'+name,files[name]); report,aligned=score_inventory(path,{**r,**({'score_semantics':meta['score_semantics']} if 'score_semantics' in meta else {})},train,folds,c,serv)
        for k in ('status','oracle_score_audit','serving_score_audit','u0_end_to_end'):
            require(report.get(k)==old.get(k),'preflight replay mismatch '+id+' '+k)
        require(report['confusion_matrix_parity'],'hard-label parity')
        if id==c['gate']: return aligned
        require(report['oracle_scores_usable'] and report['oracle_score_audit']['kinds']==['probability'],'not probability-ready')
        if r['spec']['task']=='EU': require(report['serving_scores_usable'] and report['score_union_audit']['kinds']==['probability'],'incomplete serving scope')
        _,rows=read_csv(path); idx={x['id']:x for x in rows}; labels=r['metrics']['labels']; ids=sorted(set(expected_ids(r['spec']['task'],train,c))|(serv or set()))
        scores=np.asarray([[float(idx[i]['score_'+l]) for l in labels] for i in ids],dtype=np.float64); pred=np.asarray([labels.index(aligned[i]) for i in ids],dtype=np.int64)
        require(digest(path)==files[name],'prediction drift')
        return ids,scores,pred
    gate=inspect(c['gate']); serving={i for i,p in gate.items() if p=='0'}; require(len(gate)==33995 and len(serving)==9663 and sum(train[i][1]=='1' for i in serving)==98,'gate replay mismatch')
    oracle=set(expected_ids('EU',train,c)); union=sorted(oracle|serving); require(len(union)==9811,'urgency union mismatch')
    outside_na=len(train)-len(union); require(all(train[i][2]=='3' for i in set(train)-set(union)),'outside union not NA')
    cat_ids=sorted(expected_ids('EC',train,c)); cy=np.array([c['category_labels'].index(train[i][0]) for i in cat_ids]); cat_reports=[]; cat_masks={}; cat_rows=[]
    for j,id in enumerate(D_IDS[:3],1):
        ids,scores,pred=inspect(id); require(ids==cat_ids,'category scope')
        rows=category_policies(cy,scores,pred,c['category_labels']); best=choose_category(rows)
        for n,(r,p) in enumerate(rows): cat_rows.append(dict(candidate=id,point=n,**r))
        for name,arr in ((f'EC{j}_anchor',pred),(f'EC{j}_best',best[1])):
            correct={i for i,ok in zip(ids,arr==cy) if ok}; cat_masks[name]=(np.array([i in correct for i in union]),len(correct-set(union)))
        cat_reports.append(dict(candidate=id,anchor=rows[0][0],best=best[0],target_points=sum(x[0]['macro']>=.72 for x in rows)))
    base=ROOT/'runs'; require(base.is_dir() and not base.is_symlink() and not getattr(base.lstat(),'st_file_attributes',0)&0x400,'unsafe runs directory')
    run=base/('p097r6decision-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]); run.mkdir(exist_ok=False); active_output=run.resolve()
    y=np.array([int(train[i][2]) for i in union]); o=np.array([i in oracle for i in union]); s=np.array([i in serving for i in union]); eu_reports=[]; point_count=0
    with (run/'urgency_curves.csv').open('x',newline='',encoding='utf-8') as f:
        writer=None
        for id in D_IDS[3:]:
            ids,scores,pred=inspect(id,serving); require(ids==union,'urgency scope')
            oc,cc,joint=baseline_urgency(y,pred,o,s,outside_na,cat_masks)
            require(oc.tolist()==byid[id]['metrics']['confusion_matrix'],'baseline oracle mismatch')
            cm=measures(cc); prev=old_reports[id]['u0_end_to_end']; require(int(cm['tp'][0])==prev['tp'] and int(cm['fp'][0])==prev['false_alarms'],'baseline serving mismatch')
            for historical in pre['gate_diagnostics']:
                if historical['chain']==c['gate']+'+'+id: require(abs(float(cm['macro'])-historical['conditional_macro'])<1e-12,'conditional macro parity')
            joint_pins={'EU-F05-W03-R00-M00-N00':('EC1_anchor',26124),'R4-EU01':('EC2_anchor',26218),'R4-EU04':('EC3_anchor',26246)}
            if id in joint_pins:
                key,count=joint_pins[id]; require(joint[key]==count,'historical joint parity')
            entry=dict(candidate=id,baseline={'oracle':serial_metrics(oc),'conditional':serial_metrics(cc),'joint_correct':joint},families={})
            for family in FAMILIES:
                res=sweep(y,scores,pred,o,s,cat_masks,family); rows=list(curve_rows(id,family,res,outside_na)); point_count+=len(rows)
                if writer is None: writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader()
                writer.writerows(rows)
                summary=summarize_curve(rows); summary['oracle_average_precision']=binary_ap(res['key'][o],y[o]==0)
                # AP for gated ranking: rejected true positives remain in full denominator.
                ap=binary_ap(res['key'][s],y[s]==0); summary['serving_rank_ap_full_positive_denominator']=ap*int((s&(y==0)).sum())/1171 if ap is not None else None
                for key,v in list(summary.items()):
                    if isinstance(v,dict) and 'point' in v:
                        i=v['point']; mat=res['conditional_cm'][i].copy(); mat[3,3]+=outside_na
                        summary[key]={**v,'oracle_confusion_matrix':res['oracle_cm'][i].tolist(),'conditional_confusion_matrix':mat.tolist()}
                entry['families'][family]=summary
            eu_reports.append(entry)
    (run/'category_grid.json').write_text(dumps(cat_rows),encoding='utf-8')
    require(sources=={n:digest(safe(ROOT,n)) for n in sources},'source drift')
    report=dict(policy='endava-r6-1-zero-fit-v1',run=run.relative_to(ROOT).as_posix(),status='exploratory_not_nested_verified',new_cv_fits=0,new_benchmark_fits=0,real_data_training=False,validation_read=False,final_test_read=False,freeze_authorized=False,deployable=False,source_sha256=sources,preflight_run=FIX,preflight_manifest_sha256=FIX_SHA,train_sha256=c['train_sha256'],fold_sha256=c['fold_sha256'],historical_manifests=c['runs'],manifest_file_checks=sum(map(len,manifests.values())),fold_groups=ng,targets=c['targets'],taxonomy=c['taxonomy'],category_scope=len(cat_ids),urgency_oracle_scope=len(oracle),urgency_serving_scope=len(serving),urgency_union_scope=len(union),conditional_scope=len(train),joint_denominator=len(cat_ids),unsupported_category_rows=len(train)-len(cat_ids),working_guardrails={'oracle_precision':.4,'oracle_fpr_max':.15,'hard_gate':False},category_multipliers=MULTIPLIERS,category_policy_count=len(cat_rows),urgency_curve_point_count=point_count,score_policy_review=[old_reports[i] for i in sorted(old_reports) if old_reports[i]['status']=='SCORE_POLICY_REVIEW'],category=cat_reports,urgency=eu_reports,limitations=['Pooled OOF policy selection is adaptive and exploratory; R6.2 required.','Raw scores are not calibrated probabilities.','Joint counts use eligible category rows and fixed Type gate; unsupported categories not reassigned.','Conditional metrics use U0/U1/U2/N/A; not the 3-class urgency acceptance metric.','Working guardrails are diagnostic only.','No threshold deployment or freeze authorized.'])
    (run/'report.json').write_text(dumps(report),encoding='utf-8')
    payload={n:digest(run/n) for n in ('report.json','category_grid.json','urgency_curves.csv')}; (run/'manifest.json').write_text(dumps({'status':'completed','deployable':False,'files':payload}),encoding='utf-8')
    summary={k:report[k] for k in ('run','status','category_policy_count','urgency_curve_point_count','validation_read','final_test_read','new_cv_fits','new_benchmark_fits')}; summary['manifest_sha256']=digest(run/'manifest.json'); summary['category']=[{'candidate':r['candidate'],'macro':r['best']['macro'],'w1':r['best']['w1'],'w3':r['best']['w3']} for r in cat_reports]; summary['urgency']=[{'candidate':r['candidate'],'families':{f:{'recall_feasible':v['recall_feasible'],'all_quality_targets':v['all_quality_targets'],'best_macro_at_both_recalls':None if not v['best_macro_at_both_recalls'] else {k:v['best_macro_at_both_recalls'][k] for k in ('threshold','oracle_macro','oracle_recall','e2e_recall','oracle_precision','e2e_precision','e2e_fp')}} for f,v in r['families'].items()}} for r in eu_reports]; summary['review_candidates']=[x['id'] for x in report['score_policy_review']]
    print(dumps(summary)); print('R6_1_ZERO_FIT_DISCOVERY_COMPLETE_NO_VALIDATION')
if __name__=='__main__': main()
