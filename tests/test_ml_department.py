import pandas as pd
import pytest
from src.ml.department import make_department_model, department_diagnostics, run_department


def test_model_defaults_and_single_difference():
    a,b = make_department_model(),make_department_model('balanced')
    assert a[0].get_params() == b[0].get_params()
    x,y = a[-1].get_params(), b[-1].get_params()
    assert {k for k in x if x[k]!=y[k]} == {'class_weight'}
    assert x['max_iter']==500 and x['random_state']==42
    with pytest.raises(ValueError):
        make_department_model('invalid')


def test_minority_diagnostics():
    valid=pd.DataFrame({'id':['a','b','c'],'department':['retention','security_incident','engineering']})
    rows,cm,errors=department_diagnostics(valid,['engineering','security_incident','retention'],['engineering','retention','security_incident'])
    assert cm==[[0,1,0],[1,0,0],[0,0,1]]
    assert rows[1]['fn']==1 and rows[1]['fp']==1 and rows[2]['recall']==1
    assert {(r['id'],r['kind']) for r in errors}=={('a','FN'),('c','FP')}


def test_synthetic_run_and_id_order():
    labels=['engineering','retention','security_incident']
    train=pd.DataFrame({'department':labels*3})
    valid=pd.DataFrame({'id':['z','a','q'],'department':labels})
    xtr=pd.Series(['api broken','cancel subscription','stolen password']*3)
    xva=pd.Series(['api broken','cancel subscription','new unknown word'])
    metrics,details,predictions,errors=run_department(train,valid,xtr,xva,labels)
    assert [r['method'] for r in metrics]==['freq','text','balanced']
    assert predictions.id.tolist()==['z','a','q']
    assert details['text']['validation_zero_vectors']==1
    assert sum(sum(r) for r in details['balanced']['confusion_matrix'])==3
