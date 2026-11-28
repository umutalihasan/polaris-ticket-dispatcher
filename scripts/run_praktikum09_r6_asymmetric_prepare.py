"""No-fit source contract export. Never opens any data files."""
import argparse
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path
from src.ml.research_r6_preflight import require, verified, safe, load, digest, manifest, policy
from src.ml.research_r6_asymmetric import CANDIDATES, OUTER_FITS, RESERVE_FITS, INNER_FITS_DEFERRED

ROOT=Path(__file__).resolve().parents[1]
R61='runs/p097r6decision-20261127T133357Z-31b960e5'
R61_SHA='1acc711461477e3176365c4c70006a368e1b833e6cd2b49b9e689b37b1879f22'
CONFIG='configs/praktikum09-r6-preflight.json'
CONFIG_SHA='d48435685de9bbb3241d37db350083e5143f7065a322b890748a0e64f989c3cd'
R4='runs/p097r4-20261127T082851Z-71d5ebd9'
CACHE='runs/p097r3cache-20261127T071944Z-680a154c'

def export(root, output):
    root=root.resolve(); output=output.resolve(); require(not output.is_relative_to(root),'export must be outside repository')
    require(output.suffix.lower()=='.zip' and output.parent.is_dir() and not output.exists(),'new ZIP path required')
    # Defense in depth: reject all access to repository data, even train. No fits.
    data=(root/'data').resolve(); runs=(root/'runs').resolve()
    def guard(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes,os.PathLike)): return
        p=Path(os.fsdecode(args[0])).resolve(); flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
        if p.is_relative_to(data): raise PermissionError('ALL DATA ACCESS BLOCKED')
        if p.is_relative_to(runs) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND): raise PermissionError('HISTORICAL WRITE BLOCKED')
    sys.addaudithook(guard)
    c=load(verified(root,CONFIG,CONFIG_SHA)); policy(c)
    mf=manifest(root,R61,R61_SHA); report=load(verified(root,R61+'/report.json',mf['report.json']))
    require(report['run']==R61 and report['status']=='exploratory_not_nested_verified' and report['category_policy_count']==108 and report['urgency_curve_point_count']==147178,'R6.1 closure mismatch')
    require(not any(report[k] for k in ('new_cv_fits','new_benchmark_fits','validation_read','final_test_read','real_data_training','freeze_authorized','deployable')),'R6.1 scope mismatch')
    require(report['train_sha256']==c['train_sha256'] and report['fold_sha256']==c['fold_sha256'] and report['historical_manifests']==c['runs'],'historical lineage mismatch')
    sources={**c['sources'],**report['source_sha256']}; items={}
    for n,h in sources.items():
        require(n.startswith(('src/','scripts/','configs/','contracts/')) or n=='requirements-lock.txt','non-source export prohibited')
        items[n]=verified(root,n,h)
    # Copy only aggregate metadata, not predictions, cache arrays, text or models.
    for r in (R4,CACHE):
        mp=verified(root,r+'/manifest.json',c['runs'][r]); items[r+'/manifest.json']=mp
        m=load(mp); require(m['status']=='completed','manifest incomplete')
        for n,h in m['files'].items():
            if n=='metadata.json' or (r==R4 and any(n==f'candidates/{i}/{f}' for i in ('R4-EC04','R4-EU04') for f in ('candidate.json','weights.json','fold_metrics.json','resources.json'))):
                items[r+'/'+n]=verified(root,r+'/'+n,h)
    # Fixed source/config references, no raw data or OOF rows in the export.
    items[R61+'/manifest.json']=verified(root,R61+'/manifest.json',R61_SHA)
    items[R61+'/report.json']=verified(root,R61+'/report.json',mf['report.json'])
    info={'policy':'endava-r6-3-source-contract-v1','decisions':['OPT-76','OPT-77','OPT-78','OPT-79'],'candidates':[dict(id=x.id,task=x.task,anchor=x.anchor,factors=dict(x.factors)) for x in CANDIDATES],'outer_fit_budget':OUTER_FITS,'reserve_not_authorized':RESERVE_FITS,'deferred_inner_fit_budget':INNER_FITS_DEFERRED,'new_cv_fits':0,'new_benchmark_fits':0,'train_read':False,'validation_read':False,'final_test_read':False,'fit_runner_ready':False,'source_files':len(sources),'r61_manifest_sha256':R61_SHA,'files':{n:digest(p) for n,p in items.items()}}
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n,p in items.items():
            raw=p.read_bytes(); require(hashlib.sha256(raw).hexdigest()==info['files'][n],'source drift: '+n); z.writestr(n,raw)
        z.writestr('source_contract.json',json.dumps(info,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in info.items() if k!='files'},indent=2)); print('Archive:',output); print('R6_3_SOURCE_CONTRACT_EXPORTED_NO_FIT')

if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('--output',required=True,type=Path); args=a.parse_args(); export(ROOT,args.output)
