"""Local encoder subprocess for R5, using R3 tokenization/pooling/chunking unchanged."""
import contextlib
import json
import sys
import numpy as np
from src.ml.research_r3_encoder import Encoder, offline, env_check, snapshot, bert_special_ids, verify_bert_tokenizer, bert_batch
from src.ml.research_r3_contract import MODELS, require, read, safe, digest


class CPUEncoder(Encoder):
    def __init__(self,root,key):
        offline()
        import torch
        from transformers import AutoModel,AutoTokenizer
        self.t=torch; self.spec=MODELS[key]; self.key=key
        torch.set_num_threads(1); torch.set_num_interop_threads(1); torch.set_float32_matmul_precision('highest')
        path,self.snapshot=snapshot(root,key); cfg=read(path/'config.json'); pool=read(path/'1_Pooling/config.json')
        require(cfg.get('model_type')=='bert' and cfg['hidden_size']==384 and cfg['num_hidden_layers']==self.spec['layers'] and not cfg.get('auto_map'),'Unexpected model architecture')
        require(pool['word_embedding_dimension']==384 and pool.get('pooling_mode_'+('mean_tokens' if self.spec['pooling']=='mean' else 'cls_token')) is True,'Pooling mismatch')
        self.tokenizer=AutoTokenizer.from_pretrained(str(path),local_files_only=True,trust_remote_code=False)
        self.model,loading=AutoModel.from_pretrained(str(path),local_files_only=True,trust_remote_code=False,use_safetensors=True,dtype=torch.float32,add_pooling_layer=False,output_loading_info=True)
        require(not loading.get('missing_keys') and not loading.get('mismatched_keys') and not loading.get('error_msgs'),'Encoder load mismatch')
        self.model=self.model.eval().to('cpu'); self.model.requires_grad_(False)
        require(all(p.dtype==torch.float32 for p in self.model.parameters()),'Unexpected encoder dtype')
        self.special=bert_special_ids(self.tokenizer); self.payload=self.spec['limit']-2; verify_bert_tokenizer(self.tokenizer,self.special,self.spec['limit'])
    def forward(self,sequences):
        t=self.t; features=bert_batch(sequences,self.special,self.spec['limit'])
        with t.inference_mode():
            inputs={k:t.from_numpy(v) for k,v in features.items()}; hidden=self.model(**inputs).last_hidden_state
            if self.spec['pooling']=='mean':
                mask=inputs['attention_mask'].unsqueeze(-1).to(hidden.dtype); pooled=(hidden*mask).sum(1)/mask.sum(1).clamp_min(1)
            else: pooled=hidden[:,0,:]
            a=t.nn.functional.normalize(pooled.float(),p=2,dim=1).numpy()
        require(a.shape==(len(sequences),384) and np.isfinite(a).all(),'Invalid CPU output'); return a
    def attempt(self,sequences): return self.forward(sequences)
    def close(self): del self.model


def serve(root,key,device):
    require(key in MODELS and device in ('cpu','cuda'),'Unapproved encoder/device')
    offline(); output=sys.stdout
    def send(obj): print(json.dumps(obj,ensure_ascii=True,allow_nan=False),file=output,flush=True)
    encoder=None
    try:
        with contextlib.redirect_stdout(sys.stderr):
            env=env_check()
            if device=='cuda':
                import torch
                torch.set_num_threads(1); torch.set_num_interop_threads(1)
                encoder=Encoder(root,key)
            else: encoder=CPUEncoder(root,key)
        send(dict(ready=True,environment=env,snapshot_sha256=digest(safe(root,'runs/p097r3-models/'+key+'/snapshot.json'))))
        min_free=None
        for line in sys.stdin:
            req=json.loads(line)
            if req=={'stats':True}:
                t=encoder.t
                send(dict(stats=dict(peak_reserved_bytes=t.cuda.max_memory_reserved(),peak_allocated_bytes=t.cuda.max_memory_allocated(),min_sampled_free_bytes=min_free) if device=='cuda' else None)); continue
            require(set(req)=={'subject','text'} and all(isinstance(v,str) for v in req.values()),'Invalid ticket schema')
            with contextlib.redirect_stdout(sys.stderr): a,_=encoder.representation([req],'J02',1)
            if device=='cuda':
                free=encoder.guard(); min_free=free if min_free is None else min(free,min_free)
            send(dict(embedding=a.tolist()))
    except Exception as e:
        send(dict(error=type(e).__name__)); raise SystemExit(1) from None
    finally:
        if encoder is not None: encoder.close()
