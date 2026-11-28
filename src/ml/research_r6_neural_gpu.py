"""Real pinned pretrained encoder training, isolated CUDA worker only."""
import math
from time import perf_counter
import numpy as np
from src.ml.research_r3_encoder import Encoder, MemoryBudgetError, env_check, offline, bert_batch, host_memory
from src.ml.research_r3_contract import RESERVE
from src.ml.research_r6_neural import EPOCHS, MAX_LENGTH, EFFECTIVE_BATCH, metrics, weight_vector, selection_key
from src.ml.research_r6_preflight import require
from src.text import combine_text

class Model:
    def __init__(self,root,key,n,attempt,seed):
        offline(); env_check()
        import torch
        torch.manual_seed(seed); torch.cuda.manual_seed_all(seed); torch.set_num_threads(1)
        self.enc=Encoder(root,key); self.t=torch
        require(torch.cuda.is_bf16_supported(),'BF16 contract failed; no silent FP16/CPU fallback')
        self.enc.model.requires_grad_(True)
        self.head=torch.nn.Sequential(torch.nn.Dropout(.1),torch.nn.Linear(384,n)).to('cuda')
        if attempt[2]: self.enc.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
        self.params=list(self.enc.model.parameters())+list(self.head.parameters())
        require(all(p.requires_grad for p in self.params),'encoder not fully trainable')
        self.min_free=2**63-1; self.min_ram=None; self.sample_count=0
        self.guard()
    def guard(self):
        t=self.t; t.cuda.synchronize(); free,_=t.cuda.mem_get_info(); self.min_free=min(self.min_free,free); self.sample_count+=1
        if free<RESERVE or t.cuda.memory_reserved()>self.enc.cap: raise MemoryBudgetError('GPU cap/reserve violation')
        h=host_memory(); ram=h['available_ram_bytes']
        if ram is not None: self.min_ram=ram if self.min_ram is None else min(self.min_ram,ram)
    def tokens(self,rows):
        sequences=[]; truncated=0
        for i in range(0,len(rows),256):
            text=[combine_text(r['subject'],r['text']) for r in rows[i:i+256]]
            raw=self.enc.tokenizer(text,add_special_tokens=False,truncation=False,verbose=False)['input_ids']
            for s in raw:
                truncated+=len(s)>MAX_LENGTH-2
                sequences.append([self.enc.special[0],*s[:MAX_LENGTH-2],self.enc.special[1]])
        return sequences,truncated
    def mode(self,training):
        self.enc.model.train(training); self.head.train(training)
    def forward(self,seq):
        t=self.t; arr=bert_batch(seq,self.enc.special,MAX_LENGTH); inputs={k:t.from_numpy(v).to('cuda') for k,v in arr.items()}
        with t.autocast('cuda',dtype=t.bfloat16):
            h=self.enc.model(**inputs).last_hidden_state
            if self.enc.spec['pooling']=='mean':
                mask=inputs['attention_mask'].unsqueeze(-1).to(h.dtype); z=(h*mask).sum(1)/mask.sum(1).clamp_min(1)
            else: z=h[:,0,:]
            logits=self.head(z.float()).float()
        return logits
    def update(self,seq,ys,weights,opt,batch):
        t=self.t; n=len(seq); require(0<n<=EFFECTIVE_BATCH,'effective batch')
        opt.zero_grad(set_to_none=True); total=0.
        for a in range(0,n,batch):
            logits=self.forward(seq[a:a+batch]); y=t.as_tensor(ys[a:a+batch],dtype=t.long,device='cuda')
            w=t.as_tensor(weights[a:a+batch],dtype=t.float32,device='cuda')
            loss=(t.nn.functional.cross_entropy(logits,y,reduction='none')*w).sum()/n
            require(bool(t.isfinite(loss).item()),'nonfinite loss'); loss.backward(); total+=float(loss.detach().item()); self.guard()
        norm=t.nn.utils.clip_grad_norm_(self.params,1.,error_if_nonfinite=True)
        require(bool(t.isfinite(norm).item()),'nonfinite gradients')
        opt.step(); self.guard(); return total,float(norm.item())
    def predict(self,seq,batch):
        t=self.t; self.mode(False); chunks=[]
        with t.inference_mode():
            for i in range(0,len(seq),batch):
                p=t.softmax(self.forward(seq[i:i+batch]),dim=1).cpu().numpy(); chunks.append(p); self.guard()
        a=np.concatenate(chunks); require(np.isfinite(a).all(),'nonfinite probabilities'); return a
    def state(self):
        return {prefix+k:v.detach().cpu().contiguous().clone() for prefix,module in (('encoder.',self.enc.model),('head.',self.head)) for k,v in module.state_dict().items()}
    def restore(self,state):
        for prefix,m in (('encoder.',self.enc.model),('head.',self.head)):
            m.load_state_dict({k[len(prefix):]:v for k,v in state.items() if k.startswith(prefix)},strict=True)
    def resource(self):
        t=self.t
        return dict(allocator_cap_bytes=self.enc.cap,peak_allocated_bytes=t.cuda.max_memory_allocated(),peak_reserved_bytes=t.cuda.max_memory_reserved(),min_sampled_free_vram_bytes=self.min_free,min_sampled_available_ram_bytes=self.min_ram,memory_samples=self.sample_count,device=t.cuda.get_device_name(0),precision='bf16',parameter_count=sum(p.numel() for p in self.params),host_memory=host_memory())


