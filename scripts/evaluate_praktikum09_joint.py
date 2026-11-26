"""Combine verified completed runs, no model fit."""
import argparse
from src.ml.baseline96 import aggregate

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--polaris-run',required=True); p.add_argument('--endava-run',required=True)
    a=p.parse_args(); aggregate(a.polaris_run,a.endava_run)
