"""R6.0: evidence audit or isolated synthetic training smoke; never opens held-out splits."""
import argparse
import json
import os
import sys
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from src.ml.research_r6_preflight import evidence, load, digest, require, safe, policy, gpu_budget

ROOT=Path(__file__).resolve().parents[1]
CONFIG='configs/praktikum09-r6-preflight.json'


class MemoryLimit(RuntimeError):
    pass


def gpu_attempt(c, encoder, attempt):
    # No dataset access. Random initial weights using local architecture config only.
    os.environ['HF_HUB_OFFLINE']='1'; os.environ['TRANSFORMERS_OFFLINE']='1'
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'; os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
    import torch
    from transformers import AutoConfig, AutoModel
    require(sys.version_info[:2]==(3,13),'use isolated Python 3.13 semantic environment')
    require(torch.cuda.is_available(),'CUDA not available')
    torch.manual_seed(907); torch.cuda.manual_seed_all(907)
    device=torch.device('cuda:0'); reserve=512*2**20
    free,total=torch.cuda.mem_get_info(device); budget=gpu_budget(free,total)
    torch.cuda.set_per_process_memory_fraction(min(1.0,budget/total),device)
    torch.cuda.reset_peak_memory_stats(device)
    path=safe(ROOT,c['encoder_snapshots'][encoder]+'/config.json')
    config=AutoConfig.from_pretrained(str(path.parent),local_files_only=True,trust_remote_code=False)
    model=AutoModel.from_config(config,trust_remote_code=False).to(device).train()
    head=torch.nn.Linear(config.hidden_size,10).to(device)
    optim=torch.optim.AdamW(list(model.parameters())+list(head.parameters()),lr=2e-5,foreach=False)
    dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    scaler=torch.amp.GradScaler('cuda',enabled=dtype==torch.float16)
    batch,seq,accum=attempt['micro_batch'],256,attempt['gradient_accumulation']
    if attempt['checkpointing']: model.gradient_checkpointing_enable()
    require(seq<=config.max_position_embeddings,'sequence limit')
    before=head.weight.detach().clone(); min_free=free; losses=[]
    probe_name,probe=next((n,p) for n,p in reversed(list(model.named_parameters())) if p.requires_grad and p.ndim==2 and "pooler" not in n)
    encoder_before=probe.detach().clone()
    def guard_memory():
        nonlocal min_free
        torch.cuda.synchronize(); min_free=min(min_free,torch.cuda.mem_get_info(device)[0])
        if min_free<reserve: raise MemoryLimit("sampled VRAM reserve breached")
        if torch.cuda.max_memory_reserved(device)>budget: raise MemoryLimit("allocator budget breached")
    guard_memory()
    for step in range(2):
        optim.zero_grad(set_to_none=True)
        for micro in range(accum):
            ids=torch.randint(0,config.vocab_size,(batch,seq),device=device); labels=(torch.arange(batch,device=device)+micro*batch+step*32)%10
            with torch.autocast('cuda',dtype=dtype):
                hidden=model(input_ids=ids,attention_mask=torch.ones_like(ids)).last_hidden_state
                loss=torch.nn.functional.cross_entropy(head(hidden.mean(dim=1)),labels)/accum
            require(bool(torch.isfinite(loss).item()),'nonfinite loss')
            scaler.scale(loss).backward(); losses.append(float(loss.detach().item())*accum)
            guard_memory()
        scaler.unscale_(optim)
        require(all(bool(torch.isfinite(p.grad).all().item()) for p in list(model.parameters())+list(head.parameters()) if p.grad is not None),'nonfinite gradient')
        require(probe.grad is not None and bool((probe.grad!=0).any().item()),"encoder probe gradient missing/zero")
        require(head.weight.grad is not None,"head gradient missing")
        scaler.step(optim); scaler.update(); guard_memory()
    require(not torch.equal(before,head.weight),'optimizer did not update head')
    require(not torch.equal(encoder_before,probe),'optimizer did not update encoder probe')
    peak=torch.cuda.max_memory_reserved(device); guard_memory()
    return {'encoder':encoder,'status':'synthetic_architecture_smoke_pass','python':sys.version.split()[0],'torch':torch.__version__,'cuda':torch.version.cuda,'device':torch.cuda.get_device_name(device),'config_sha256':digest(path),'weights':'random_from_local_config_not_pretrained','dtype':str(dtype),'micro_batch':batch,'sequence_length':seq,'gradient_accumulation':accum,'synthetic_optimizer_steps':2,'effective_batch':batch*accum,'gradient_checkpointing':attempt['checkpointing'],'encoder_probe_parameter':probe_name,'encoder_parameter_updated':True,'head_parameter_updated':True,'losses':losses,'initial_free_bytes':free,'total_bytes':total,'budget_bytes':budget,'min_sampled_free_bytes':min_free,'peak_reserved_bytes':peak,'peak_allocated_bytes':torch.cuda.max_memory_allocated(device),'training_on_real_data':False,'limitations':'sampled device free memory; allocator cap excludes non-PyTorch allocations; no guarantee against external GPU allocations or transient peaks'}


