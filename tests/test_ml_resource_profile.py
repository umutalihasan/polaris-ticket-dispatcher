import time
from src.ml.resource_profile import supervised


def echo(x): return x

def sleep(): time.sleep(5)

def fail(): raise RuntimeError('private text')


def test_worker():
    status,v,r=supervised(echo,(42,),timeout=20)
    assert status=='ok' and v==42 and r['peak_rss_bytes']>0


def test_timeout():
    status,v,_=supervised(sleep,(),timeout=.1)
    assert (status,v)==('error','TIMEOUT')


def test_worker_error():
    status,v,_=supervised(fail,(),timeout=20)
    assert (status,v)==('error','RuntimeError')


def test_memory_limit():
    status,v,_=supervised(sleep,(),timeout=20,rss_limit=1)
    assert (status,v)==('error','RSS_LIMIT')
