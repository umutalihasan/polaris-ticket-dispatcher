"""Exact allowlisted train/run adapters for manual R6.6.A+ execution."""
from collections import Counter
from importlib import metadata
import json
import os
from pathlib import Path
import re
import stat
import sys

import numpy as np

from src.ml.research_r6_preflight import require, safe, verified, digest, load, read_csv, train_index, folds_index, column
from src.ml.research_r6_neural import LABELS, eligible, label
from src.ml.research_r6_hybrid import scopes, validate_array, id_hash
from src.ml.research_r66_audit import POLICY, FLAGS, common_errors, restore_inner, urgency_errors, paired_disagreements

ROOT = Path(__file__).resolve().parents[2]
CONFIG = 'configs/praktikum09-r66-audit.json'
DESIGN = 'configs/praktikum09-r66-audit-draft.json'
DESIGN_PIN = 'b2f7aa5f0abf7cfd9103d83e79d92ad303a38ae0e1d0f0aab5ab9bc9b6800f1f'
TRAIN = 'data/external/endava-real/prepared/train.csv'
GATE = 'runs/p097-20261126T155058Z-5133410f/candidates/ET-F03-W04-R00-M01-N00/predictions.csv'
GATE_PIN = 'c91d1ce24f1c99b529c04062ec8cbe5dc153a73141713a8a5b733814bdc3cbd6'
OLD = 'configs/praktikum09-r6-preflight.json'
CLAIM = 'runs/p097r66audit-claim-v1.json'
COMPLETION = 'runs/p097r66audit-completion-v1.json'
SOURCES = (CONFIG, DESIGN, 'scripts/audit_praktikum09_r66.py', 'src/ml/research_r66_audit.py',
           'src/ml/research_r66_audit_text.py', 'src/ml/research_r66_audit_io.py',
           'src/ml/research_r6_preflight.py','src/ml/research_r6_neural.py',
           'src/ml/research_r6_hybrid.py','src/ml/research_r6_decision.py','src/ml/resource_profile.py')
TEST_SOURCE = 'tests/test_ml_research_r66_audit.py'


def dump(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)
        stream.write('\n')


def regular_source(name):
    require(name in SOURCES or name == TEST_SOURCE, 'unlisted audit source')
    path=ROOT
    for part in Path(name).parts:
        path=path/part; st=path.lstat()
        require(not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'source link rejected')
    require(path.is_file() and path.stat().st_nlink==1 and path.resolve().is_relative_to(ROOT),'source identity')
    return path


def source_hashes():
    return {n:digest(regular_source(n)) for n in (*SOURCES,TEST_SOURCE)}


