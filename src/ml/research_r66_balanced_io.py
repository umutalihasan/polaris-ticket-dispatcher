"""Explicit pinned evidence, train scopes and artifact I/O for R6.6.B."""
from collections import Counter
from importlib import metadata
import csv
import json
import os
from pathlib import Path
import re
import stat
import sys

import numpy as np

from src.ml.research_r6_preflight import require,safe,verified,digest,load,read_csv,train_index,folds_index,column
from src.ml.research_r6_neural import eligible
from src.ml.research_r6_hybrid import id_hash
from src.ml.research_r66_audit import restore_inner
from src.ml.research_r66_audit_io import History,read_predictions,source_lineage,source_hashes as audit_sources
from src.ml.research_r66_balanced import POLICY,CLASSES,FLAGS,make_payload,audit_parity,exposure,array_hash

ROOT=Path(__file__).resolve().parents[2]
CONFIG='configs/praktikum09-r66-b-s5a.json'
PROPOSAL='configs/praktikum09-r66-b-s5a-proposal.json'
PROPOSAL_PIN='5bc2cfe711655cba3105a39d4bc927fcc704ad6ea508667564abbcaf23a0de57'
AUDIT='runs/p097r66audit-20261127T182328Z-d8e1a98e'
AUDIT_PIN='697b9757dd6c4e83ee205ecb3a95c06c445e47eaf31023d9df577224e5add2df'
CLAIM='runs/p097r66b-claim-v1.json'
COMPLETION='runs/p097r66b-completion-v1.json'
TRAIN='data/external/endava-real/prepared/train.csv'
MODEL_DIR='runs/p097r3-models/S02'
SOURCES=(CONFIG,PROPOSAL,'scripts/run_praktikum09_r66_balanced.py',
    'src/ml/research_r66_balanced.py','src/ml/research_r66_balanced_io.py','src/ml/research_r66_balanced_gpu.py',
    'tests/test_ml_research_r66_balanced.py','src/ml/research_r6_neural_gpu.py',
    'src/ml/research_r6_hybrid_gpu.py','src/ml/research_r3_encoder.py','src/ml/research_r4.py',
    'src/ml/research_r6_neural.py','src/ml/research_r6_hybrid.py','src/ml/research_r66_audit.py',
    'src/ml/research_r66_audit_io.py','src/ml/research_r6_preflight.py','src/ml/resource_profile.py','src/text.py')


def source_hashes():
    out={}
    for name in SOURCES:
        if name.startswith('tests/'):
            p=ROOT
            for part in Path(name).parts:
                p=p/part; st=p.lstat()
                require(not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'test source link')
            require(p.is_file() and p.stat().st_nlink==1,'test source regular file')
        else: p=safe(ROOT,name)
        out[name]=digest(p)
    return out


def dump(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False); stream.write('\n')


