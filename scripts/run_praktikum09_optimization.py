"""CLI 9.7: preflight и стадии только train."""
import argparse
from src.ml.optimization_runs import ROOT, preflight, run_stage, STAGES


def main():
    p=argparse.ArgumentParser(); g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--preflight',action='store_true'); g.add_argument('--stage',choices=STAGES[1:-1]); p.add_argument('--previous-run')
    a=p.parse_args()
    if a.preflight:
        if a.previous_run: p.error('Preflight has no predecessor')
        out=preflight()
    else:
        if not a.previous_run: p.error('--previous-run is required')
        out=run_stage(a.stage,a.previous_run)
    print('PREFLIGHT_OK_NO_FIT' if a.preflight else 'STAGE_COMPLETE')
    print('RUN:',out.relative_to(ROOT).as_posix())

if __name__=='__main__': main()
