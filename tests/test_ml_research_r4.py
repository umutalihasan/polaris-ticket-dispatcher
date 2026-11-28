import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix
from src.ml import research_r4 as r4
from src.ml.research_r3_contract import l2
from src.ml.baseline96 import LABELS, ROOT
from src.ml.profiles import ENDAVA, POLARIS, tasks, select_scope
from src.ml.cv_protocol import TASKS
from src.ml.optimization import task_metrics


def test_matrix():
    s=r4.specs(); assert len(s)==8 and len({x['id'] for x in s})==8
    assert {(x['task'],x['encoder'],x['multiplier']) for x in s}=={(t,e,w) for t in ('EC','EU') for e in ('S01','S02') for w in (.5,1.)}
    assert all(x['representation']=='J02' and x['weight']=='W03' and x['reg']==('R02' if x['task']=='EC' else 'R00') for x in s)
    assert r4.config()['max_cv_fits']==24


@pytest.mark.parametrize('idx',[0,1,4,5])
def test_fusion(idx):
    s=r4.specs()[idx]; a=csr_matrix([[1.,0.,2.],[0.,.2,0.]])
    b=np.zeros((2,768),np.float32); b[0,:2]=[.6,-.8]
    c=r4.fuse(a,b,s); assert c.format=='csr' and c.shape==(2,771)
    np.testing.assert_array_equal(c[:,:3].toarray(),a.toarray()); np.testing.assert_allclose(c[:,3:].toarray(),b*s['multiplier'])
    bad=b.copy(); bad[0,0]=np.nan
    with pytest.raises(ValueError): r4.fuse(a,bad,s)
    with pytest.raises(ValueError): r4.fuse(a,b[:,:384],s)
    with pytest.raises(ValueError): r4.fuse(a,b,dict(s,multiplier=2))


@pytest.mark.parametrize('idx',[0,4])
def test_anchor_and_leakage(idx):
    s=r4.specs()[idx]; labels=LABELS[TASKS[s['task']][1]]; y=np.repeat(labels,3)
    p,kw,w=r4.anchor_pipeline(s,y)
    if s['task']=='EC': assert p['features'].transformer_weights=={'branch0':.5,'branch1':1.}
    from src.ml.classifiers import make_text_classifier
    assert p['classifier'].C==make_text_classifier()[1].C*(3 if s['task']=='EC' else 1)
    assert np.isclose(kw['classifier__sample_weight'].mean(),1)
    x=pd.DataFrame({'subject':['label'+v for v in y],'text':['shared content label'+v for v in y]})
    f=p['features']; f.fit(x,y); v=pd.DataFrame({'subject':['unseenmarker'],'text':['unseenmarker']})
    assert f.transform(v).nnz==0
    a=np.zeros((len(y),768),np.float32); a[:,0]=1; b=a[:1].copy()
    val=r4.fit_hybrid(s,x,y,v,a,b); assert len(val['predictions'])==1 and val['resources']['dense_features']==768
    with pytest.raises(ValueError): r4.fit_hybrid(s,x.assign(category=y),y,v,a,b)


def test_manifest_rejects(tmp_path):
    r4.write(tmp_path/'a.json',{}); r4.write(tmp_path/'status.json',{'status':'completed'}); r4.write(tmp_path/'manifest.json',{'status':'completed','deployable':False,'files':{'a.json':r4.digest(tmp_path/'a.json')}})
    pin=r4.digest(tmp_path/'manifest.json'); assert r4.verify_manifest(tmp_path,pin,{'a.json'})==1
    with pytest.raises(ValueError): r4.verify_manifest(tmp_path,'x',{'a.json'})
    with pytest.raises(ValueError): r4.verify_manifest(tmp_path,pin,{'missing.json'})
    r4.write(tmp_path/'a.json',{'tampered':True})
    with pytest.raises(ValueError): r4.verify_manifest(tmp_path,pin,{'a.json'})


def fixture_inputs(tmp_path):
    reg=tasks(ROOT); rng=np.random.default_rng(908)
    f=pd.DataFrame([dict(id=f'{k}-{i}-{j}',subject='category'+cat,text=f'urgency{j} shared label{cat}',category=cat,ticket_type='1' if j==3 else '0',urgency=str(j)) for k in range(3) for i,cat in enumerate(LABELS['category']) for j in range(4)])
    plan=pd.DataFrame(dict(id=f.id,fold=[int(s.split('-')[0]) for s in f.id])); old=[]
    for key,t in [(r4.ANCHORS['EC'],'EC'),(r4.ANCHORS['EU'],'EU'),(r4.GATE,'ET')]:
        dest=tmp_path/'runs/fixture/candidates'/key; dest.mkdir(parents=True); target=TASKS[t][1]; scoped,_=select_scope(f,reg[ENDAVA,target]); pred=f[target].where(f[target].isin(LABELS[target]),LABELS[target][0]); pd.DataFrame(dict(id=f.id,fold=plan.fold,predicted=pred)).to_csv(dest/'predictions.csv',index=False)
        old.append(dict(id=key,spec={'task':t},run='runs/fixture',status='completed',metrics=task_metrics(t,scoped[target],pred.loc[scoped.index]),resources=dict(peak_rss_bytes=100,p95_ms=1.,serialized_bytes=100,fit_seconds=1.)))
    cache=tmp_path/'runs/cache'; cache.mkdir(); reps={}
    for e in ('S01','S02'):
        x=l2(rng.normal(0,1,(len(f),768)).astype(np.float32)); name=e+'-J02.npy'; np.save(cache/name,x)
        reps[e]=dict(model_bytes=1000,representations={'J02':dict(cache_bytes=(cache/name).stat().st_size,elapsed_seconds=1,encoder_single_ms={'p95':2},peak_reserved_bytes=100,peak_allocated_bytes=50)})
    return old,{ENDAVA:f,POLARIS:f},{ENDAVA:plan},reg,cache,dict(encoders=reps),dict(source_sha256={})


