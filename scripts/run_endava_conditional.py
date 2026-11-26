"""T01/T02/U01/U02 only; explicit local invocation."""
import argparse
from src.ml.baseline96 import fit_profile, preflight, ENDAVA

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--preflight',action='store_true'); a=parser.parse_args()
    (preflight if a.preflight else fit_profile)(ENDAVA)
