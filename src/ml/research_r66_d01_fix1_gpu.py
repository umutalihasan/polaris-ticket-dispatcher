"""Изолированный CUDA worker D01: три epoch, без outer-оценки и retry."""
import gc
import math
import random
import time
from importlib import metadata
import numpy as np
from src.ml.research_r66_d01 import CLASSES,FLAGS,require,counters,score_stats
from src.ml.research_r66_d01_fix1_io import ROOT,context,dump,append,digest,load,file_path,predictions

FORMAT='r66d01-full-epoch-state-v1'

def environment(c):
    import sys
    from pathlib import Path
    require(sys.version.split()[0]==c['semantic_python_version']
        and Path(sys.executable).resolve()==Path(c['semantic_python']).resolve(),'Pinned semantic Python required')
    require({k:metadata.version(k) for k in c['semantic_packages']}==c['semantic_packages'],'Semantic dependencies changed')
    import torch
    require(torch.cuda.is_available() and torch.version.cuda=='13.0'
        and torch.cuda.get_device_capability(0)==(8,6) and torch.cuda.is_bf16_supported(),'Pinned CUDA/BF16 unavailable; no fallback')
    torch.set_num_threads(1); torch.set_float32_matmul_precision('highest')
    torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
    free,total=torch.cuda.mem_get_info(); reserve=c['resources']['minimum_free_vram_bytes']
    require(free>reserve,'Insufficient VRAM reserve')
    cap=min(c['resources']['gpu_allocator_max_bytes'],free-reserve)
    torch.cuda.set_per_process_memory_fraction(cap/total)
    return dict(python=sys.version.split()[0],packages=c['semantic_packages'],device=torch.cuda.get_device_name(0),
        allocator_cap_bytes=cap,free_vram_bytes=free,model_loaded=False,model_forwards=0,optimizer_steps=0,**FLAGS)

def save_epoch(m,opt,best_state,best_key,best_epoch,history,epoch,step,aux_count,ctx):
    from safetensors.torch import save_file
    from src.ml.research_r66_recovery_state import pack
    t=m.t; n=len(ctx['tr']); counters(epoch,n,step,aux_count)
    directory=ctx['dest']/f'epoch{epoch}'; directory.mkdir(exist_ok=False)
    flat={}
    def keep(name,value):
        value=value.detach().to('cpu').contiguous().clone()
        require(bool(t.isfinite(value).all().item()),'Nonfinite epoch tensor')
        flat[name]=value
    for name,value in m.state().items(): keep('model.'+name,value)
    for name,value in best_state.items(): keep('best_model.'+name,value)
    state=opt.state_dict(); scalar={}
    for ident,slots in state['state'].items():
        for name,value in slots.items():
            if t.is_tensor(value): keep(f'optimizer.{ident}.{name}',value)
            else: scalar.setdefault(ident,{})[name]=value
    keep('rng.cpu',t.get_rng_state())
    cuda_rng=t.cuda.get_rng_state_all()
    for i,value in enumerate(cuda_rng): keep(f'rng.cuda.{i}',value)
    meta=dict(format=FORMAT,epoch=epoch,fit_rows=n,optimizer_steps=step,completed_aux_batches=aux_count,
        next_epoch=epoch+1,next_draw_index=0,next_aux_array_index=aux_count,accumulation_pending=False,
        optimizer_groups=pack(state['param_groups']),optimizer_scalar_state=pack(scalar),
        parameter_names=['encoder.'+name for name,_ in m.enc.model.named_parameters()]+['head.'+name for name,_ in m.head.named_parameters()],
        best_epoch=best_epoch,best_selection_key=list(best_key),history=history,
        python_rng=pack(random.getstate()),cuda_rng_devices=len(cuda_rng),
        sampling_plan_sha256=ctx['c']['d00_plan_sha256'],loss_core_sha256=ctx['c']['loss_core_sha256'],
        aux_indices_sha256=ctx['c']['folds'][ctx['fold']]['aux_indices_sha256'],
        tensor_inventory={k:dict(dtype=str(v.dtype),shape=list(v.shape)) for k,v in flat.items()},**FLAGS)
    partial=directory/'training-state.safetensors.partial'; final=directory/'training-state.safetensors'
    save_file(flat,str(partial))
    require(not final.exists() and partial.resolve().parent==directory.resolve(),'Epoch publication scope')
    import os
    os.replace(partial,final)
    dump(directory/'state.json',meta)
    dump(directory/'receipt.json',dict(format=FORMAT,status='committed',epoch=epoch,
        files={name:digest(directory/name) for name in ('training-state.safetensors','state.json')}))
    dump(directory/'metrics.json',dict(epoch=epoch,optimizer_steps=step,completed_aux_batches=aux_count,
        training=history[-1]['training'],inner=history[-1]['inner'],optimization=history[-1]['optimization'],**FLAGS))
    del flat,state; gc.collect()
    return directory

