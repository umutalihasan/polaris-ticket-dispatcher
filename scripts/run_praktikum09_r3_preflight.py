"""R3 read-only preflight. No downloads, encoders, training, or validation access."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import random
import re
import shutil
import stat
import subprocess
import sys
import unicodedata
from collections import Counter
from importlib import metadata

ROOT = Path(__file__).resolve().parents[1]
R2 = 'runs/p097r2-20261127T054620Z-d2ccfaa6'
R2_PIN = '8ce0b65a3533b0309361c95547c006bf109ff882a3d3e780294ce1e1039164da'
TRAIN = 'data/external/endava-real/prepared/train.csv'
TRAIN_PIN = '4f493b1f2d95b5420fc14d72b463a2ff3bef3c780adfe812fba89248991357d9'
FOLD_PIN = 'ca716dfb75823ce1884ffd4d799cd0e744110c8bf307a629aeff4aef497b4715'
IDS = {f'R2-{task}{i:02}' for task, n in [('EC', 3), ('EU', 4)] for i in range(1, n+1)}
FILES = {f'candidates/{c}/{name}' for c in IDS for name in ('candidate.json','fold_metrics.json','predictions.csv','resources.json','weights.json')} | {'conditional_metrics.json','joint_metrics.json','metadata.json','paired_metrics.json','pareto_frontier.csv','ranking.csv','registry.json'}

def require(ok, message):
    if not ok: raise ValueError(message)

def safe(root, rel):
    parts = rel.split('/')
    require(all(p not in ('', '.', '..') and ':' not in p and '\\' not in p for p in parts), 'Unsafe relative path')
    p = Path(root)
    for part in parts:
        p = p / part
        s = p.lstat()
        require(not stat.S_ISLNK(s.st_mode) and not (getattr(s,'st_file_attributes',0) & 0x400), 'Link/reparse forbidden')
    require(p.is_file() and p.stat().st_nlink == 1, 'Regular non-hardlinked file required')
    return p

def sha(data): return hashlib.sha256(data).hexdigest()

def read(root, rel, expected=None):
    data = safe(root, rel).read_bytes()
    if expected is not None: require(sha(data)==expected, 'Fingerprint mismatch: '+rel)
    return data

def obj(data): return json.loads(data.decode('utf-8-sig'))

def verify_r2(root, pin=R2_PIN):
    m = obj(read(root, R2+'/manifest.json', pin))
    require(m['status']=='completed' and m['deployable'] is False and set(m['files'])==FILES, 'R2 manifest contract')
    for name, expected in m['files'].items():
        require(re.fullmatch('[a-f0-9]{64}', expected) is not None,'Invalid hash')
        read(root,R2+'/'+name,expected)
    require(obj(read(root,R2+'/status.json'))=={'status':'completed'},'R2 incomplete')
    meta=obj(read(root,R2+'/metadata.json',m['files']['metadata.json']))
    require(meta['policy']=='endava-r2-sparse-v1' and meta['attempted_fits']==21 and meta['completed_configs']==7 and meta['failed_configs']==0 and meta['validation_read'] is False and meta['final_test_read'] is False and meta['deployable'] is False,'R2 metadata contract')
    require(meta['fold_hashes']['endava-native-v1']==FOLD_PIN and meta['provenance']['legacy']['train_sha256']['endava-native-v1']==TRAIN_PIN,'R2 provenance mismatch')
    rows=obj(read(root,R2+'/registry.json',m['files']['registry.json']))
    require(len(rows)==7 and {r['id'] for r in rows}==IDS and all(r['status']=='completed' and r['attempted_fits']==3 for r in rows),'R2 registry contract')
    require(len({r['fingerprint'] for r in rows})==7,'Duplicate candidate fingerprint')
    # Only source paths from the pinned manifest metadata are authorized, never datasets.
    sources=meta['provenance']['legacy']['source_sha256'] | meta['provenance']['source_sha256']
    for name,h in sources.items():
        require(name.startswith(('src/','scripts/','configs/','contracts/')) or name=='requirements-lock.txt','Unexpected source path')
        read(root,name,h)
    return {'manifest_sha256':pin,'verified_files':len(FILES),'verified_candidate_files':35,'verified_source_files':len(sources),'completed_configs':7,'attempted_fits':21,'endava_fold_sha256':FOLD_PIN}

def inventory():
    result={'python':platform.python_version(),'architecture':platform.machine(),'platform':platform.system(),'packages':{}}
    for name in ('torch','transformers','sentence-transformers','numpy','langdetect','safetensors','huggingface-hub'):
        try: result['packages'][name]=metadata.version(name)
        except metadata.PackageNotFoundError: result['packages'][name]=None
    exe=shutil.which('nvidia-smi')
    result['gpu_inventory']=None
    if exe:
        try:
            p=subprocess.run([exe,'--query-gpu=name,driver_version,memory.total,memory.free','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=15,check=True)
            result['gpu_inventory']=[dict(name=r[0].strip(),driver=r[1].strip(),total_mib=int(r[2]),free_mib=int(r[3])) for r in csv.reader(p.stdout.splitlines())]
        except (OSError,ValueError,IndexError,subprocess.SubprocessError): result['gpu_inventory_error']='NVIDIA_SMI_QUERY_FAILED'
    result['disk_free_bytes']=shutil.disk_usage(ROOT).free
    return result

def train_rows(root):
    raw=read(root,TRAIN,TRAIN_PIN)
    require(b'\x00' not in raw,'NUL in train')
    rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline='')))
    require(len(rows)==33995 and len({r['id'] for r in rows})==len(rows) and all(r['id'] for r in rows),'Train row/ID mismatch')
    require(all(r['ticket_type'] in ('0','1') and (r['ticket_type']=='1')==(r['urgency']=='3') for r in rows),'Applicability mismatch')
    require(sum(r['ticket_type']=='0' for r in rows)==9713,'Type 0 mismatch')
    return rows

def scopes(rows):
    return {'EC':[r for r in rows if r['category'] in {'1','3','4','5','6','7','8','9','11','12'}], 'EU':[r for r in rows if r['ticket_type']=='0' and r['urgency'] in {'0','1','2'}]}

def script_profile(rows):
    counts=Counter()
    for r in rows:
        text=r['subject']+' '+r['text']
        letters=[unicodedata.name(c,'') for c in text if c.isalpha()]
        if not letters: counts['no_letters']+=1
        elif all(x.startswith('LATIN ') for x in letters): counts['latin_only']+=1
        else: counts['contains_non_latin']+=1
    return dict(counts)

def language_sample(rows, cap, seed, detect):
    sampled=random.Random(seed).sample(rows,min(cap,len(rows)))
    counts=Counter()
    for r in sampled:
        # Bound per-document detector work; no preprocessing of actual ML inputs.
        text=r['subject'][:500]+' '+r['text'][:4000]
        if sum(c.isalpha() for c in text)<20:
            counts['unknown_short']+=1; continue
        try: probs=detect(text)
        except Exception: counts['unknown_detector']+=1; continue
        if not probs or probs[0].prob<.85: counts['unknown_ambiguous']+=1; continue
        code=probs[0].lang
        counts[code if re.fullmatch('[a-z]{2,3}(-[a-zA-Z]{2,8})?',code) else 'unknown_detector']+=1
    return {'sample_n':len(sampled),'scope_n':len(rows),'seed':seed,'counts':dict(sorted(counts.items())),'english_share_all_sample':counts['en']/len(sampled)}

def language_report(root):
    require(metadata.version('langdetect')=='1.0.9','Install langdetect==1.0.9 in isolated environment')
    from langdetect import DetectorFactory, detect_langs
    DetectorFactory.seed=907
    groups=scopes(train_rows(root)); require(len(groups['EC'])==33986 and len(groups['EU'])==9713,'Scope mismatch')
    result={}
    for name,rows in groups.items():
        result[name]={'script_counts':script_profile(rows),**language_sample(rows,1600 if name=='EC' else 1200,907 if name=='EC' else 908,detect_langs)}
    return {'detector':'langdetect==1.0.9','scope':result,'train_sha256':TRAIN_PIN,'limitations':['Language estimates are noisy for technical text and mixed languages.','Sampling is deterministic, not stratified by class.','Unknown includes short and uncertain documents; Latin script is not English.','No encoder is selected by this report.']}

def cuda_smoke():
    import torch
    available=torch.cuda.is_available()
    report={'torch':str(torch.__version__),'cuda_build':torch.version.cuda,'cuda_available':available,'synthetic_matmul_ok':False}
    if available:
        torch.cuda.reset_peak_memory_stats()
        with torch.inference_mode():
            x=torch.ones((128,128),device='cuda',dtype=torch.float32); y=x@x
            torch.cuda.synchronize(); require(bool(torch.all(y==128).item()),'CUDA numerical mismatch')
        report.update(synthetic_matmul_ok=True,device=torch.cuda.get_device_name(0),capability=list(torch.cuda.get_device_capability(0)),peak_allocated_bytes=torch.cuda.max_memory_allocated(),peak_reserved_bytes=torch.cuda.max_memory_reserved())
    return report

def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['evidence','inventory','language','cuda']); a=p.parse_args()
    # Disable library network paths; no remote model loads are implemented.
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
    if a.mode=='evidence': result=verify_r2(ROOT); result['train_sha256']=sha(read(ROOT,TRAIN,TRAIN_PIN))
    elif a.mode=='inventory': result=inventory()
    elif a.mode=='language': result=language_report(ROOT)
    else: result=cuda_smoke()
    print(json.dumps(dict(policy='endava-r3-preflight-v1',mode=a.mode,new_cv_fits=0,validation_read=False,final_test_read=False,result=result),indent=2,ensure_ascii=True))
    print('R3_PREFLIGHT_'+a.mode.upper()+'_OK_NO_FIT')

if __name__=='__main__': main()
