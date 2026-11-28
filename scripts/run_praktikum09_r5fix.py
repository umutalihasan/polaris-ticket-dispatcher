import argparse
import json
from pathlib import Path
from src.ml import research_r5 as r5
from src.ml import research_r5fix as fix

if __name__=='__main__':
    p=argparse.ArgumentParser(); m=p.add_mutually_exclusive_group(required=True); m.add_argument('--preflight',action='store_true'); m.add_argument('--benchmark',action='store_true'); m.add_argument('--freeze-preview',action='store_true'); p.add_argument('--semantic-python'); a=p.parse_args()
    if a.benchmark and not a.semantic_python: p.error('--semantic-python required')
    root=Path(__file__).resolve().parents[1]; prepared=r5.prepare(root)
    if a.preflight:
        fix.verify_old(root,prepared); result=dict(policy=fix.POLICY,verified_old_benchmark_files=4,verified_fit_files=11,new_benchmark_fits=0,new_cv_fits=0,validation_read=False,final_test_read=False,correction_source_sha256=fix.source_hashes(root)); marker='R5_FIX_PREFLIGHT_OK_NO_FIT'
    elif a.benchmark: result=fix.benchmark(root,prepared,a.semantic_python); marker='R5_FIX_RUNTIME_COMPLETE_NO_FIT'
    else: result=fix.draft(root,prepared); marker='F_FREEZE_PREVIEW_ONLY_NO_FIT'
    print(json.dumps(result,indent=2,ensure_ascii=True)); print(marker)
