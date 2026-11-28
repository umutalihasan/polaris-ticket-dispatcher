"""Same S5a/IC-W03 training with receipt-last full epoch states and stage timing."""
import math
import random
from time import perf_counter

import numpy as np

from src.ml.research_r6_preflight import require,safe,verified,digest,load
from src.ml.research_r6_neural import metrics,selection_key
from src.ml.research_r6_neural_gpu import Model,optimizer
from src.ml.research_r6_hybrid_gpu import extract
from src.ml.research_r3_encoder import env_check
from src.ml.research_r66_balanced import CLASSES,FLAGS,check_payload,schedule
from src.ml.research_r66_balanced_gpu import preflight as old_preflight
from src.ml.research_r66_recovery_state import FORMAT,pack,commit_epoch,verify_epoch
from src.ml.research_r66_recovery_io import (ROOT,config,source_hashes,prepare_context,worker_contract,read_payload,dump,append,write_predictions)


def preflight():
    config(cpu=False); result=old_preflight()
    import torch
    from safetensors.torch import save,load as load_bytes
    # Pure CPU tensor serialization in memory, no model/optimizer or disk I/O.
    tiny={'float':torch.tensor([1.,2.]),'rng':torch.tensor([3,4],dtype=torch.uint8),'step':torch.tensor(1.)}
    restored=load_bytes(save(tiny))
    require(set(restored)==set(tiny) and all(torch.equal(tiny[k],restored[k]) for k in tiny),'epoch serializer memory roundtrip')
    result['checkpoint_serializer_memory_roundtrip']=True
    return result


def save_boundary(model,opt,best_state,best_key,best_epoch,history,epoch,count,rows,dest,lineage):
    from safetensors.torch import save_file
    t=model.t; flat={}
    def keep(name,tensor):
        value=tensor.detach().to('cpu').contiguous().clone()
        require(bool(t.isfinite(value).all().item()),'nonfinite epoch tensor')
        flat[name]=value
    for name,value in model.state().items(): keep('model.'+name,value)
    for name,value in best_state.items(): keep('best_model.'+name,value)
    state=opt.state_dict(); scalar_state={}
    for ident,slots in state['state'].items():
        for name,value in slots.items():
            if t.is_tensor(value): keep(f'optimizer.{ident}.{name}',value)
            else: scalar_state.setdefault(ident,{})[name]=value
    keep('rng.cpu',t.get_rng_state())
    cuda_states=t.cuda.get_rng_state_all()
    for j,value in enumerate(cuda_states): keep(f'rng.cuda.{j}',value)
    metadata=dict(format=FORMAT,epoch=epoch,fit_rows=rows,optimizer_steps=count,total_optimizer_steps=3*math.ceil(rows/32),next_epoch=epoch+1,next_draw_index=0,
        accumulation_pending=False,model_mode_at_boundary='eval',next_epoch_mode='train',
        optimizer_groups=pack(state['param_groups']),optimizer_non_tensor_state=pack(scalar_state),
        parameter_names=['encoder.'+n for n,_ in model.enc.model.named_parameters()]+['head.'+n for n,_ in model.head.named_parameters()],
        best_epoch=best_epoch,best_selection_key=pack(best_key),history=history,python_rng_state=pack(random.getstate()),
        numpy_rng_usage='none_in_training; exact draw orders persisted',cuda_rng_devices=len(cuda_states),
        torch_version=str(t.__version__),lineage=lineage,
        tensor_inventory={k:dict(dtype=str(v.dtype),shape=list(v.shape)) for k,v in flat.items()})
    receipt=commit_epoch(dest,metadata,flat,save_file)
    verify_epoch(dest/f'epoch{epoch}')
    return digest(safe(dest/f'epoch{epoch}','receipt.json'))


