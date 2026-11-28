import argparse
import json
from pathlib import Path
from src.ml.research_r4 import run

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--preflight',action='store_true'); a=p.parse_args()
    result=run(Path(__file__).resolve().parents[1],a.preflight)
    print(json.dumps(result,indent=2,ensure_ascii=True))
    print('R4_PREFLIGHT_OK_NO_FIT' if a.preflight else 'R4_STAGE_COMPLETE')