def optimizer(m):
    return m.t.optim.AdamW([dict(params=list(m.enc.model.parameters()),lr=2e-5,base_lr=2e-5),dict(params=list(m.head.parameters()),lr=2e-4,base_lr=2e-4)],weight_decay=.01)


def smoke(root,key,attempt):
    m=Model(root,key,10,attempt,904); t=m.t; m.mode(True); opt=optimizer(m)
    # Real pretrained model, synthetic full-length token sequences. No ticket I/O.
    vocab=m.enc.model.config.vocab_size; rng=np.random.default_rng(904)
    e_before=m.enc.model.embeddings.word_embeddings.weight.detach().cpu().clone(); h_before=m.head[1].weight.detach().cpu().clone()
    losses=[]; norms=[]
    for _ in range(2):
        seq=[[m.enc.special[0],*rng.integers(0,vocab,size=254).tolist(),m.enc.special[1]] for _ in range(EFFECTIVE_BATCH)]
        loss,norm=m.update(seq,np.arange(EFFECTIVE_BATCH)%10,np.ones(EFFECTIVE_BATCH),opt,attempt[0]); losses.append(loss); norms.append(norm)
    enc_changed=not t.equal(e_before,m.enc.model.embeddings.word_embeddings.weight.detach().cpu()); head_changed=not t.equal(h_before,m.head[1].weight.detach().cpu()); require(enc_changed and head_changed,'parameter update failed')
    return dict(status='passed',encoder=key,attempt=list(attempt),synthetic_optimizer_steps=2,pretrained_checkpoint=True,encoder_update=enc_changed,head_update=head_changed,losses=losses,gradient_norms=norms,**m.resource())


def fit(root,key,task,labels,train,inner,outer,attempt,seed,checkpoint):
    from safetensors.torch import save_file
    m=Model(root,key,len(labels),attempt,seed); opt=optimizer(m); rng=np.random.default_rng(seed)
    start=perf_counter(); tr,trunc_tr=m.tokens(train); iv,trunc_iv=m.tokens(inner)
    field='category' if task=='EC' else 'urgency'; y=np.array([labels.index(r[field]) for r in train]); iy=np.array([labels.index(r[field]) for r in inner]); w=weight_vector(y,len(labels)); ws=w[y]
    steps=math.ceil(len(tr)/EFFECTIVE_BATCH)*EPOCHS; warm=max(1,int(.1*steps)); count=0
    best=None; history=[]; state=None
    for epoch in range(1,EPOCHS+1):
        m.mode(True); order=rng.permutation(len(tr)); losses=[]; grad=[]
        for a in range(0,len(tr),EFFECTIVE_BATCH):
            ids=order[a:a+EFFECTIVE_BATCH]; count+=1
            factor=min(count/warm,max(0.,(steps-count+1)/max(1,steps-warm)))
            for g in opt.param_groups: g['lr']=g['base_lr']*factor
            l,n=m.update([tr[i] for i in ids],y[ids],ws[ids],opt,attempt[0]); losses.append(l); grad.append(n)
            if count%100==0: print('optimizer_step',count,'/',steps,flush=True)
        ip=m.predict(iv,attempt[0]); metric=metrics(iy,ip.argmax(1),labels); rank=selection_key(task,metric,epoch)
        history.append(dict(epoch=epoch,inner=metric,mean_batch_loss=float(np.mean(losses)),max_gradient_norm=max(grad),optimizer_steps=count))
        print('epoch',epoch,'inner macro',metric['macro'],flush=True)
        if best is None or rank>best[0]:
            best=(rank,epoch); state=m.state()
    require(count==steps and state is not None,'training step budget')
    m.restore(state); save_file(state,str(checkpoint)); del state,opt
    # Outer data is not tokenized, forwarded or scored until selection is complete.
    ov,trunc_ov=m.tokens(outer); scores=m.predict(ov,attempt[0]); require(scores.shape==(len(outer),len(labels)),'outer shape')
    return scores,dict(epochs=history,selected_epoch=best[1],selection_scope='inner_group_holdout_only',optimizer_steps=count,weights={k:float(v) for k,v in zip(labels,w)},truncated={'inner_fit':trunc_tr,'inner_holdout':trunc_iv,'outer_prediction':trunc_ov},elapsed_seconds=perf_counter()-start,**m.resource())
