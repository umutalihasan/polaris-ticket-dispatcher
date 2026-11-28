"""PID handshake before the unchanged offline R5 encoder protocol."""
import argparse
import json
import os
from pathlib import Path
from src.ml.research_r5_encoder import serve

if __name__ == '__main__':
    p=argparse.ArgumentParser(); p.add_argument('encoder',choices=['S01','S02']); p.add_argument('device',choices=['cpu','cuda']); a=p.parse_args()
    print(json.dumps({'encoder_pid':os.getpid()}),flush=True)
    serve(Path(__file__).resolve().parents[1],a.encoder,a.device)