def guard(writes,allow_train):
    data=(ROOT/'data').resolve(); train=(ROOT/TRAIN).resolve(); runs=(ROOT/'runs').resolve()
    def hook(event,args):
        if event in ('os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes,os.PathLike)):
            path=Path(os.fsdecode(args[0])).resolve()
            if path.is_relative_to(data) or path.is_relative_to(runs):
                raise PermissionError('R66_AUDIT_ENUMERATION_BLOCKED')
        if event!='open' or not isinstance(args[0],(str,bytes,os.PathLike)): return
        path=Path(os.fsdecode(args[0])).resolve(); flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
        writing=bool(flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
        if path.is_relative_to(data) and (path!=train or writing or not allow_train):
            raise PermissionError('R66_AUDIT_DATA_ACCESS_BLOCKED')
        if writing and not any(path==p or (p.is_dir() and path.is_relative_to(p)) for p in writes):
            raise PermissionError('R66_AUDIT_UNLISTED_WRITE_BLOCKED')
    sys.addaudithook(hook)


def configuration():
    c=load(safe(ROOT,CONFIG))
    require(c['policy']==POLICY and c['design_contract']==DESIGN and c['design_contract_sha256']==DESIGN_PIN,'audit design identity')
    d=load(verified(ROOT,DESIGN,DESIGN_PIN))
    require(c['training_authorized'] is False and c['new_fit_budget']==0 and c['completed_97_fits']==361
            and c['unused_nested_inner_fits']==24 and c['manual_human_csv_required'] is False,'zero-fit accounting contract')
    require(c['claim']==CLAIM and c['completion']==COMPLETION,'receipt destination drift')
    require(sys.version.split()[0]==c['cpu_python']=='3.15.2','use original CPU .venv Python 3.15.2')
    packages={k:metadata.version(k) for k in c['cpu_packages']}
    require(packages==c['cpu_packages'],'dependency mismatch; no installs or upgrades')
    for k in ('psutil','threadpoolctl'): packages[k]=metadata.version(k)
    verified(ROOT,OLD,c['preflight_config_sha256'])
    verified(ROOT,'src/ml/research_r6_preflight.py',c['preflight_helper_sha256'])
    return c,d,dict(python=sys.version.split()[0],packages=packages,threads=1)


class History:
    """Verify only explicitly requested manifest members, never discover runs."""
    def __init__(self,design):
        self.design=design; self.manifests={}; self.checked={}

    def direct(self,name,pin):
        if name in self.checked:
            require(self.checked[name]==pin,'conflicting input pins')
            return safe(ROOT,name)
        path=verified(ROOT,name,pin); self.checked[name]=pin; return path

    def manifest(self,tag):
        if tag not in self.manifests:
            rec=self.design['inputs'][tag]; path=rec['run']+'/manifest.json'
            m=load(self.direct(path,rec['manifest_sha256']))
            require(m.get('status')=='completed' and isinstance(m.get('files'),dict) and m['files'],'historical manifest completion')
            require(not m.get('deployable',False),'historical deployable flag')
            self.manifests[tag]=m['files']
        return self.manifests[tag]

    def file(self,tag,name):
        permitted={'pretrained_cache':{'ids.json','metadata.json','S02-J02.npy'},
            'hybrid':{'plan.json','report.json'},'neural':{'plan.json','report.json'},
            'r4':set(),'r63':set(),'r65':{'report.json'},'ai_review':set()}
        allowed=name in permitted[tag]
        if tag in ('r4','r63'):
            allowed=bool(re.fullmatch(r'candidates/(?:R4-EC04|R4-EU04|R6-A02|R6-A06)/predictions\.csv',name))
        if tag in ('hybrid','neural'):
            candidates='R6-H0[12]' if tag=='hybrid' else 'R6-FT0[24]'
            allowed=allowed or bool(re.fullmatch(r'candidates/'+candidates+r'/fold[012]/(?:predictions\.csv|extraction\.json|result\.json|embeddings\.npy)',name))
        if tag=='r65': allowed=allowed or bool(re.fullmatch(r'folds/fold[012]/predictions\.csv',name))
        require(allowed,'unlisted historical member')
        files=self.manifest(tag); require(name in files,'missing pinned historical member')
        return self.direct(self.design['inputs'][tag]['run']+'/'+name,files[name])

    def json(self,tag,name): return load(self.file(tag,name))

    def recheck(self,tick):
        for name,pin in self.checked.items():
            verified(ROOT,name,pin)
            tick('final pinned input integrity',quiet=True)


def source_lineage(history,obj):
    for name,pin in obj.get('source_sha256',{}).items():
        require(name.startswith(('src/','scripts/','configs/')),'unlisted historical source family')
        history.direct(name,pin)


def read_predictions(path,truth,folds,task):
    headers,rows=read_csv(path); labs=LABELS[task]
    require({'id','fold','predicted','score_semantics',*['score_'+c for c in labs]}<=set(headers),'prediction schema')
    out={}; pred={}
    for r in rows:
        i=r['id']; p=np.asarray([float(r['score_'+c]) for c in labs])
        require(i in truth and i not in out and int(r['fold'])==folds[i],'prediction ID/fold')
        require(r['score_semantics']=='raw_probability' and np.isfinite(p).all() and ((p>=0)&(p<=1)).all()
                and abs(float(p.sum())-1)<1e-6,'raw probability contract')
        require(r['predicted']==labs[int(p.argmax())],'prediction argmax drift')
        out[i]=p.tolist(); pred[i]=r['predicted']
    return out,pred


def read_hierarchy(history,truth,folds):
    probabilities={}; hard={}; soft={}
    for f in range(3):
        headers,rows=read_csv(history.file('r65',f'folds/fold{f}/predictions.csv'))
        require({'id','fold','p0','q1','q2','hard_predicted','soft_predicted','score_semantics','score_0','score_1','score_2'}<=set(headers),'hierarchy schema')
        for r in rows:
            i=r['id']; p0,q1,q2=[float(r[k]) for k in ('p0','q1','q2')]
            p=np.asarray([float(r['score_'+str(j)]) for j in range(3)])
            require(i in truth and i not in probabilities and int(r['fold'])==folds[i]==f,'hierarchy ID/fold')
            require(r['score_semantics']=='raw_probability_uncalibrated' and all(0<=v<=1 for v in (p0,q1,q2))
                    and abs(q1+q2-1)<1e-6 and np.allclose(p,[p0,(1-p0)*q1,(1-p0)*q2],atol=1e-12,rtol=0),'hierarchy composition')
            require(r['hard_predicted']==str(0 if p0>=.5 else 1+int(q2>q1))
                    and r['soft_predicted']==str(int(p.argmax())),'stored hierarchy decision drift')
            probabilities[i]=p.tolist(); hard[i]=r['hard_predicted']; soft[i]=r['soft_predicted']
    return probabilities,hard,soft


class Inputs:
    def __init__(self,design,tick):
        self.design=design; self.history=History(design); h=self.history
        old=load(safe(ROOT,OLD)); self.old=old
        for key in ('train','folds'):
            rec=design['inputs'][key]; expected=old['train_path' if key=='train' else 'fold_path']
            require(rec['path']==expected and rec['sha256']==old['train_sha256' if key=='train' else 'fold_sha256'],'train/fold contract drift')
        self.truth=train_index(h.direct(TRAIN,design['inputs']['train']['sha256']),old)
        _,rows=read_csv(safe(ROOT,TRAIN)); self.data={r['id']:r for r in rows}; require(list(self.data)==list(self.truth),'train order')
        fold_path=h.direct(design['inputs']['folds']['path'],design['inputs']['folds']['sha256'])
        self.folds,ng=folds_index(fold_path,self.truth); headers,rows=read_csv(fold_path)
        ik=column(headers,('id','row_id','ticket_id')); gk=column(headers,('group','group_id','group_key','group_hash','group_sha256','group_fingerprint','group_sha','group_digest','text_group'))
        self.groups={r[ik]:r[gk] for r in rows}; require(ng==32443,'frozen group count')
        self.nplan=h.json('neural','plan.json'); self.hplan=h.json('hybrid','plan.json')
        require(self.nplan['gate_ref']['path']==GATE and self.nplan['gate_ref']['sha256']==GATE_PIN,'fixed gate lineage')
        for obj in (self.nplan,self.hplan):
            require(not any(obj[k] for k in ('validation_read','final_test_read','freeze_authorized','deployable')),'historical split flags')
            require(obj['train_sha256']==old['train_sha256'] and obj['fold_sha256']==old['fold_sha256'],'historical train/fold lineage')
            source_lineage(h,obj)
        headers,rows=read_csv(h.direct(GATE,GATE_PIN)); self.gate={}
        for r in rows:
            i=r['id']; require(i in self.truth and i not in self.gate and int(r['fold'])==self.folds[i] and r['predicted'] in ('0','1'),'gate schema/ID')
            self.gate[i]=r['predicted']
        require(set(self.gate)==set(self.truth) and sum(v=='0' for v in self.gate.values())==9663,'gate coverage')
        cm=[[sum(self.truth[i][1]==str(a) and self.gate[i]==str(b) for i in self.truth) for b in (0,1)] for a in (0,1)]
        require(cm==[[9565,148],[98,24184]] and sum(t[2]=='0' and self.gate[i]!='0' for i,t in self.truth.items())==15,'fixed gate confusion')
        self.audit=load(h.direct(design['inputs']['previous_hybrid_audit']['path'],design['inputs']['previous_hybrid_audit']['sha256']))
        self.nreport=h.json('neural','report.json'); self.r65=h.json('r65','report.json')
        require(self.r65['cumulative_completed_97_fits']==361 and self.r65['unused_nested_inner_fits']==24,'R65 accounting')
        require(not any(self.r65[k] for k in ('validation_read','final_test_read','freeze_authorized','deployable')),'R65 closed splits')
        h.manifest('ai_review')  # Provenance only: AI observations never become labels/features.
        self.e0ids=h.json('pretrained_cache','ids.json'); cm=h.json('pretrained_cache','metadata.json')
        require(self.e0ids==list(self.truth) and cm['rows']==33995 and cm['train_sha256']==old['train_sha256']
                and cm['precision']=='FP32_TF32_OFF' and cm['new_cv_fits']==0,'E0 identity')
        require(not any(cm[k] for k in ('validation_read','final_test_read','deployable')),'E0 scope')
        source_lineage(h,cm)
        snapshot=h.direct('runs/p097r3-models/S02/snapshot.json',cm['encoders']['S02']['snapshot_sha256'])
        model=load(snapshot)['model']; require(model['repo']=='BAAI/bge-small-en-v1.5' and model['revision']=='5c38ec7c405ec4b44b94cc5a9bb96e735b38267a','pretrained model revision')
        self.prob={'EC':{},'EU':{}}; self.pred={'EC':{},'EU':{}}; self.sealed={}
        self.read_references(tick)
        self.commons={}; self.wrong={}
        for task in LABELS:
            self.commons[task],self.wrong[task]=common_errors(task,self.truth,self.pred[task])
        require({c:self.commons['EC'][c]['all_references_wrong'] for c in ('1','3','12')}=={'1':44,'3':65,'12':9},'shared historical error parity')
        self.inner={}
        for rec in self.nplan['splits']:
            if rec['task']=='EC': self.inner[rec['fold']]=restore_inner(rec,self.truth,self.folds,self.groups)
        require(set(self.inner)=={0,1,2},'three FT02 inner scopes required')
        self.validate_caches(tick)

    def read_references(self,tick):
        h=self.history
        for tag,cid,task in (('r4','R4-EC04','EC'),('r63','R6-A02','EC'),('r4','R4-EU04','EU'),('r63','R6-A06','EU')):
            p,dec=read_predictions(h.file(tag,f'candidates/{cid}/predictions.csv'),self.truth,self.folds,task)
            require(set(p)==set(self.truth),'historical full train prediction coverage')
            self.add_reference(cid,task,p,dec,self.audit['metrics'][cid])
        for tag,cid,task in (('hybrid','R6-H01','EC'),('hybrid','R6-H02','EU'),('neural','R6-FT04','EU')):
            p={}; dec={}
            for f in range(3):
                part,pred=read_predictions(h.file(tag,f'candidates/{cid}/fold{f}/predictions.csv'),self.truth,self.folds,task)
                _,ev=scopes(task,f,self.truth,self.folds,self.gate)
                require(list(part)==ev and not set(p)&set(part),'fold prediction order/coverage')
                p.update(part); dec.update(pred)
            sealed=self.audit['metrics'][cid] if tag=='hybrid' else next(r['metrics'] for r in self.nreport['candidates'] if r['id']==cid)
            self.add_reference(cid,task,p,dec,sealed)
        p,hard,soft=read_hierarchy(h,self.truth,self.folds)
        for cid,dec in (('R65-HARD',hard),('R65-SOFT',soft)):
            self.add_reference(cid,'EU',p,dec,self.r65['candidates'][cid]['metrics'])
        tick('historical OOF references loaded')

    def add_reference(self,cid,task,pred_prob,pred,sealed):
        needed={i for i in self.truth if eligible(task,self.truth[i]) or (task=='EU' and self.gate[i]=='0')}
        require(needed<=set(pred_prob) and set(pred_prob)==set(pred),'reference prediction coverage')
        self.prob[task][cid]={i:pred_prob[i] for i in self.truth if i in needed}
        self.pred[task][cid]={i:pred[i] for i in self.truth if i in needed}; self.sealed[cid]=sealed

    def cache(self,task=None,fold=None):
        if task is None:
            path=self.history.file('pretrained_cache','S02-J02.npy'); ids=self.e0ids
        else:
            cid='R6-H01' if task=='EC' else 'R6-H02'; base=f'candidates/{cid}/fold{fold}/'
            tr,ev=scopes(task,fold,self.truth,self.folds,self.gate); ids=tr+ev
            rec=next(r for r in self.hplan['folds'] if r['candidate']==cid and r['fold']==fold)
            receipt=self.history.json('hybrid',base+'extraction.json'); result=self.history.json('hybrid',base+'result.json')
            require(all(receipt[k]==v for k,v in rec.items()) and receipt['encoder_training'] is False,'E1 receipt lineage')
            require(result['extraction']==receipt,'E1 result receipt parity')
            require(id_hash(tr)==rec['train_ids'] and id_hash(ev)==rec['eval_ids'] and len(tr)==rec['train_rows'] and len(ev)==rec['eval_rows'],'E1 ordered scopes')
            parent=self.history.manifest('neural'); require(parent[rec['checkpoint']]==rec['checkpoint_sha256'],'E1 checkpoint manifest identity')
            require(receipt['array_sha256']==self.history.manifest('hybrid')[base+'embeddings.npy'],'E1 array receipt pin')
            path=self.history.file('hybrid',base+'embeddings.npy')
        array=np.load(path,mmap_mode='r',allow_pickle=False)
        require(array.shape==(len(ids),768) and array.dtype==np.float32,'cache dimensions/dtype')
        return array,ids

    def validate_caches(self,tick):
        for task,fold in ((None,None),*((t,f) for t in LABELS for f in (0,1,2))):
            array,ids=self.cache(task,fold); validate_array(array,len(ids)); del array
            tick(f'cache identity {task or "E0"} {fold}')

    def urgency_report(self):
        out={}
        for cid,p in self.prob['EU'].items():
            m=urgency_errors(self.truth,self.gate,self.pred['EU'][cid],p,self.folds); old=self.sealed[cid]
            require(m['oracle']['confusion_matrix']==old['oracle']['confusion_matrix']
                    and abs(m['oracle']['macro']-old['oracle']['macro'])<1e-12
                    and abs(m['pr']['average_precision']-old['oracle_ap'])<1e-12,'historical urgency metric parity')
            require(m['conditional']['confusion_matrix']==old['conditional']['confusion_matrix'],'conditional metric parity')
            out[cid]=dict(historical_metrics=old,diagnostics=m)
        return dict(references=out,common_errors=self.commons['EU'],
                    paired_disagreements=paired_disagreements('EU',self.truth,self.pred['EU']),new_threshold_selection=False,**FLAGS)

    def plan(self,environment):
        return dict(policy=POLICY,stage='R6.6.A+',environment=environment,source_sha256=source_hashes(),
            input_sha256=dict(self.history.checked),completed_97_fits=361,unused_nested_inner_fits=24,
            approved_numbered_ml_decisions=131,architectural_adrs=81,
            category_common_error_references=list(self.pred['EC']),urgency_references=list(self.pred['EU']),
            scopes=self.design['scopes'],ai_provenance='accepted_qualitative_only_not_human_verified_or_ground_truth',
            inner_fit_id_sha256={str(f):id_hash(ids) for f,ids in self.inner.items()},**FLAGS)
