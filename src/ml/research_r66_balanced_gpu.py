"""Isolated semantic worker: exact FT02 model/update with fixed S5a/IC-W03 draws."""
import math
from time import perf_counter

import numpy as np

from src.ml.research_r6_preflight import require,verified,digest,load,safe
from src.ml.research_r6_neural import metrics,selection_key
from src.ml.research_r6_neural_gpu import Model,optimizer
from src.ml.research_r6_hybrid_gpu import extract
from src.ml.research_r3_encoder import env_check,offline,gpu_init,snapshot
from src.ml.research_r66_balanced import CLASSES,FLAGS,check_payload,array_hash,schedule
from src.ml.research_r66_balanced_io import (ROOT,MODEL_DIR,config,source_hashes,input_context,worker_contract,
    read_payload,dump,append,write_predictions)


def preflight():
    c,p,_=config(cpu=False); offline(); environment=env_check()
    require(environment['python']==c['semantic_python_version']=='3.13.5','original semantic Python 3.13.5 required')
    _,meta=snapshot(ROOT,'S02')
    verified(ROOT,MODEL_DIR+'/snapshot.json',p['encoder']['snapshot_sha256'])
    require(meta['model']['repo']==p['encoder']['repo'] and meta['model']['revision']==p['encoder']['revision'],'S02 snapshot identity')
    torch,cap=gpu_init(); require(torch.cuda.is_bf16_supported() and cap<=5*1024**3,'BF16/GPU contract')
    free,_=torch.cuda.mem_get_info(); require(free>=512*1024**2,'GPU reserve')
    return dict(python=environment['python'],packages=environment['packages'],device=torch.cuda.get_device_name(0),
        allocator_cap_bytes=cap,free_vram_bytes=free,model_loaded=False,model_forwards=0,optimizer_steps=0,**FLAGS)


def fit(root,train,inner,outer,payload,seed,checkpoint,progress_path):
    from safetensors.torch import save_file
    model=Model(root,'S02',len(CLASSES),(8,4,False),seed); opt=optimizer(model); start=perf_counter()
    try:
        tr,truncated_tr=model.tokens(train); iv,truncated_iv=model.tokens(inner)
        y=np.asarray([CLASSES.index(r['category']) for r in train]); iy=np.asarray([CLASSES.index(r['category']) for r in inner])
        steps=3*math.ceil(len(tr)/32); count=0; best=None; state=None; history=[]
        for epoch,order in enumerate(payload['orders'],1):
            model.mode(True); losses=[]; norms=[]
            for offset in range(0,len(tr),32):
                chosen=order[offset:offset+32]; count+=1
                for group in opt.param_groups: group['lr']=group['base_lr']*schedule(count,steps)
                loss,norm=model.update([tr[j] for j in chosen],y[chosen],payload['corrected_weights'][chosen],opt,8)
                losses.append(loss); norms.append(norm)
                if count%100==0:
                    print('R66B_OPTIMIZER_STEP',count,'/',steps,flush=True)
                    append(progress_path,dict(epoch=epoch,optimizer_steps=count,loss=loss,gradient_norm=norm))
            prob=model.predict(iv,8); measured=metrics(iy,prob.argmax(1),CLASSES); key=selection_key('EC',measured,epoch)
            record=dict(epoch=epoch,inner=measured,mean_batch_loss=float(np.mean(losses)),max_gradient_norm=max(norms),optimizer_steps=count)
            history.append(record); append(progress_path,record)
            print('R66B_EPOCH',epoch,'inner macro',measured['macro'],flush=True)
            if best is None or key>best[0]: best=(key,epoch); state=model.state()
        require(count==steps and state is not None,'B exact optimizer steps')
        model.restore(state); require(not checkpoint.exists(),'B checkpoint already exists')
        save_file(state,str(checkpoint)); del state,opt
        # No outer tokenization/forward before inner checkpoint selection and restoration.
        ov,truncated_ov=model.tokens(outer); prob=model.predict(ov,8)
        return prob,dict(epochs=history,selected_epoch=best[1],selection_scope='inner_group_holdout_only',
            optimizer_steps=count,epochs_trained=3,loss_denominator='actual_effective_batch_rows',
            per_example_weighting='W03/(N*q)',truncated=dict(inner_fit=truncated_tr,inner_holdout=truncated_iv,outer=truncated_ov),
            elapsed_seconds=perf_counter()-start,**model.resource())
    finally:
        model.enc.close()


def worker(ref,fold,stage):
    c,p,_=config(cpu=False); offline(); env=env_check()
    require(env['python']==c['semantic_python_version'],'semantic Python drift')
    run,dest,plan=worker_contract(ref,fold,stage)
    ctx=input_context(c,p,references=False,build_payloads=False)
    tr,iv,outer,ev=ctx['scopes'][fold]; rec=plan['folds'][fold]
    require(ctx['records'][fold]['split']==rec['split'] and ctx['records'][fold]['train_ids']==rec['train_ids']
        and ctx['records'][fold]['eval_ids']==rec['eval_ids'],'B worker data scopes')
    require(source_hashes()==plan['source_sha256'],'B worker source identity')
    if stage=='encoder':
        payload=read_payload(verified(dest,'sampler.npz',rec['sampler_sha256']))
        hashes=check_payload(payload,[ctx['truth'][i][0] for i in tr],[ctx['groups'][i] for i in tr])
        require(hashes==rec['payload_arrays_sha256'],'CPU persisted sampling schedule drift')
        dump(dest/'encoder-started.json',dict(fold=fold,optimizer_steps=0,source_sha256=plan['source_sha256']))
        scores,training=fit(ROOT,[ctx['data'][i] for i in tr],[ctx['data'][i] for i in iv],[ctx['data'][i] for i in ev],
            payload,90400+fold,dest/'checkpoint.safetensors',dest/'training-progress.jsonl')
        require(training['optimizer_steps']==rec['optimizer_steps'],'recorded step parity')
        write_predictions(dest/'direct-predictions.csv',ev,fold,scores)
        m=metrics([CLASSES.index(ctx['truth'][i][0]) for i in ev],scores.argmax(1),CLASSES)
        require(source_hashes()==plan['source_sha256'],'source changed during encoder fit')
        dump(dest/'encoder-result.json',dict(fold=fold,status='completed',training=training,outer=m,
            checkpoint_sha256=digest(safe(dest,'checkpoint.safetensors')),predictions_sha256=digest(safe(dest,'direct-predictions.csv')),
            sampler_sha256=rec['sampler_sha256'],**FLAGS))
    else:
        encoder=load(safe(dest,'encoder-result.json')); checkpoint=verified(dest,'checkpoint.safetensors',encoder['checkpoint_sha256'])
        require(encoder['status']=='completed' and not (dest/'embeddings.npy').exists(),'B extraction prerequisite')
        dump(dest/'extraction-started.json',dict(fold=fold,checkpoint_sha256=encoder['checkpoint_sha256']))
        stats=extract(ROOT,checkpoint,len(CLASSES),[ctx['data'][i] for i in outer+ev],dest/'embeddings.npy')
        require(digest(checkpoint)==encoder['checkpoint_sha256'] and source_hashes()==plan['source_sha256'],'extraction checkpoint/source drift')
        dump(dest/'extraction.json',dict(fold=fold,checkpoint_sha256=encoder['checkpoint_sha256'],train_ids=rec['train_ids'],
            eval_ids=rec['eval_ids'],array_sha256=digest(safe(dest,'embeddings.npy')),encoder_training=False,**stats,**FLAGS))
    print('R66B_'+stage.upper()+'_WORKER_COMPLETE',fold,flush=True)