def fit(train,inner,outer,payload,fold,dest,lineage):
    from safetensors.torch import save_file
    begin=perf_counter(); model=Model(ROOT,'S02',len(CLASSES),(8,4,False),90400+fold); opt=optimizer(model)
    path=dest/'training-progress.jsonl'
    def progress(stage,**extra):
        append(path,dict(stage=stage,elapsed_seconds=perf_counter()-begin,resources=model.resource(),**extra))
    try:
        progress('model_initialized',optimizer_steps=0)
        tr,ttr=model.tokens(train); iv,tiv=model.tokens(inner); progress('inner_tokens_ready',optimizer_steps=0)
        y=np.asarray([CLASSES.index(r['category']) for r in train]); iy=np.asarray([CLASSES.index(r['category']) for r in inner])
        total=3*math.ceil(len(tr)/32); count=0; best=None; best_state=None; history=[]; checkpoint_receipts=[]
        for epoch,order in enumerate(payload['orders'],1):
            model.mode(True); losses=[]; gradients=[]; epoch_start=perf_counter()
            for offset in range(0,len(tr),32):
                chosen=order[offset:offset+32]; count+=1
                for group in opt.param_groups: group['lr']=group['base_lr']*schedule(count,total)
                loss,norm=model.update([tr[j] for j in chosen],y[chosen],payload['corrected_weights'][chosen],opt,8)
                losses.append(loss); gradients.append(norm)
                if count%100==0:
                    progress('optimizer',epoch=epoch,optimizer_steps=count,loss=loss,gradient_norm=norm)
                    print('R66BR1_STEP',count,'/',total,'seconds',round(perf_counter()-begin,1),flush=True)
            train_seconds=perf_counter()-epoch_start; evaluation_start=perf_counter()
            scores=model.predict(iv,8); m=metrics(iy,scores.argmax(1),CLASSES); key=selection_key('EC',m,epoch)
            record=dict(epoch=epoch,inner=m,optimizer_steps=count,mean_batch_loss=float(np.mean(losses)),
                max_gradient_norm=max(gradients),training_seconds=train_seconds,inner_evaluation_seconds=perf_counter()-evaluation_start)
            history.append(record)
            if best is None or key>best[0]: best=(key,epoch); best_state=model.state()
            snapshot_start=perf_counter()
            receipt=save_boundary(model,opt,best_state,best[0],best[1],history,epoch,count,len(tr),dest,lineage)
            checkpoint_receipts.append(receipt)
            progress('epoch_committed',epoch=epoch,optimizer_steps=count,inner=m,receipt_sha256=receipt,
                checkpoint_seconds=perf_counter()-snapshot_start)
            print('R66BR1_EPOCH_COMMITTED',epoch,'inner macro',m['macro'],'seconds',round(perf_counter()-begin,1),flush=True)
        require(count==total and best_state is not None,'recovery exact optimizer budget')
        model.restore(best_state); checkpoint=dest/'checkpoint.safetensors'
        require(not checkpoint.exists(),'recovery selected checkpoint already exists')
        save_file(best_state,str(checkpoint)); del best_state,opt
        progress('selected_checkpoint_saved',optimizer_steps=count,selected_epoch=best[1])
        # Outer text is tokenized and forwarded only after inner selection is fixed.
        ov,tov=model.tokens(outer); scores=model.predict(ov,8)
        progress('outer_prediction_complete',optimizer_steps=count)
        return scores,dict(epochs=history,selected_epoch=best[1],selection_scope='inner_group_holdout_only',
            optimizer_steps=count,epochs_trained=3,epoch_receipt_sha256=checkpoint_receipts,
            checkpoint_format=FORMAT,loss_denominator='actual_effective_batch_rows',per_example_weighting='W03/(N*q)',
            truncated=dict(inner_fit=ttr,inner_holdout=tiv,outer=tov),elapsed_seconds=perf_counter()-begin,**model.resource())
    finally: model.enc.close()


def worker(ref,fold,stage):
    c,p,_=config(cpu=False); environment=env_check()
    require(environment['python']==c['semantic_python_version'],'recovery semantic Python version')
    run,dest,plan=worker_contract(ref,fold,stage)
    ctx=prepare_context(c,p,references=False); tr,iv,outer,ev=ctx['scopes'][fold]; record=plan['folds'][fold]
    require(ctx['records'][fold]['split']==record['split'] and ctx['records'][fold]['train_ids']==record['train_ids']
        and ctx['records'][fold]['eval_ids']==record['eval_ids'],'recovery worker scopes')
    if stage=='encoder':
        payload=read_payload(verified(dest,'sampler.npz',record['sampler_sha256']))
        require(check_payload(payload,[ctx['truth'][i][0] for i in tr],[ctx['groups'][i] for i in tr])
            ==record['payload_arrays_sha256'],'recovery payload identity')
        dump(dest/'encoder-started.json',dict(fold=fold,optimizer_steps=0,source_sha256=plan['source_sha256']))
        lineage=dict(fold=fold,plan_source_sha256=plan['source_sha256'],sampler_sha256=record['sampler_sha256'],
            fit_ids_sha256=record['split']['fit_id_sha256'],inner_ids_sha256=record['split']['inner_id_sha256'],
            parent_run=plan['parent_run'],parent_plan_sha256=plan['parent_plan_sha256'])
        scores,training=fit([ctx['data'][i] for i in tr],[ctx['data'][i] for i in iv],[ctx['data'][i] for i in ev],payload,fold,dest,lineage)
        require(training['optimizer_steps']==record['optimizer_steps'] and source_hashes()==plan['source_sha256'],'recovery completed encoder contract')
        write_predictions(dest/'direct-predictions.csv',ev,fold,scores)
        dump(dest/'encoder-result.json',dict(fold=fold,status='completed',training=training,
            outer=metrics([CLASSES.index(ctx['truth'][i][0]) for i in ev],scores.argmax(1),CLASSES),
            checkpoint_sha256=digest(safe(dest,'checkpoint.safetensors')),predictions_sha256=digest(safe(dest,'direct-predictions.csv')),
            sampler_sha256=record['sampler_sha256'],**FLAGS))
    else:
        er=load(safe(dest,'encoder-result.json')); cp=verified(dest,'checkpoint.safetensors',er['checkpoint_sha256'])
        require(er['status']=='completed' and not (dest/'embeddings.npy').exists(),'recovery extraction prerequisite')
        dump(dest/'extraction-started.json',dict(fold=fold,checkpoint_sha256=er['checkpoint_sha256']))
        stats=extract(ROOT,cp,len(CLASSES),[ctx['data'][i] for i in outer+ev],dest/'embeddings.npy')
        require(digest(cp)==er['checkpoint_sha256'] and source_hashes()==plan['source_sha256'],'recovery extraction provenance')
        dump(dest/'extraction.json',dict(fold=fold,checkpoint_sha256=er['checkpoint_sha256'],train_ids=record['train_ids'],
            eval_ids=record['eval_ids'],array_sha256=digest(safe(dest,'embeddings.npy')),encoder_training=False,**stats,**FLAGS))
    print('R66BR1_'+stage.upper()+'_COMPLETE',fold,flush=True)