def verify_epoch(directory):
    receipt=load(directory/'receipt.json')
    require(receipt['status']=='committed' and receipt['format']==FORMAT
        and set(receipt['files'])=={'training-state.safetensors','state.json'},'Epoch receipt schema')
    for name,pin in receipt['files'].items(): require(digest(directory/name)==pin,'Epoch receipt hash mismatch')
    state=load(directory/'state.json')
    require(state['format']==FORMAT and state['epoch']==receipt['epoch'],'Epoch metadata identity')
    counters(state['epoch'],state['fit_rows'],state['optimizer_steps'],state['completed_aux_batches'],
        state['next_draw_index'],state['accumulation_pending'])
    require(state['next_aux_array_index']==state['completed_aux_batches'],'Aux restore cursor mismatch')
    require(state['next_epoch']==state['epoch']+1 and all(state[k] is False for k in FLAGS),'Epoch next-state/isolation mismatch')
    return state

def restore_epoch(directory,m,opt,preview,expected):
    from safetensors.torch import load_file
    from src.ml.research_r66_recovery_state import unpack
    t=m.t; meta=verify_epoch(directory); flat=load_file(str(directory/'training-state.safetensors'),device='cpu')
    require(set(flat)==set(meta['tensor_inventory']),'Epoch tensor inventory')
    for name,value in flat.items():
        rec=meta['tensor_inventory'][name]
        require(str(value.dtype)==rec['dtype'] and list(value.shape)==rec['shape']
            and bool(t.isfinite(value).all().item()),'Epoch tensor dtype/shape/value')
    parameter_names=['encoder.'+n for n,_ in m.enc.model.named_parameters()]+['head.'+n for n,_ in m.head.named_parameters()]
    require(parameter_names==meta['parameter_names'],'Optimizer parameter order changed')
    restored={k[len('model.'):]:v for k,v in flat.items() if k.startswith('model.')}
    m.restore(restored)
    live=m.state(); require(set(live)==set(restored) and all(t.equal(live[k],restored[k]) for k in live),'Model epoch roundtrip mismatch'); del live
    states=unpack(meta['optimizer_scalar_state'])
    for name,value in flat.items():
        if name.startswith('optimizer.'):
            _,ident,slot=name.split('.',2)
            states.setdefault(int(ident),{})[slot]=value.clone()
    groups=unpack(meta['optimizer_groups']); opt.load_state_dict(dict(state=states,param_groups=groups))
    actual=opt.state_dict()
    require(pack_equal(actual['param_groups'],groups),'Optimizer group roundtrip mismatch')
    require(set(actual['state'])==set(states),'Optimizer state coverage')
    for ident,slots in states.items():
        require(set(actual['state'][ident])==set(slots),'Optimizer slot coverage')
        for key,value in slots.items():
            now=actual['state'][ident][key]
            require(t.equal(now.detach().cpu(),value) if t.is_tensor(value) else now==value,'Optimizer slot roundtrip mismatch')
    t.set_rng_state(flat['rng.cpu'].clone())
    require(meta['cuda_rng_devices']==t.cuda.device_count(),'CUDA RNG device count changed')
    t.cuda.set_rng_state_all([flat[f'rng.cuda.{i}'].clone() for i in range(meta['cuda_rng_devices'])])
    random.setstate(unpack(meta['python_rng']))
    require(t.equal(t.get_rng_state(),flat['rng.cpu']) and all(t.equal(a,flat[f'rng.cuda.{i}']) for i,a in enumerate(t.cuda.get_rng_state_all())),'RNG restore mismatch')
    measured=m.predict(preview,8)
    require(np.allclose(measured,expected,rtol=1e-6,atol=1e-7)
        and np.array_equal(measured.argmax(1),expected.argmax(1)),'Restored epoch prediction mismatch')
    require(t.equal(t.get_rng_state(),flat['rng.cpu']) and all(t.equal(a,flat[f'rng.cuda.{i}']) for i,a in enumerate(t.cuda.get_rng_state_all())),'Evaluation advanced RNG')
    dump(directory/'restoration.json',dict(model_restored=True,optimizer_restored=True,RNG_restored=True,
        auxiliary_cursor_verified=True,preview_rows=len(preview),prediction_restoration_verified=True,
        optimizer_steps_added=0,bit_for_bit_continued_training_verified=False,**FLAGS))
    del actual,states,flat,restored; gc.collect()

