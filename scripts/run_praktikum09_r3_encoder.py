import argparse
import json
from pathlib import Path
from src.ml.research_r3_encoder import download,run

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['download','smoke','extract']); p.add_argument('--smoke-run'); a=p.parse_args(); root=Path(__file__).resolve().parents[1]
    if a.mode=='download': download(root); print('R3_SNAPSHOT_OK')
    else:
        result=run(root,a.mode,a.smoke_run); print(json.dumps(result,indent=2,ensure_ascii=True)); print('R3_'+a.mode.upper()+'_OK_NO_FIT')
