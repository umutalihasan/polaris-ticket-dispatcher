import argparse
import json
from pathlib import Path
from src.ml.research_r3_cv import run

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--cache-run',required=True); p.add_argument('--preflight',action='store_true'); a=p.parse_args()
    result=run(Path(__file__).resolve().parents[1],a.cache_run,a.preflight)
    print(json.dumps(result,indent=2,ensure_ascii=True)); print('R3_CV_PREFLIGHT_OK_NO_FIT' if a.preflight else 'R3_CV_STAGE_COMPLETE')
