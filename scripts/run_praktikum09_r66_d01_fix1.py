"""D01: явные команды пользователя, без автоматического запуска обучения."""
import os
import sys
sys.dont_write_bytecode=True
for name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
os.environ.update(PYTHONDONTWRITEBYTECODE='1',PYTHONIOENCODING='utf-8',HF_HUB_OFFLINE='1',
    TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',TOKENIZERS_PARALLELISM='false')

import argparse
import json
from pathlib import Path
from src.ml.research_r66_d01 import require
from src.ml.research_r66_d01_fix1_io import ROOT,configuration,audit_guard,source_hashes

def main():
    p=argparse.ArgumentParser(description='R6.6.D01 train-only supervised contrastive pilot')
    modes=p.add_mutually_exclusive_group()
    for flag in ('preflight','run','verify','status'): modes.add_argument('--'+flag,action='store_true')
    modes.add_argument('--export-json',metavar='NEW_ZIP_PATH')
    p.add_argument('--_worker',choices=('encoder','extraction','hybrid','preflight'),help=argparse.SUPPRESS)
    p.add_argument('--_ref',help=argparse.SUPPRESS)
    p.add_argument('--_fold',type=int,choices=(0,1,2),help=argparse.SUPPRESS)
    a=p.parse_args(); c=configuration()
    require(Path.cwd().resolve()==ROOT,'Run from actual repository root')
    if a._worker:
        require(not any((a.preflight,a.run,a.verify,a.status,a.export_json)),'Mixed worker/public modes')
        if a._worker=='preflight':
            import re
            from src.ml.research_r66_d01_fix1_runtime import scratch_path,activate_scratch,import_probe,no_links
            require(a._ref is not None and re.fullmatch(r'runs/p097r66d01fix1-probe-[a-f0-9]{32}',a._ref),'FIX1 probe reference')
            probe=ROOT/a._ref; no_links(probe)
            require(probe.is_dir(),'FIX1 probe directory missing')
            audit_guard([probe],allow_train=False,scratch=[scratch_path(probe,'preflight')])
            source_hashes(c); activate_scratch(probe,'preflight')
            print('R66D01FIX1_GPU_METADATA',json.dumps(import_probe(c),sort_keys=True),flush=True)
        else:
            require(a._ref is not None and a._fold is not None,'Worker scope missing')
            if a._worker=='hybrid':
                from src.ml.research_r66_d01_fix1_run import hybrid
                hybrid(a._ref,a._fold)
            else:
                from src.ml.research_r66_d01_fix1_gpu import worker
                worker(a._ref,a._fold,a._worker)
        return
    require(any((a.preflight,a.run,a.verify,a.status,a.export_json)),'Choose --preflight, --run, --status, --verify or --export-json')
    require(sys.version.split()[0]==c['cpu_python'] and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),'Use original CPU .venv')
    writes=[]
    if a.export_json: writes.append(Path(a.export_json).resolve())
    from src.ml.research_r66_d01_fix1_runtime import parent_inventory
    audit_guard(writes,allow_train=bool(a.preflight or a.run),inventory_roots=parent_inventory(c,ROOT))
    from src.ml import research_r66_d01_fix1_run as runner
    if a.preflight: runner.preflight(c,writes)
    elif a.run: runner.run(c,writes)
    elif a.export_json: runner.export_json(c,a.export_json)
    else: runner.status(c,verify=a.verify)

if __name__=='__main__': main()
