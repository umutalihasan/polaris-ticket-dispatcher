"""Train-only R2 CLI; no validation option."""
import argparse
import json
from src.ml.research_r2 import ROOT,run

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--previous-run',required=True); p.add_argument('--r1-run',required=True); p.add_argument('--preflight',action='store_true'); a=p.parse_args()
    result=run(a.previous_run,a.r1_run,preflight=a.preflight)
    if a.preflight:
        print(json.dumps(result,indent=2)); print('R2_PREFLIGHT_OK_NO_FIT')
    else:
        print('R2_STAGE_COMPLETE'); print('RUN:',result.relative_to(ROOT).as_posix())
