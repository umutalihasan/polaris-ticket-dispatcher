"""Inference-only R3 J02 transfer using a strictly restored R6.4 encoder."""
from time import perf_counter
import numpy as np
from src.ml.research_r3_encoder import Encoder, env_check, offline, host_memory
from src.ml.research_r6_hybrid import validate_array
from src.ml.research_r6_preflight import require

def restore_encoder(enc,path,classes):
    from safetensors.torch import load_file
    state=load_file(str(path),device='cpu')
    own=enc.model.state_dict(); e={k[8:]:v for k,v in state.items() if k.startswith('encoder.')}
    require(set(e)==set(own) and set(state)=={'encoder.'+k for k in own}|{'head.1.weight','head.1.bias'},'checkpoint exact key set')
    require(tuple(state['head.1.weight'].shape)==(classes,384) and tuple(state['head.1.bias'].shape)==(classes,),'checkpoint head shape')
    require(all(v.dtype==own[k].dtype and tuple(v.shape)==tuple(own[k].shape) for k,v in e.items()),'encoder checkpoint dtype/shape')
    require(all(enc.t.isfinite(v).all().item() for v in state.values()) and all(state[k].dtype==enc.t.float32 for k in ('head.1.weight','head.1.bias')),'checkpoint finite/head dtype')
    enc.model.load_state_dict(e,strict=True); enc.model.requires_grad_(False); enc.model.eval()
    require(not enc.model.training and not any(p.requires_grad for p in enc.model.parameters()),'encoder freeze')

def extract(root,checkpoint,classes,rows,path):
    offline(); env_check(); enc=Encoder(root,'S02'); start=perf_counter()
    try:
        restore_encoder(enc,checkpoint,classes)
        enc.reset(); arr=np.lib.format.open_memmap(path,mode='w+',dtype=np.float32,shape=(len(rows),768)); batch=8; stats={k:0 for k in ('tokens','retained_tokens','truncated_records','chunks','oom_retries')}; min_free=enc.guard()
        for i in range(0,len(rows),256):
            a,s=enc.representation(rows[i:i+256],'J02',batch); validate_array(a,len(a)); arr[i:i+len(a)]=a; batch=s['final_batch']
            for k in stats: stats[k]+=s[k]
            min_free=min(min_free,enc.guard())
            if i%4096==0: print('EXTRACT',i+len(a),'/',len(rows),flush=True)
        arr.flush(); del arr
        return dict(**stats,rows=len(rows),representation='J02',precision='FP32_TF32_OFF',final_batch=batch,elapsed_seconds=perf_counter()-start,peak_allocated_bytes=enc.t.cuda.max_memory_allocated(),peak_reserved_bytes=enc.t.cuda.max_memory_reserved(),allocator_cap_bytes=enc.cap,min_sampled_free_vram_bytes=min_free,**host_memory())
    finally: enc.close()
