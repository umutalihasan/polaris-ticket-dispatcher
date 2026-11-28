"""Последовательный worker, наблюдаемый RSS и ограниченный timeout."""
import multiprocessing as mp
import os
import time
from pathlib import Path

import psutil


def _entry(pipe, fn, args):
    try:
        from threadpoolctl import threadpool_limits
        with threadpool_limits(limits=1):
            value = fn(*args)
        mem = psutil.Process().memory_info()
        peak = getattr(mem, 'peak_wset', None)
        if peak is None and os.name != 'nt':
            import resource
            import sys
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)
        pipe.send(('ok', value, peak))
    except Exception as exc:
        # Avoid exporting exception messages that could contain source text.
        pipe.send(('error', type(exc).__name__, None))
    finally:
        pipe.close()


def supervised(fn, args, timeout=180, rss_limit=2*1024**3):
    ctx = mp.get_context('spawn')
    recv, send = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_entry, args=(send, fn, args))
    start = time.monotonic()
    peak = 0
    # Spawn inherits these limits before importing numpy/sklearn.
    names = ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')
    saved = {k:os.environ.get(k) for k in names}
    try:
        for k in names: os.environ[k] = '1'
        p.start()
    finally:
        for k,v in saved.items():
            if v is None: os.environ.pop(k, None)
            else: os.environ[k] = v
        send.close()
    result = None
    try:
        proc = psutil.Process(p.pid)
        while True:
            try: peak = max(peak, proc.memory_info().rss)
            except psutil.NoSuchProcess: pass
            if peak > rss_limit:
                result = ('error', 'RSS_LIMIT', None); break
            if time.monotonic()-start > timeout:
                result = ('error', 'TIMEOUT', None); break
            if recv.poll(.025):
                try: result = recv.recv()
                except EOFError: result = ('error', 'WORKER_EXIT', None)
                break
            if not p.is_alive():
                result = ('error', 'WORKER_EXIT', None); break
    finally:
        recv.close()
        p.join(.2)
        if p.is_alive(): p.kill(); p.join()
    status, value, os_peak = result
    peak = max(peak, os_peak or 0)
    if peak > rss_limit: status, value = 'error', 'RSS_LIMIT',
    info = dict(peak_rss_bytes=peak if peak else None, rss_method='os_peak+sampled' if os_peak else 'sampled',
                rss_limit_bytes=rss_limit, rss_enforcement='sampled_not_hard_cap', timeout_seconds=timeout,
                worker_wall_seconds=time.monotonic()-start)
    return status, value, info
