import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import numpy as np
import pytest
from src.ml.research_r3_contract import *
from src.ml.research_r3_encoder import Encoder,host_memory
from src.ml.research_r3_cv import fit_dense
from src.ml.baseline96 import LABELS

@pytest.mark.parametrize('n,cap,maximum,expected',[(0,254,4,[]),(254,254,4,[(0,254)]),(255,254,4,[(0,254),(254,255)]),(1500,254,4,[(0,254),(254,508),(1016,1270),(1270,1500)]),(1000,254,1,[(0,254)]),(2041,510,4,[(0,510),(510,1020),(1530,2040),(2040,2041)])])
def test_chunks(n,cap,maximum,expected): assert chunk_ranges(n,cap,maximum)==expected

def test_specs():
    rows=specs(); assert len(rows)==8 and len({r['id'] for r in rows})==8
    assert {r['task'] for r in rows}=={'EC','EU'} and all(r['weight']=='W03' and r['reg']=='R00' for r in rows)
    assert 3*len(rows)==24

def test_l2():
    a=l2([[0,0],[3,4]]); assert a.dtype==np.float32 and np.allclose(a,[[0,0],[.6,.8]])

def test_manifest_and_arrays(tmp_path):
    ids=['one','two','three']; write(tmp_path/'ids.json',ids); names=['ids.json']
    for e in MODELS:
        for r,d in REPS.items():
            a=np.zeros((3,d),np.float32); a[:,0]=1; name=e+'-'+r+'.npy'; np.save(tmp_path/name,a); names.append(name)
    publish(tmp_path,'cache',flags(),names); assert verify(tmp_path,'cache',names)==flags(); verify_arrays(tmp_path,ids)
    with pytest.raises(ValueError): verify_arrays(tmp_path,ids[::-1])
    a=np.load(tmp_path/'S01-J01.npy'); a[0,0]=0.5; np.save(tmp_path/'S01-J01.npy',a)
    with pytest.raises(ValueError): verify(tmp_path,'cache',names)
    with pytest.raises(ValueError): verify_arrays(tmp_path,ids)

def test_reject_links(tmp_path):
    a=tmp_path/'a'; a.write_text('test'); (tmp_path/'b').hardlink_to(a)
    with pytest.raises(ValueError): safe(tmp_path,'b')
    with pytest.raises(ValueError): safe(tmp_path,'../a')

def test_aggregation_and_retry():
    enc=Encoder.__new__(Encoder)
    # No external model: deterministic synthetic embedding, deliberately out of input order by length.
    def tok(text,limit):
        if not text: return [],0,0
        return [([1,2,3],2),([1,2],1)],4,3
    def attempt(seqs):
        if len(seqs)>2: return None
        a=np.zeros((len(seqs),384),np.float32)
        for i,s in enumerate(seqs): a[i,len(s)-2]=1
        return a
    enc.tokenize=tok; enc.attempt=attempt; enc.reset=lambda:None
    a,m=enc.encode(['a','','b'],4,4)
    assert m['oom_retries']==1 and m['final_batch']==2 and m['tokens']==8 and m['retained_tokens']==6 and m['truncated_records']==2
    assert np.allclose(a[0,:2],np.array([1,2])/np.sqrt(5)) and np.array_equal(a[0],a[2]) and not a[1].any()
    b,_=enc.representation([{'subject':'','text':'a'}],'J02',2); assert b.shape==(1,768) and not b[:,:384].any() and np.isclose(np.linalg.norm(b),1)

@pytest.mark.parametrize('task,labels,dim',[('EC',LABELS['category'],384),('EU',LABELS['urgency'],768)])
def test_dense(task,labels,dim):
    rng=np.random.default_rng(907); y=np.repeat(labels,20); x=rng.normal(0,.02,(len(y),dim)).astype(np.float32)
    for i,l in enumerate(labels): x[y==l,i]+=1+i*.03
    x=l2(x); r=fit_dense(task,x,y,x)
    assert r['predictions']==y.tolist() and r['score_semantics']=='raw_probability' and r['resources']['feature_count']==dim
    assert np.isclose(np.mean([r['weights'][v] for v in y]),1)

