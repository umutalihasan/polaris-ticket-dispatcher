import argparse
import json
from pathlib import Path
from src.ml.research_r5 import prepare,fit_stage,benchmark_stage
if __name__=='__main__':
    p=argparse.ArgumentParser(); modes=p.add_mutually_exclusive_group(required=True); modes.add_argument('--preflight',action='store_true'); modes.add_argument('--fit',action='store_true'); modes.add_argument('--benchmark',action='store_true'); p.add_argument('--fit-run'); p.add_argument('--semantic-python'); a=p.parse_args()
    if a.benchmark and not (a.fit_run and a.semantic_python): p.error('--fit-run and --semantic-python required')
    root=Path(__file__).resolve().parents[1]; prepared=prepare(root)
    if a.preflight: result=prepared[-1]; marker='R5_PREFLIGHT_OK_NO_FIT'
    elif a.fit: result=fit_stage(root,prepared); marker='R5_BENCHMARK_FIT_COMPLETE'
    else: result=benchmark_stage(root,prepared,a.fit_run,a.semantic_python); marker='R5_RUNTIME_COMPLETE_NO_FIT'
    print(json.dumps(result,indent=2,ensure_ascii=True)); print(marker)
