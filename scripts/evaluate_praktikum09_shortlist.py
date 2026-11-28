"""Однократная validation-проверка замороженного shortlist."""
import argparse
from src.ml.optimization_runs import ROOT, validate_frozen


def main():
    p=argparse.ArgumentParser(); p.add_argument('--shortlist-run',required=True); a=p.parse_args()
    out=validate_frozen(a.shortlist_run)
    print('VALIDATION_COMPLETE'); print('RUN:',out.relative_to(ROOT).as_posix())

if __name__=='__main__': main()