def test_full_chain(tmp_path,monkeypatch):
    inputs=fixture_inputs(tmp_path); monkeypatch.setattr(r4,'prepare_r4',lambda root:inputs); monkeypatch.setattr(r4,'source_hashes',lambda root:{})
    calls=[]
    def monitor(fn,args,*a):
        calls.append(args[0]['id']); assert list(args[1].columns)==list(args[3].columns)==['subject','text']; return 'ok',fn(*args),{'peak_rss_bytes':1000}
    monkeypatch.setattr(r4,'supervised',monitor)
    assert r4.run(tmp_path,True)['attempted_fits']==0 and not calls
    result=r4.run(tmp_path); assert len(calls)==24 and result['attempted_fits']==24 and result['completed_configs']==8
    out=tmp_path/result['run']; assert len(r4.read(out/'paired_metrics.json'))==8 and len(r4.read(out/'conditional_metrics.json'))==5 and len(r4.read(out/'joint_metrics.json'))==9 and len(r4.read(out/'all_joint_metrics.json'))==25
    manifest=r4.read(out/'manifest.json'); assert len(manifest['files'])==48
    for n,h in manifest['files'].items(): assert r4.digest(out/n)==h
    with pytest.raises(FileExistsError): r4.run(tmp_path)
    assert len(calls)==24


def test_spawn_worker():
    s=r4.specs()[4]; y=np.repeat(LABELS['urgency'],20); x=pd.DataFrame({'subject':['service']*len(y),'text':['label'+v+' incident' for v in y]}); a=np.zeros((len(y),768),np.float32); a[:,0]=1
    status,value,monitor=r4.supervised(r4.fit_hybrid,(s,x,y,x,a,a),180,2*1024**3)
    assert status=='ok' and value['predictions']==y.tolist() and monitor['peak_rss_bytes']>0


def test_r3_evidence_47_files(tmp_path,monkeypatch):
    old,frames,plans,reg,cache,cm,_=fixture_inputs(tmp_path); f=frames[ENDAVA]; plan=plans[ENDAVA]
    out=tmp_path/r4.R3_RUN; out.mkdir(parents=True); rows=[]
    for spec in r4.contract.specs():
        key=spec['id']; t=spec['task']; target=TASKS[t][1]; labels=sorted(LABELS[target]); dest=out/'candidates'/key; dest.mkdir(parents=True)
        pred=f[target].where(f[target].isin(labels),labels[0]); d=pd.DataFrame(dict(id=f.id,fold=plan.fold,predicted=pred,confidence=1.))
        for k in labels: d['score_'+k]=pred.eq(k).astype(float)
        d['score_semantics']='raw_probability'; d.to_csv(dest/'predictions.csv',index=False)
        scoped,_=select_scope(f,reg[ENDAVA,target]); m=task_metrics(t,scoped[target],pred.loc[scoped.index]); folds=[]
        for i in range(3):
            v,_=select_scope(f.loc[plan.fold.eq(i).to_numpy()],reg[ENDAVA,target]); folds.append(dict(fold=i,**task_metrics(t,v[target],pred.loc[v.index])))
        row=dict(id=key,spec={k:v for k,v in spec.items() if k!='id'},run=r4.R3_RUN,status='completed',attempted_fits=3,metrics=m)
        rows.append(row)
        for name,value in [('candidate',row),('fold_metrics',folds),('resources',[]),('weights',[])]: r4.write(dest/(name+'.json'),value)
    paired,cond,joint=r4.compare(tmp_path,old,rows,frames,plans,reg)
    meta=dict(**r4.contract.flags(),source_sha256={},cache_run=r4.CACHE_RUN,cache_manifest_sha256=r4.CACHE_PIN,attempted_fits=24,completed_configs=8,failed_configs=0,planned_configs=8,max_new_cv_fits=24)
    for n,v in [('metadata',meta),('registry',rows),('paired_metrics',paired),('conditional_metrics',cond),('joint_metrics',joint)]: r4.write(out/(n+'.json'),v)
    for n in ('ranking.csv','semantic_pareto.csv'): (out/n).write_text('id\n',encoding='utf-8')
    r4.finish(out); monkeypatch.setattr(r4,'R3_PIN',r4.digest(out/'manifest.json')); monkeypatch.setattr(r4.contract,'source_hashes',lambda root:{})
    rr,mm,count=r4.verify_r3(tmp_path,old,frames,plans,reg); assert rr==rows and mm==meta and count==47
    # Rehashing a corrupted file and manifest must not bypass the fixed pin.
    r4.write(out/'candidates/R3-EC01/weights.json',[1]); r4.finish(out)
    with pytest.raises(ValueError): r4.verify_r3(tmp_path,old,frames,plans,reg)
