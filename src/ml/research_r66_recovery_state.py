"""Typed state metadata and receipt-last epoch commits; no Torch import or training."""
import json
import math
import os
from pathlib import Path
import stat

from src.ml.research_r6_preflight import require,digest,load,safe

FORMAT='r66br1-full-epoch-state-v1'
FILES=('training-state.safetensors','state.json','receipt.json')


def pack(value):
    if value is None: return {'kind':'none'}
    if isinstance(value,bool): return dict(kind='bool',value=value)
    if isinstance(value,int): return dict(kind='int',value=value)
    if isinstance(value,float):
        require(math.isfinite(value),'nonfinite state scalar'); return dict(kind='float',value=value)
    if isinstance(value,str): return dict(kind='str',value=value)
    if isinstance(value,(tuple,list)):
        return dict(kind='tuple' if isinstance(value,tuple) else 'list',items=[pack(x) for x in value])
    if isinstance(value,dict): return dict(kind='dict',items=[[pack(k),pack(v)] for k,v in value.items()])
    raise ValueError('unsupported state scalar type')


def unpack(value):
    k=value['kind']
    if k=='none': return None
    if k in ('bool','int','float','str'):
        x=value['value']; expected={'bool':bool,'int':int,'float':float,'str':str}[k]
        require(type(x) is expected,'typed state scalar mismatch')
        require(k!='float' or math.isfinite(x),'nonfinite state scalar'); return x
    if k in ('tuple','list'):
        out=[unpack(x) for x in value['items']]; return tuple(out) if k=='tuple' else out
    if k=='dict':
        pairs=[(unpack(a),unpack(b)) for a,b in value['items']]; out=dict(pairs)
        require(len(out)==len(pairs),'duplicate state metadata key'); return out
    raise ValueError('unknown state metadata type')


def boundary(epoch,rows,steps,next_epoch,next_draw):
    require(type(epoch) is int and 1<=epoch<=3 and rows>0,'epoch boundary scope')
    require(steps==epoch*math.ceil(rows/32) and next_epoch==epoch+1 and next_draw==0,'incomplete epoch boundary')


def tensor_sections(names,cuda_devices):
    names=set(names)
    require(type(cuda_devices) is int and cuda_devices>=1 and 'rng.cpu' in names,'missing RNG state section')
    require(all(any(n.startswith(prefix) for n in names) for prefix in ('model.','best_model.','optimizer.')),
        'missing full training state section')
    require(all(f'rng.cuda.{i}' in names for i in range(cuda_devices)),'missing CUDA RNG state section')


def dump(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(value,f,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2); f.write('\n')


def commit_epoch(fold_dir,metadata,tensors,serializer):
    boundary(metadata['epoch'],metadata['fit_rows'],metadata['optimizer_steps'],metadata['next_epoch'],metadata['next_draw_index'])
    require(metadata['format']==FORMAT and metadata['tensor_inventory'] and set(tensors)==set(metadata['tensor_inventory']),'epoch state tensor inventory')
    tensor_sections(tensors,metadata['cuda_rng_devices'])
    parent=Path(fold_dir); st=parent.lstat()
    require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'epoch parent directory')
    directory=parent/f"epoch{metadata['epoch']}"; directory.mkdir(exist_ok=False)
    directory=directory.resolve(strict=True); require(directory.parent==parent.resolve(strict=True),'epoch path escape')
    partial=directory/'training-state.safetensors.partial'; final=directory/FILES[0]
    serializer(tensors,str(partial))
    require(partial.is_file() and not partial.is_symlink() and partial.stat().st_nlink==1 and not final.exists(),'epoch publication file identity')
    # Single file within an exclusively created, checked directory; preserve partials on failure.
    os.replace(partial,final)
    dump(directory/'state.json',metadata)
    receipt=dict(format=FORMAT,status='committed',epoch=metadata['epoch'],optimizer_steps=metadata['optimizer_steps'],
        files={name:digest(safe(directory,name)) for name in FILES[:2]})
    dump(directory/'receipt.json',receipt)  # Commit marker is always last.
    return receipt


def verify_epoch(directory):
    directory=Path(directory); receipt=load(safe(directory,'receipt.json'))
    require(receipt['format']==FORMAT and receipt['status']=='committed' and set(receipt['files'])==set(FILES[:2]),'epoch commit receipt')
    for name,pin in receipt['files'].items():
        require(digest(safe(directory,name))==pin,'epoch state hash mismatch')
    metadata=load(safe(directory,'state.json'))
    tensor_sections(metadata['tensor_inventory'],metadata['cuda_rng_devices'])
    boundary(metadata['epoch'],metadata['fit_rows'],metadata['optimizer_steps'],metadata['next_epoch'],metadata['next_draw_index'])
    require(receipt['epoch']==metadata['epoch'] and receipt['optimizer_steps']==metadata['optimizer_steps'] and metadata['format']==FORMAT,'epoch receipt counters')
    return metadata,receipt
