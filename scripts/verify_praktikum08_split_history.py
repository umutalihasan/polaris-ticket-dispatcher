"""Verify only the two approved splits against the pre-No8 Git metadata."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PRIOR = '83ed27e0e541dc9db507c82d517fffcbba3ca981'
EXPECTED = {
    'train': '5961d63c3b532e8a28c0748a8def9b3f03d9cc7349435c0750ba9da44a639e8d',
    'validation': '2c44d23ba97bd6f9d64faba81c92ce4b4116503c10be1c234266c8f8f146dfcd',
}


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def sha256(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify():
    prior = git('rev-parse', '--verify', PRIOR + '^{commit}').decode().strip()
    if prior != PRIOR or git('rev-parse', '--verify', '044dc1a^').decode().strip() != prior:
        raise ValueError('Unexpected pre-No8 baseline; do not substitute a newer commit.')
    metadata = json.loads(git('show', prior + ':reports/split_metadata.json'))
    hashes = metadata['sha256']
    out = {'prior_commit': prior, 'historical_source': 'reports/split_metadata.json:sha256',
           'files': {}, 'holdout_read': False}
    for name, expected in EXPECTED.items():
        historical = hashes[name]
        if not isinstance(historical, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', historical):
            raise ValueError('Invalid historical SHA-256: ' + name)
        path = ROOT / 'data' / (name + '.csv')
        if not path.is_file() or path.is_symlink() or path.parent.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise ValueError('Missing or unsafe approved split: ' + name)
        current = sha256(path)
        out['files'][name] = {'historical_sha256': historical.lower(), 'current_sha256': current,
                              'matches_historical': current == historical.lower(),
                              'matches_8_10_1': current == expected}
    out['historical_byte_identity'] = all(v['matches_historical'] for v in out['files'].values())
    out['current_evidence_matches'] = all(v['matches_8_10_1'] for v in out['files'].values())
    out['provenance_verified_against_prior_hashes'] = out['historical_byte_identity'] and out['current_evidence_matches']
    return out


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        out = verify()
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        raise SystemExit('Verification unavailable: ' + str(exc)) from exc
    print(json.dumps(out, indent=2))
    return 0 if out['provenance_verified_against_prior_hashes'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