def pack_equal(a,b):
    from src.ml.research_r66_recovery_state import pack
    return pack(a)==pack(b)

def train(ctx):
    from safetensors.torch import save_file,load_file
    from src.ml.research_r6_neural_gpu import Model,optimizer
    from src.ml.research_r66_balanced import schedule
    from src.ml.research_r66_d01_loss import d01_optimizer_update
    from src.ml.research_r6_neural import selection_key
    t0=time.monotonic(); f=ctx['fold']; tr,iv=ctx['tr'],ctx['iv']; rows=ctx['rows']; weights=ctx['feature']['weights']
    dump(ctx['dest']/'encoder-started.json',dict(fold=f,fit_rows=len(tr),inner_rows=len(iv),optimizer_steps=0,**FLAGS))
    m=Model(ROOT,'S02',10,(8,4,False),90400+f); opt=None
    try:
        opt=optimizer(m); train_tokens,ttr=m.tokens([rows[i] for i in tr]); inner_tokens,tiv=m.tokens([rows[i] for i in iv])
        y=np.asarray([CLASSES.index(rows[i]['category']) for i in tr],dtype=np.int64)
        codes={g:j for j,g in enumerate(sorted({ctx['groups'][i] for i in tr}))}
        group_codes=np.asarray([codes[ctx['groups'][i]] for i in tr],dtype=np.int64)
        total=ctx['c']['folds'][f]['optimizer_steps']; step=0; aux_count=0; best_key=None; best_epoch=None; best_state=None; history=[]; saved_scores={}
        for epoch,order in enumerate(ctx['ce']['orders'],1):
            m.mode(True); ce_losses=[]; aux_losses=[]; totals=[]; gradients=[]; epoch_begin=time.monotonic()
            for offset in range(0,len(tr),32):
                chosen=order[offset:offset+32]; step+=1
                for group in opt.param_groups: group['lr']=group['base_lr']*schedule(step,total)
                auxiliary=None
                if step%16==0:
                    require(aux_count<len(ctx['aux']['steps']) and int(ctx['aux']['steps'][aux_count])==step,'Auxiliary step schedule')
                    indices=ctx['aux']['indices'][aux_count]
                    require(len(set(group_codes[indices].tolist()))==8,'Auxiliary group collision')
                    auxiliary=([train_tokens[j] for j in indices],y[indices],group_codes[indices])
                measured=d01_optimizer_update(m,opt,[train_tokens[j] for j in chosen],y[chosen],ctx['ce']['corrected_weights'][chosen],step,auxiliary)
                ce_losses.append(measured['CE_ICW03']); totals.append(measured['combined_optimization_loss']); gradients.append(measured['gradient_norm_before_clipping'])
                if auxiliary is not None: aux_count+=1; aux_losses.append(measured['SupCon_active_batch'])
                if step%100==0:
                    append(ctx['dest']/'training-progress.jsonl',dict(epoch=epoch,optimizer_steps=step,completed_aux_batches=aux_count,loss=measured,elapsed_seconds=time.monotonic()-t0))
                    print('R66D01FIX1_STEP',f,step,'/',total,'aux',aux_count,flush=True)
            opt.zero_grad(set_to_none=True); counters(epoch,len(tr),step,aux_count)
            train_scores=m.predict(train_tokens,8); inner_scores=m.predict(inner_tokens,8)
            training=score_stats(tr,train_scores,rows,weights); inner=score_stats(iv,inner_scores,rows,weights)
            key=selection_key('EC',inner['metrics'],epoch); saved_scores[epoch]=inner_scores.copy()
            if best_key is None or key>best_key:
                best_key=key; best_epoch=epoch; best_state=m.state()
            record=dict(epoch=epoch,optimizer_steps=step,completed_aux_batches=aux_count,training=training,inner=inner,
                optimization=dict(mean_CE_ICW03_step_loss=float(np.mean(ce_losses)),mean_active_SupCon=float(np.mean(aux_losses)) if aux_losses else None,
                    mean_combined_step_loss=float(np.mean(totals)),max_gradient_norm=float(max(gradients))),
                elapsed_seconds=time.monotonic()-t0,epoch_seconds=time.monotonic()-epoch_begin)
            history.append(record)
            print('R66D01FIX1_EPOCH',f,epoch,'train_CE',round(training['weighted_CE_without_L2'],6),
                'inner_CE',round(inner['weighted_CE_without_L2'],6),'train_Macro',round(training['metrics']['macro'],6),
                'inner_Macro',round(inner['metrics']['macro'],6),'best',best_epoch,flush=True)
            directory=save_epoch(m,opt,best_state,best_key,best_epoch,history,epoch,step,aux_count,ctx)
            restore_epoch(directory,m,opt,inner_tokens[:32],inner_scores[:32])
            append(ctx['dest']/'training-progress.jsonl',dict(stage='epoch_committed_and_restored',epoch=epoch,optimizer_steps=step,completed_aux_batches=aux_count))
            del train_scores,inner_scores; gc.collect()
        require(step==total and aux_count==106 and best_state is not None,'Encoder completed budget mismatch')
        m.restore(best_state); path=ctx['dest']/'checkpoint.safetensors'
        require(not path.exists(),'Selected checkpoint collision'); save_file(best_state,str(path))
        checkpoint=load_file(str(path),device='cpu'); m.restore(checkpoint)
        selected_inner=m.predict(inner_tokens,8); selected_train=m.predict(train_tokens,8)
        require(np.allclose(selected_inner,saved_scores[best_epoch],rtol=1e-6,atol=1e-7)
            and np.array_equal(selected_inner.argmax(1),saved_scores[best_epoch].argmax(1)),'Selected checkpoint restoration mismatch')
        predictions(ctx['dest']/'encoder-inner-predictions.csv',iv,f,ctx['native'],selected_inner)
        dump(ctx['dest']/'encoder-result.json',dict(status='completed',stage='encoder',fold=f,selected_epoch=best_epoch,
            completed_epochs=3,optimizer_steps=step,completed_aux_batches=aux_count,
            training=score_stats(tr,selected_train,rows,weights),inner=score_stats(iv,selected_inner,rows,weights),history=history,
            checkpoint_sha256=digest(path),predictions_sha256=digest(ctx['dest']/'encoder-inner-predictions.csv'),
            full_epoch_state_restorations=3,selected_checkpoint_restoration_verified=True,
            bit_for_bit_continued_training_verified=False,truncated=dict(inner_fit=ttr,inner_selection=tiv),
            resources=m.resource(),elapsed_seconds=time.monotonic()-t0,outer_scoring_performed=False,**FLAGS))
    finally:
        m.enc.close()

