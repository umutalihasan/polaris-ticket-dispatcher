"""Команды repository без автоматического ML execution."""
import argparse
import hashlib
import json
from pathlib import Path,PurePosixPath
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'docs/archive-manifest.json'

def digest(data): return hashlib.sha256(data).hexdigest()

def safe_path(name):
    p=PurePosixPath(name)
    allowed=(name.startswith('docs/') and p.suffix=='.md') or (
        name.startswith(('src/ml/','scripts/','tests/','configs/')) and p.suffix in ('.py','.txt','.json'))
    if not allowed or p.is_absolute() or '..' in p.parts or '\\' in name or ':' in name:
        raise ValueError('Invalid archived source path')
    dest=ROOT
    for part in p.parts:
        dest=dest/part
        if dest.is_symlink() or (dest.exists() and getattr(dest.lstat(),'st_file_attributes',0)&0x400):
            raise ValueError('Linked/reparse destination is not allowed')
    if not dest.resolve().is_relative_to(ROOT): raise ValueError('Destination outside repository')
    return dest

def archive(action,group):
    manifest=json.loads(MANIFEST.read_text(encoding='utf-8'))
    ref=manifest['source_commit']
    if len(ref)!=40 or any(c not in '0123456789abcdef' for c in ref): raise ValueError('Invalid archive commit')
    entries=[e for e in manifest['files'] if group=='all' or e['group']==group]
    pending=[]; present=0
    for e in entries:
        name=e['path']; dest=safe_path(name)
        if len(e['sha256'])!=64: raise ValueError('Invalid archive fingerprint')
        if dest.exists():
            if digest(dest.read_bytes())!=e['sha256']: raise ValueError('Different existing file: '+name)
            present+=1; continue
        if action=='list': continue
        result=subprocess.run(['git','--no-replace-objects','show',ref+':'+name],cwd=ROOT,
                              capture_output=True,check=False,timeout=15)
        if result.returncode:
            raise RuntimeError('Archive snapshot is missing locally. Fetch full Git history explicitly before retrying.')
        content=result.stdout
        if digest(content)!=e['sha256']: raise ValueError('Archive content mismatch: '+name)
        pending.append((dest,content))
    if action=='restore':
        # Verify every selected file before writing; never overwrite existing work.
        for dest,content in pending:
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as stream: stream.write(content)
    print(json.dumps(dict(group=group,selected=len(entries),already_present=present,
        restored=len(pending) if action=='restore' else 0,source_commit=ref,
        ML_or_tests_executed=False),indent=2))

def main():
    parser=argparse.ArgumentParser(description='Repository commands; archived sources are restored without execution')
    sub=parser.add_subparsers(dest='command',required=True)
    ap=sub.add_parser('archive',help='Inspect or restore historical documentation/experiments')
    ap.add_argument('action',choices=('list','check','restore'))
    ap.add_argument('--group',choices=('all','docs','experiments'),default='all')
    sys.path.insert(0,str(ROOT))
    from src.artifact_bundle import add_cli,dispatch
    from src import recovery_research
    from services import management
    add_cli(sub)
    recovery_research.add_cli(sub)
    management.add_cli(sub)
    args=parser.parse_args()
    if args.command=='archive':
        archive(args.action,args.group)
    else:
        try:
            if args.command=='research':
                recovery_research.dispatch(args,ROOT)
            elif args.command=='integration':
                management.dispatch(args,ROOT)
            else:
                dispatch(args,ROOT)
        except Exception as exc:
            print(json.dumps(dict(status='failed',error=str(exc),automatic_retry=False),ensure_ascii=False),file=sys.stderr)
            print('P10_FAILED_NO_AUTOMATIC_RETRY' if args.command=='integration' else 'R7_FAILED_NO_AUTOMATIC_RETRY' if args.command=='research'
                  else 'P09_BUNDLE_FAILED_NO_AUTOMATIC_RETRY',file=sys.stderr)
            raise SystemExit(2)

if __name__=='__main__': main()
