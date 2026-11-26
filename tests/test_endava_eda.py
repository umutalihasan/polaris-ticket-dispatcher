import math
import numpy as np
import pandas as pd
from scripts.audit_endava_eda import entropy, dependency, distribution, lexical_groups, weights, metrics


def test_entropy_and_dependency():
    assert math.isclose(entropy([2,2]),1)
    assert entropy([4,0])==0
    d=pd.DataFrame({'a':['0','0','1','1'],'b':['x','x','y','y']})
    assert dependency(d,'a','b')['conditional_entropy']==0


def test_distribution_unseen():
    t=pd.DataFrame({'x':['0','0']}); v=pd.DataFrame({'x':['0','1']})
    d=distribution(t,v,'x'); assert d['total_variation']==.5 and d['validation_only']=={'1':1}


def test_connected_groups():
    g,r=lexical_groups(['account password reset','account password reset','network server down'],block=1)
    assert g[0]==g[1] and g[0]!=g[2] and r['edges']==1


def test_weight_normalization():
    d=pd.DataFrame({'category':['a']*9+['b']}); w=weights(d)
    for x in w.values(): assert math.isclose(9*x['a']+x['b'],10)
    assert w['0']=={'a':1.,'b':1.}
    assert math.isclose(w['1']['b'],5)


def test_fixed_label_metrics():
    m=metrics(['a','a'],['a','a'],['a','b']); assert m['macro']==.5 and m['macro_present']==1
    assert metrics([],[],['a'])['accuracy'] is None