def append(path,value):
    with path.open('a',encoding='utf-8',newline='\n') as stream:
        stream.write(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n')


def run_path(ref):
    require(isinstance(ref,str) and re.fullmatch(r'runs/p097r66b-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'B run path')
    path=ROOT
    for part in Path(ref).parts:
        path=path/part; st=path.lstat()
        require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'B run directory identity')
    return path


def guard(writes,allow_train):
    data=(ROOT/'data').resolve(); train=(ROOT/TRAIN).resolve(); runs=(ROOT/'runs').resolve(); model=(ROOT/MODEL_DIR).resolve()
    def hook(event,args):
        if event in ('os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(args[0])).resolve()
            if p.is_relative_to(data) or (p.is_relative_to(runs) and not p.is_relative_to(model)):
                raise PermissionError('R66B_ENUMERATION_BLOCKED')
        if event!='open' or not isinstance(args[0],(str,bytes,os.PathLike)): return
        p=Path(os.fsdecode(args[0])).resolve(); flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
        writing=bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if p.is_relative_to(data) and (p!=train or writing or not allow_train): raise PermissionError('R66B_DATA_ACCESS_BLOCKED')
        if writing and p.is_relative_to(ROOT) and not any(p==w or (w.is_dir() and p.is_relative_to(w)) for w in writes):
            raise PermissionError('R66B_HISTORICAL_OR_SOURCE_WRITE_BLOCKED')
    sys.addaudithook(hook)


def config(cpu=True):
    c=load(safe(ROOT,CONFIG)); p=load(verified(ROOT,PROPOSAL,PROPOSAL_PIN))
    require(c['policy']==POLICY and c['proposal_path']==PROPOSAL and c['proposal_sha256']==PROPOSAL_PIN,'B accepted proposal identity')
    require(c['encoder_fit_budget']==c['hybrid_fit_budget']==3 and c['total_fit_budget']==6
        and c['historical_completed_fits']==361 and c['unused_nested_inner_fits']==24,'B budget drift')
    require(c['new_optimizer_smoke_steps']==0 and c['automatic_training_retry'] is False
        and c['new_numbered_OPT_decisions']==[] and all(c[k]==v for k,v in FLAGS.items()),'B scope drift')
    require(c['execution_by']=='user_console_only' and c['manual_execution_authorized'] is True
        and c['assistant_execution_authorized'] is False,'manual execution boundary')
    require((c['audit_run'],c['audit_manifest_sha256'])==(AUDIT,AUDIT_PIN)
        and c['claim']==CLAIM and c['completion']==COMPLETION,'B evidence/destinations')
    require((c['encoder_timeout_seconds'],c['extraction_timeout_seconds'],c['hybrid_timeout_seconds'],c['hybrid_rss_limit_bytes'])
        ==(900,1800,180,2*1024**3),'B resource drift')
    require(p['sampler']['beta']==.99 and p['sampler']['replacement'] is True and p['sampler']['epochs']==3
        and p['minimum_category_macro_F1']==.72 and p['labels']==list(CLASSES),'B policy drift')
    require(p['loss']['self_normalize_batch_weights'] is False and p['loss']['recompute_weights_on_resampled_rows'] is False,'B loss drift')
    environment=None
    if cpu:
        require(sys.version.split()[0]==c['cpu_python']=='3.15.2','original CPU Python 3.15.2 required')
        packages={k:metadata.version(k) for k in c['cpu_packages']}; require(packages==c['cpu_packages'],'CPU dependency mismatch; no upgrade')
        for k in ('psutil','threadpoolctl'): packages[k]=metadata.version(k)
        environment=dict(python=sys.version.split()[0],packages=packages)
    return c,p,environment


def audit_file(manifest,name):
    require(name in ('plan.json','summary.json','sampling.json','category-errors.json'),'unlisted Aplus member')
    return load(verified(ROOT,AUDIT+'/'+name,manifest['files'][name]))


def pinned_preflight_config(audit_plan,history):
    """Follow the sealed source-config pin, not optional audit input inventory."""
    runtime='configs/praktikum09-r66-audit.json'
    old='configs/praktikum09-r6-preflight.json'
    source_pin=audit_plan.get('source_sha256',{}).get(runtime)
    require(isinstance(source_pin,str) and re.fullmatch(r'[a-f0-9]{64}',source_pin),
        'Aplus runtime config source pin missing or invalid')
    cfg=load(history.direct(runtime,source_pin))
    require(cfg.get('policy')=='endava-r66-a-plus-audit-v1','Aplus runtime config identity')
    pin=cfg.get('preflight_config_sha256')
    require(isinstance(pin,str) and re.fullmatch(r'[a-f0-9]{64}',pin),
        'Aplus legacy preflight config pin missing or invalid')
    inventoried=audit_plan.get('input_sha256',{}).get(old)
    require(inventoried is None or inventoried==pin,'Aplus legacy preflight config conflicting pins')
    return load(history.direct(old,pin))


def input_context(c,proposal,references=False,build_payloads=True):
    am=load(verified(ROOT,AUDIT+'/manifest.json',AUDIT_PIN)); require(am['status']=='completed' and len(am['files'])==16,'Aplus completion')
    ap=audit_file(am,'plan.json'); summary=audit_file(am,'summary.json')
    require(summary['completed_97_fits']==361 and summary['unused_nested_inner_fits']==24
        and summary['B_training_authorized'] is False and not any(summary[k] for k in FLAGS),'Aplus scope/accounting')
    require(audit_sources()==ap['source_sha256'],'completed Aplus sources changed')
    design_path='configs/praktikum09-r66-audit-draft.json'; design=load(verified(ROOT,design_path,ap['source_sha256'][design_path]))
    history=History(design); old=pinned_preflight_config(ap,history)
    truth=train_index(history.direct(TRAIN,design['inputs']['train']['sha256']),old)
    _,rows=read_csv(safe(ROOT,TRAIN)); data={r['id']:r for r in rows}; require(list(data)==list(truth),'B train order')
    fp=history.direct(old['fold_path'],old['fold_sha256']); folds,ng=folds_index(fp,truth); headers,rows=read_csv(fp)
    ik=column(headers,('id','row_id','ticket_id')); gk=column(headers,('group','group_id','group_key','group_hash','group_sha256','group_fingerprint','group_sha','group_digest','text_group'))
    groups={r[ik]:r[gk] for r in rows}; require(ng==32443,'B frozen groups')
    nplan=history.json('neural','plan.json'); source_lineage(history,nplan)
    require(nplan['train_sha256']==old['train_sha256'] and nplan['fold_sha256']==old['fold_sha256'],'FT02 input lineage')
    # Verify existing pinned factory dependencies without rerunning historical prepare/controllers.
    legacy=load(safe(ROOT,'configs/praktikum09-r6-neural.json'))
    for name,pin in legacy['source_pins'].items():
        require(name.startswith(('src/','scripts/','configs/')) or name in
            ('contracts/domain-profiles.json','contracts/taxonomy.json','requirements-lock.txt'),'legacy source allowlist')
        history.direct(name,pin)
    gr=nplan['gate_ref']; _,rows=read_csv(history.direct(gr['path'],gr['sha256'])); gate={}
    for r in rows:
        i=r['id']; require(i in truth and i not in gate and int(r['fold'])==folds[i] and r['predicted'] in ('0','1'),'B fixed gate row')
        gate[i]=r['predicted']
    require(set(gate)==set(truth) and sum(v=='0' for v in gate.values())==9663
        and sum(truth[i][2]=='0' and gate[i]=='1' for i in truth)==15,'B fixed gate coverage')
    sampling=audit_file(am,'sampling.json'); records=[]; payloads={}; scopes={}
    for f in (0,1,2):
        rec=next(r for r in nplan['splits'] if r['task']=='EC' and r['fold']==f)
        chosen=proposal['fold_contract'][f]
        require(all(chosen[k]==rec[k] for k in ('fit_rows','inner_rows','fit_id_sha256','inner_id_sha256','outer_id_sha256'))
            and chosen['inner_seed_index']==rec['seed_index'],'accepted inner identities')
        tr=restore_inner(rec,truth,folds,groups); st=set(tr)
        outer=[i for i in truth if folds[i]!=f and eligible('EC',truth[i])]
        iv=[i for i in outer if i not in st]; ev=[i for i in truth if folds[i]==f and eligible('EC',truth[i])]
        require(id_hash(iv)==rec['inner_id_sha256'] and id_hash(ev)==rec['outer_id_sha256'],'B inner/eval identity')
        require(not {groups[i] for i in outer}&{groups[i] for i in ev},'B outer group leakage')
        labels=[truth[i][0] for i in tr]; gg=[groups[i] for i in tr]
        payload=make_payload(labels,gg,90400+f) if build_payloads else None
        if payload is not None: audit_parity(payload,labels,sampling['folds'][str(f)]['policies']['S5a'])
        require(id_hash(tr)==ap['inner_fit_id_sha256'][str(f)],'Aplus/FT02 identity parity')
        hashes={k:array_hash(v) for k,v in payload.items()} if payload is not None else None
        records.append(dict(fold=f,split=rec,train_ids=id_hash(outer),eval_ids=id_hash(ev),
            outer_train_rows=len(outer),eval_rows=len(ev),seed=90400+f,optimizer_steps=chosen['optimizer_steps'],
            payload_arrays_sha256=hashes,exposure=exposure(payload,labels,gg) if payload is not None else None,source_checkpoint='original_pretrained_S02'))
        payloads[f]=payload; scopes[f]=(tr,iv,outer,ev)
    context=dict(truth=truth,data=data,folds=folds,groups=groups,gate=gate,records=records,payloads=payloads,scopes=scopes,
        history=history,train_sha256=old['train_sha256'],fold_sha256=old['fold_sha256'],gate_sha256=gr['sha256'],audit_source_sha256=ap['source_sha256'])
    if references:
        refs={}; sealed=audit_file(am,'category-errors.json')['historical_metrics']
        for tag,cid in (('r4','R4-EC04'),('r63','R6-A02')):
            _,pred=read_predictions(history.file(tag,f'candidates/{cid}/predictions.csv'),truth,folds,'EC')
            require(set(pred)==set(truth),'B reference all-train coverage'); refs[cid]=pred
        for cid,tag in (('R6-H01','hybrid'),('R6-FT02','neural')):
            pred={}
            for f in (0,1,2):
                _,part=read_predictions(history.file(tag,f'candidates/{cid}/fold{f}/predictions.csv'),truth,folds,'EC')
                require(list(part)==scopes[f][3] and not set(part)&set(pred),'B reference fold order'); pred.update(part)
            refs[cid]=pred
        nr=history.json('neural','report.json'); sealed['R6-FT02']=next(r['metrics'] for r in nr['candidates'] if r['id']=='R6-FT02')
        _,urg=read_predictions(history.file('r4','candidates/R4-EU04/predictions.csv'),truth,folds,'EU')
        context.update(references=refs,reference_metrics=sealed,
            fixed_urgency={i:urg[i] if gate[i]=='0' else '3' for i in truth},
            reference_hybrid_weights={f:history.json('hybrid',f'candidates/R6-H01/fold{f}/result.json')['weights'] for f in (0,1,2)})
    return context


def save_payload(path,payload):
    with path.open('xb') as f: np.savez(f,**payload)


def read_payload(path):
    with np.load(path,allow_pickle=False) as f:
        require(set(f.files)=={'q','base_weights','corrected_weights','orders'},'stored payload members')
        return {k:f[k] for k in f.files}


def write_predictions(path,ids,fold,scores):
    require(scores.shape==(len(ids),len(CLASSES)),'B prediction shape')
    with path.open('x',encoding='utf-8',newline='') as f:
        w=csv.writer(f); w.writerow(['id','fold','predicted','confidence','score_semantics',*['score_'+c for c in CLASSES]])
        for i,p in zip(ids,scores): w.writerow([i,fold,CLASSES[int(p.argmax())],float(p.max()),'raw_probability',*map(float,p)])


def worker_contract(ref,fold,stage):
    run=run_path(ref); claim=load(safe(ROOT,CLAIM)); plan=load(verified(run,'plan.json',claim['plan_sha256']))
    require(claim['policy']==POLICY and claim['run']==ref and not (run/'manifest.json').exists(),'B worker claim/seal')
    require(plan['source_sha256']==source_hashes(),'B worker source drift')
    require(fold in (0,1,2) and stage in ('encoder','extraction','hybrid'),'B worker stage')
    ticket_name={'encoder':'encoder-attempt.json','extraction':'extraction-ticket.json','hybrid':'hybrid-attempt.json'}[stage]
    dest=run/f'fold{fold}'; ticket=load(safe(dest,ticket_name))
    require(ticket['fold']==fold and ticket['plan_sha256']==claim['plan_sha256'] and ticket['stage']==stage,'B worker ticket')
    return run,dest,plan