def extraction(ctx):
    from types import FunctionType
    from src.ml import research_r6_hybrid_gpu as legacy
    from src.ml.research_r3_encoder import Encoder
    class StrictEncoder(Encoder):
        def attempt(self,sequences): return self.forward(sequences)
    g=dict(legacy.extract.__globals__); g['Encoder']=StrictEncoder
    extract=FunctionType(legacy.extract.__code__,g,legacy.extract.__name__,legacy.extract.__defaults__)
    encoder=load(ctx['dest']/'encoder-result.json'); checkpoint=ctx['dest']/'checkpoint.safetensors'
    require(encoder['status']=='completed' and digest(checkpoint)==encoder['checkpoint_sha256'],'Extraction checkpoint integrity')
    target=ctx['dest']/'embeddings.npy'; require(not target.exists(),'Extraction collision')
    dump(ctx['dest']/'extraction-started.json',dict(checkpoint_sha256=encoder['checkpoint_sha256'],new_fits=0,**FLAGS))
    ids=ctx['tr']+ctx['iv']; result=extract(ROOT,checkpoint,10,[ctx['rows'][i] for i in ids],target)
    require(result['oom_retries']==0,'No extraction retry authorized')
    dump(ctx['dest']/'extraction-result.json',dict(status='completed',stage='extraction',fold=ctx['fold'],
        checkpoint_sha256=encoder['checkpoint_sha256'],array_sha256=digest(target),rows=len(ids),
        fit_id_sha256=ctx['c']['folds'][ctx['fold']]['fit_id_sha256'],inner_id_sha256=ctx['c']['folds'][ctx['fold']]['inner_id_sha256'],
        resources=result,new_fits=0,outer_rows_extracted=0,**FLAGS))

def worker(ref,fold,stage):
    from src.ml.research_r66_d01_fix1_io import audit_guard,configuration,run_path
    c=configuration(); dest=run_path(ref)/f'fold{fold}'
    from src.ml.research_r66_d01_fix1_runtime import scratch_path,activate_scratch
    audit_guard([dest],allow_train=True,scratch=[scratch_path(dest,stage)])
    activate_scratch(dest,stage); environment(c)
    ctx=context(ref,fold,stage); ctx['fold']=fold
    if stage=='encoder': train(ctx)
    elif stage=='extraction': extraction(ctx)
    else: raise ValueError('Unknown CUDA stage')