def test_full_cv_chain(tmp_path,monkeypatch):
    from dataclasses import asdict
    import pandas as pd
    from src.ml import research_r3_cv as cv
    from src.ml.baseline96 import ROOT
    from src.ml.profiles import ENDAVA,POLARIS,tasks,select_scope
    from src.ml.cv_protocol import TASKS
    from src.ml.optimization import Candidate,task_metrics
    reg=tasks(ROOT); rng=np.random.default_rng(908)
    f=pd.DataFrame([dict(id=f'{k}-{i}-{j}',category=cat,ticket_type='1' if j==3 else '0',urgency=str(j)) for k in range(3) for i,cat in enumerate(LABELS['category']) for j in range(4) if not (j==2 and i<3) and not (j==0 and i==0)])
    plan=pd.DataFrame(dict(id=f.id,fold=[int(s.split('-')[0]) for s in f.id]))
    old=[]
    for key,t in [(cv.ANCHORS['EC'],'EC'),(cv.ANCHORS['EU'],'EU'),(cv.GATE,'ET')]:
        dest=tmp_path/'runs/fixture/candidates'/key; dest.mkdir(parents=True); target=TASKS[t][1]; scoped,_=select_scope(f,reg[ENDAVA,target]); pred=f[target].where(f[target].isin(LABELS[target]),LABELS[target][0]); pd.DataFrame(dict(id=f.id,fold=plan.fold,predicted=pred)).to_csv(dest/'predictions.csv',index=False)
        old.append(dict(id=key,spec={'task':t},run='runs/fixture',status='completed',metrics=task_metrics(t,scoped[target],pred.loc[scoped.index]),resources=dict(peak_rss_bytes=100,p95_ms=1.,serialized_bytes=100,fit_seconds=1.)))
    (tmp_path/R2).mkdir(parents=True); write(tmp_path/R2/'registry.json',[old[0]])
    cache=tmp_path/'runs/cache'; cache.mkdir(); write(cache/'manifest.json',{})
    reps={}
    for e in MODELS:
        for rep,d in REPS.items():
            x=rng.normal(0,.02,(len(f),d)).astype(np.float32)
            for i,cat in enumerate(LABELS['category']): x[f.category==cat,i]+=1+i*.02
            for i in range(4): x[f.urgency==str(i),20+i]+=1+i*.04
            name=e+'-'+rep+'.npy'; np.save(cache/name,l2(x)); reps[rep]=dict(cache_bytes=(cache/name).stat().st_size,elapsed_seconds=1,encoder_single_ms={'p95':2},peak_reserved_bytes=100,peak_allocated_bytes=50)
    cm=dict(environment={},encoders={e:dict(model_bytes=1000,representations=reps) for e in MODELS})
    info=dict(fold_hashes={ENDAVA:FOLD_PIN},provenance={})
    monkeypatch.setattr(cv,'verify_r2',lambda *a:None); monkeypatch.setattr(cv,'prepare',lambda *a:(info,old[1:],{ENDAVA:f,POLARIS:f},{ENDAVA:plan},reg,[])); monkeypatch.setattr(cv,'cache_verify',lambda *a:(cache,cm)); monkeypatch.setattr(cv,'source_hashes',lambda *a:{})
    calls=[]
    def monitor(fn,args,*a): calls.append(args[0]); return 'ok',fn(*args),{'peak_rss_bytes':1000}
    monkeypatch.setattr(cv,'supervised',monitor)
    assert cv.run(tmp_path,'fixture',True)['max_new_cv_fits']==24 and not calls
    result=cv.run(tmp_path,'fixture'); assert len(calls)==24 and result['attempted_fits']==24 and result['completed_configs']==8
    out=tmp_path/result['run']; assert len(read(out/'paired_metrics.json'))==8 and len(read(out/'conditional_metrics.json'))==5 and len(read(out/'joint_metrics.json'))==9
    for n,h in read(out/'manifest.json')['files'].items(): assert digest(out/n)==h
    with pytest.raises(FileExistsError): cv.run(tmp_path,'fixture')
    assert len(calls)==24

def test_spawn_worker():
    from src.ml.resource_profile import supervised
    labels=LABELS['urgency']; y=np.repeat(labels,20); x=np.random.default_rng(17).normal(0,.01,(len(y),384)).astype(np.float32)
    for i,c in enumerate(labels): x[y==c,i]+=1
    status,value,monitor=supervised(fit_dense,('EU',l2(x),y,l2(x)),180,2*1024**3)
    assert status=='ok' and value['predictions']==y.tolist() and monitor['peak_rss_bytes']>0


class V5TokenizerFixture:
    cls_token_id=101; sep_token_id=102; pad_token_id=0; padding_side='right'
    def num_special_tokens_to_add(self,pair=False): return 2
    def __call__(self,text,add_special_tokens=True,**kwargs):
        def encode(s):
            ids=[11+i for i,_ in enumerate(s.split())]
            return [101,*ids,102] if add_special_tokens else ids
        if isinstance(text,str): return {'input_ids':encode(text)}
        seq=[encode(s) for s in text]; width=max(map(len,seq))
        return {'input_ids':[s+[0]*(width-len(s)) for s in seq], 'attention_mask':[[1]*len(s)+[0]*(width-len(s)) for s in seq], 'token_type_ids':[[0]*width for s in seq]}

@pytest.mark.parametrize('limit',[256,512])
def test_v5_bert_packing(limit):
    from src.ml.research_r3_encoder import bert_special_ids,bert_pack,bert_batch,verify_bert_tokenizer
    tok=V5TokenizerFixture(); special=bert_special_ids(tok)
    verify_bert_tokenizer(tok,special,limit)
    assert bert_pack([7]*(limit-2),special,limit)==[101]+[7]*(limit-2)+[102]
    batch=bert_batch([[101,0,102],[101,102]],special,limit)
    assert batch['input_ids'].tolist()==[[101,0,102],[101,102,0]]
    assert batch['attention_mask'].tolist()==[[1,1,1],[1,1,0]]
    assert not batch['token_type_ids'].any() and batch['input_ids'].dtype==np.int64
    with pytest.raises(ValueError): bert_pack([7]*(limit-1),special,limit)
    with pytest.raises(ValueError): bert_batch([[7,102]],special,limit)
    e=Encoder.__new__(Encoder); e.tokenizer=tok; e.special=special; e.payload=limit-2; e.spec={'limit':limit}
    chunks,n,kept=e.tokenize(' '.join(['word']*(limit-1)),4)
    assert n==kept==limit-1 and [len(x[0]) for x in chunks]==[limit,3]
    assert e.tokenize('   ',4)==([],0,0)

def test_v5_tokenizer_contract_rejects_drift():
    from src.ml.research_r3_encoder import bert_special_ids,verify_bert_tokenizer
    tok=V5TokenizerFixture(); special=bert_special_ids(tok)
    tok.padding_side='left'
    with pytest.raises(ValueError): bert_special_ids(tok)
    class Bad(V5TokenizerFixture):
        def __call__(self,text,**kwargs):
            out=super().__call__(text,**kwargs)
            if isinstance(text,list): out['attention_mask'][0][-1]=1
            return out
    with pytest.raises(ValueError): verify_bert_tokenizer(Bad(),special,256)
