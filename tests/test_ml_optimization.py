import numpy as np
import pandas as pd
import pytest
from scipy.sparse import issparse
from src.ml.optimization import Candidate, class_weights, feature_factory, fit_worker, stage_candidates, BUDGET, TextInput, pipeline_factory
from src.ml.classifiers import make_text_classifier
from src.ml.baseline96 import texts
from src.ml.profiles import Task, ENDAVA


def fixture():
    return pd.DataFrame([dict(id=str(i), subject=('network error' if i%2 else 'billing request'),
                              text=('network failed repeatedly' if i%2 else 'payment billing request'),category=str(i%2)) for i in range(16)])


def test_weights():
    y=['a']*9+['b']*3
    for alpha in (0,.25,.5,.75,1):
        w=class_weights(y,alpha)
        assert np.mean([w[v] for v in y])==pytest.approx(1)
        assert w['b']/w['a']==pytest.approx(3**alpha)
    assert class_weights(y,0)=={'a':1,'b':1}
    assert class_weights(y,1)=={'a':pytest.approx(2/3),'b':pytest.approx(2)}


@pytest.mark.parametrize('feature', [f'F{i:02}' for i in range(7)])
def test_features_sparse(feature):
    d=fixture(); m=feature_factory(Candidate('EC',feature)); a=m.fit_transform(d); b=m.transform(pd.DataFrame([dict(subject='neverlearned',text='neverlearned')]))
    assert issparse(a) and issparse(b) and a.shape[1]==b.shape[1] and (a.data>=0).all()
    if feature in ('F00','F01','F04','F05','F06'): assert b.nnz==0


@pytest.mark.parametrize('weight', ['W00','W04'])
def test_historical_parity(weight):
    d=fixture(); old=make_text_classifier(None if weight=='W00' else 'balanced'); old.fit(texts(d),d.category)
    new,kw,_=pipeline_factory(Candidate('EC',weight=weight),d.category.to_numpy()); new.fit(d,d.category,**kw)
    assert np.array_equal(old.predict(texts(d)),new.predict(d))
    assert np.allclose(old.predict_proba(texts(d)),new.predict_proba(d))


@pytest.mark.parametrize('model', ['M00','M01','M02'])
def test_scores(model):
    d=fixture(); task=Task(ENDAVA,'category',('0','1'),('0','1'))
    r=fit_worker(Candidate('EC','F01','W02',model=model),task,d,d)
    assert len(r['predictions'])==len(d) and r['resources']['serialized_bytes']>0
    if model=='M01': assert all(v is None for v in r['confidence'])
    else: assert all(0<=v<=1 for v in r['confidence'])


def test_normalization():
    x=pd.DataFrame([dict(subject=' e\u0301  VPN ',text=' 403:\nNot  2FA ')])
    assert TextInput('join','N01').transform(x)==['\u00e9 VPN 403: Not 2FA']
    assert TextInput('join','N00').transform(x)==texts(x).tolist()


def test_candidate_budget_and_validation():
    c=stage_candidates('features',[])
    assert len(c)==31 and len({x.id for x in c})==31 and sum(BUDGET.values())==81
    with pytest.raises(ValueError): Candidate('PP','F06')
    with pytest.raises(ValueError): Candidate('ET',norm='N01')
    with pytest.raises(ValueError): Candidate('EC',reg='R01',model='M01')


def test_fingerprint():
    c=Candidate('EC'); assert c.fingerprint({'a':1,'b':2},'x')==c.fingerprint({'b':2,'a':1},'x')
    assert c.fingerprint({},'x')!=c.fingerprint({},'y')

@pytest.mark.parametrize('model', ['M00','M01','M02'])
@pytest.mark.parametrize('weight', ['W01','W02','W03'])
def test_partial_numeric_string_weights(model, weight):
    d=fixture().iloc[[0,2,4,6,8,10,12,14,1,3,5,7]].copy()
    y=d.category.to_numpy()
    pipe,kw,weights=pipeline_factory(Candidate('EC','F01',weight,model=model),y)
    expected=np.array([weights[str(v)] for v in y])
    assert np.mean(expected)==pytest.approx(1)
    assert weights['1']/weights['0']==pytest.approx(2**{'W01':.25,'W02':.5,'W03':.75}[weight])
    assert np.allclose(kw['classifier__sample_weight'],expected)
    if model in ('M00','M01'):
        assert pipe['classifier'].class_weight is None
    pipe.fit(d,y,**kw)
    assert set(pipe.classes_)=={'0','1'}