def gpu(c,encoder):
    """Each bounded fallback has a fresh allocator and an isolated process."""
    require(sys.version_info[:2]==(3,13),'use isolated Python 3.13 semantic environment')
    attempts=[]
    for i,attempt in enumerate(c['gpu_attempts']):
        try:
            proc=subprocess.run([sys.executable,'-m','scripts.run_praktikum09_r6_preflight','gpu','--encoder',encoder,'--worker-attempt',str(i)],cwd=ROOT,encoding='utf-8',capture_output=True,timeout=600,env={**os.environ,'PYTHONUTF8':'1','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'})
        except subprocess.TimeoutExpired:
            attempts.append({'attempt':attempt,'status':'worker_timeout'}); break
        if proc.returncode!=0:
            attempts.append({'attempt':attempt,'status':'worker_error','reason':proc.stderr[-3000:]}); break
        lines=[line for line in proc.stdout.splitlines() if line.startswith('R6_GPU_ATTEMPT_JSON:')]
        if len(lines)!=1:
            attempts.append({'attempt':attempt,'status':'worker_protocol_error'}); break
        result=json.loads(lines[0].split(':',1)[1]); require(result['attempt']==attempt,'GPU attempt mismatch')
        attempts.append(result)
        if result['status']=='synthetic_architecture_smoke_pass':
            return {**result,'attempts':attempts,'fallback_exhausted':False}
        if result['status']!='memory_limit': break
    return {'encoder':encoder,'status':'synthetic_smoke_blocked','attempts':attempts,'fallback_exhausted':len(attempts)==len(c['gpu_attempts']) and all(x['status']=='memory_limit' for x in attempts),'training_on_real_data':False}


def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['evidence','gpu']); p.add_argument('--encoder',choices=['S01','S02']); p.add_argument('--worker-attempt',type=int,choices=range(4),help=argparse.SUPPRESS); a=p.parse_args()
    require((a.mode=='gpu')==bool(a.encoder),'encoder required only in gpu mode')
    c=load(safe(ROOT,CONFIG)); policy(c)
    require(a.worker_attempt is None or a.mode=='gpu','worker mode only for GPU')
    data=(ROOT/'data').resolve(); allowed=(ROOT/c['train_path']).resolve() if a.mode=='evidence' else None
    def guard(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes,os.PathLike)): return
        path=Path(os.fsdecode(args[0])).resolve()
        if path.is_relative_to(data) and path!=allowed:
            raise PermissionError('R6 DATA ACCESS BLOCKED')
        if path==allowed and len(args)>2 and isinstance(args[2],int) and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            raise PermissionError('R6 DATA WRITE BLOCKED')
    sys.addaudithook(guard)
    if a.worker_attempt is not None:
        import torch
        attempt=c['gpu_attempts'][a.worker_attempt]
        try: result=gpu_attempt(c,a.encoder,attempt)
        except (torch.cuda.OutOfMemoryError,MemoryLimit) as exc:
            result={'status':'memory_limit','reason':str(exc)[:1000],'encoder':a.encoder,'training_on_real_data':False,'synthetic_optimizer_steps_completed':'not_verified_on_failed_attempt'}
        print('R6_GPU_ATTEMPT_JSON:'+json.dumps({**result,'attempt':attempt},ensure_ascii=True,allow_nan=False)); return
    result=evidence(ROOT,c) if a.mode=='evidence' else gpu(c,a.encoder)
    report={'policy':c['policy'],'mode':a.mode,'new_cv_fits':0,'new_benchmark_fits':0,'real_data_training':False,'validation_read':False,'final_test_read':False,'deployable':False,'freeze_authorized':False,'source_sha256':{n:digest(ROOT/n) for n in (CONFIG,'src/ml/research_r6_preflight.py','scripts/run_praktikum09_r6_preflight.py')},'result':result}
    runs=ROOT/'runs'; require(runs.is_dir() and not runs.is_symlink() and not getattr(runs.lstat(),'st_file_attributes',0)&0x400,'unsafe runs directory')
    run=runs/('p097r6preflightv2-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8]); run.mkdir(exist_ok=False)
    report['run']=run.relative_to(ROOT).as_posix(); out=run/'report.json'; out.write_text(json.dumps(report,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')
    (run/'manifest.json').write_text(json.dumps({'status':'completed' if a.mode=='evidence' or result['status']=='synthetic_architecture_smoke_pass' else 'blocked','deployable':False,'files':{'report.json':digest(out)}},indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2)); print('R6_PREFLIGHT_'+a.mode.upper()+'_REPORT_OK_NO_REAL_FIT' if a.mode=='evidence' or result['status']=='synthetic_architecture_smoke_pass' else 'R6_PREFLIGHT_GPU_BLOCKED_NO_REAL_FIT')
    if a.mode=='gpu' and result['status']!='synthetic_architecture_smoke_pass': sys.exit(2)

if __name__=='__main__': main()
