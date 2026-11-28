"""OPT-10 CLI. Preview is read-only; freeze requires explicit mode."""
import argparse
import json
from src.ml.shortlist_opt10 import ROOT, preview, freeze, verify_frozen


def main():
    p=argparse.ArgumentParser()
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--preview',action='store_true')
    g.add_argument('--freeze',action='store_true')
    g.add_argument('--verify-freeze',action='store_true')
    p.add_argument('--previous-run',required=True)
    a=p.parse_args()
    if a.preview:
        r=preview(a.previous_run)
        print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
        print('OPT10_PREVIEW_OK_NO_FIT')
    elif a.freeze:
        out=freeze(a.previous_run)
        print('OPT10_FREEZE_COMPLETE_NO_FIT'); print('RUN:',out.relative_to(ROOT).as_posix())
    else:
        verify_frozen(a.previous_run)
        print('OPT10_FREEZE_VERIFIED_NO_FIT')


if __name__=='__main__': main()
