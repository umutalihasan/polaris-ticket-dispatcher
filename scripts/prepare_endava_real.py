"""Подготовка только отдельного источника Endava."""
import argparse
import json
from pathlib import Path
from src.ml.endava_data import prepare

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--archive',required=True,type=Path)
    print(json.dumps(prepare(p.parse_args().archive),ensure_ascii=False,indent=2))
