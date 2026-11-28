from pathlib import Path
import pandas as pd
import pytest
from src.ml import optimization_runs as r
from src.ml.optimization import Candidate, stage_candidates, shortlist
from src.ml.baseline96 import ROOT, LABELS, read_json
from src.ml.profiles import POLARIS,ENDAVA,tasks


def frames():
    p=pd.DataFrame([dict(id=f'p{i}',subject=LABELS['department'][i%5],text=f'{LABELS["priority"][i%4]} issue {i}',department=LABELS['department'][i%5],priority=LABELS['priority'][i%4]) for i in range(120)])
    e=pd.DataFrame([dict(id=f'e{i}',subject=f'category_{LABELS["category"][i%10]} type_{i%2}',text=f'urgency_{3 if i%2 else (i//2)%3} issue {i}',category=LABELS['category'][i%10],ticket_type=str(i%2),urgency=str(3 if i%2 else (i//2)%3)) for i in range(180)])
    return {POLARIS:p,ENDAVA:e}


def test_stage_chain_and_freeze(tmp_path,monkeypatch):
    from src.ml.cv_protocol import build_plan
    data=frames(); reg=tasks(ROOT); calls=[]
    monkeypatch.setattr(r,'provenance',lambda root:{'fixture':True})
    monkeypatch.setattr(r,'tasks',lambda root:reg)
    def load(root,p,s,**kw):
        calls.append(s); assert s=='train'; return data[p]
    monkeypatch.setattr(r,'load_split',load)
    monkeypatch.setattr(r,'build_plan',lambda f,p,reg:build_plan(f,p,reg,lexical=False))
    # Use real fit/predict on synthetic frames, with an in-process fixture monitor.
    monkeypatch.setattr(r,'supervised',lambda fn,args,*a:('ok',fn(*args),{'peak_rss_bytes':1024}))
    monkeypatch.setattr(r,'stage_candidates',lambda stage,rows:[Candidate(t) for t in r.TASKS] if stage=='features' else [])
    out=r.preflight(tmp_path)
    for stage in r.STAGES[1:-1]: out=r.run_stage(stage,r.relpath(tmp_path,out),tmp_path)
    out,meta=r.verify(tmp_path,r.relpath(tmp_path,out),'freeze',{'fixture':True})
    frozen=read_json(out/'shortlist.json'); assert len(frozen['candidates'])==5 and set(calls)=={'train'}
    assert len(read_json(out/'joint_metrics.json'))==2 and len(read_json(out/'conditional_metrics.json'))==1
    # Validation uses a separate, explicitly authorized synthetic evaluation frame.
    frozen_ref=r.relpath(tmp_path,out)
    def load_validation(root,p,s,**kw):
        calls.append(s)
        if s=='train': return data[p]
        assert s=='validation' and kw.get('validation_authorized') is True
        return data[p].assign(id=lambda f:'v'+f.id)
    monkeypatch.setattr(r,'load_split',load_validation)
    import src.ml.dataset as pdataset
    import src.ml.endava_data as edataset
    monkeypatch.setattr(pdataset,'validate_splits',lambda *a:None)
    monkeypatch.setattr(edataset,'guard',lambda *a:None)
    validation=r.validate_frozen(frozen_ref,tmp_path)
    _, vm=r.verify(tmp_path,r.relpath(tmp_path,validation),'validation',{'fixture':True})
    assert vm['validation_read'] and not vm['final_test_read']
    assert len(read_json(validation/'registry.json'))==5
    with pytest.raises(FileExistsError): r.validate_frozen(frozen_ref,tmp_path)
    # Mutated predecessor is rejected even if freeze itself is untouched.
    pre=tmp_path/meta['preflight']; (pre/'registry.json').write_text('[1]',encoding='utf-8')
    with pytest.raises(ValueError,match='digest mismatch'): r.verify(tmp_path,r.relpath(tmp_path,out),'freeze',{'fixture':True})


def test_matrix_bounds():
    rows=[]
    for c in stage_candidates('features',[]):
        m=dict(macro=.9,weighted=.9,operational={'recall':1.,'under':0,'precision':1.},per_class=[{'label':k,'recall':1.} for k in LABELS['department']])
        rows.append(dict(id=c.id,spec=c.__dict__,status='completed',metrics=m,resources=dict(peak_rss_bytes=100,p95_ms=1,serialized_bytes=100)))
    for stage,limit in [('weights',28),('regularization',10),('classifiers',10),('normalization',2)]:
        assert len(stage_candidates(stage,rows))==limit
    selected,_=shortlist(rows); assert len(selected)==5
