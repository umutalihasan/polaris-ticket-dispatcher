"""Run DDL and smoke checks on an isolated, disposable PostgreSQL container."""
import argparse, subprocess, time, uuid, secrets, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SQL=ROOT/'docs/08-api-storage-ui/database'
def run(*args, data=None, check=True):
    return subprocess.run(['docker',*args],input=data,capture_output=True,check=check,timeout=180)
def main():
    p=argparse.ArgumentParser();p.add_argument('--image',default='postgres:17');a=p.parse_args()
    name='polaris-p8-smoke-'+uuid.uuid4().hex[:12]; result={'container':name,'image':a.image,'ddl_passed':False,'smoke_passed':False,'removed':False}; started=False
    try:
        run('info'); run('run','-d','--name',name,'--network','none','-e','POSTGRES_PASSWORD='+secrets.token_hex(24),'-e','POSTGRES_DB=polaris_smoke','-e','POSTGRES_INITDB_ARGS=--encoding=UTF8',a.image); started=True
        for _ in range(60):
            if run('exec',name,'pg_isready','-h','127.0.0.1','-U','postgres','-d','polaris_smoke',check=False).returncode==0: break
            time.sleep(1)
        else: raise RuntimeError('PostgreSQL not ready')
        cmd=('exec','-i',name,'psql','-X','-U','postgres','-d','polaris_smoke','-v','ON_ERROR_STOP=1')
        result['server']=run(*cmd,'-Atc',"SELECT version() || ' | ' || current_setting('server_encoding')").stdout.decode().strip()
        if not result['server'].endswith('UTF8'): raise RuntimeError('UTF8 required')
        for file,field in [('schema.sql','ddl_passed'),('smoke-check.sql','smoke_passed')]:
            out=run(*cmd,data=(SQL/file).read_bytes()); result[field]=True; print(out.stdout.decode(errors='replace'),end='')
        result['ticket_rows_after_rollback']=int(run(*cmd,'-Atc','SELECT count(*) FROM tickets').stdout)
        if result['ticket_rows_after_rollback']!=0: raise RuntimeError('Smoke rollback failed')
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError, RuntimeError) as e:
        result['error_type']=type(e).__name__
        if isinstance(e,subprocess.CalledProcessError): result['error_output']=(e.stderr or b'').decode(errors='replace')[-3000:]
        else: result['error_output']=str(e)
    finally:
        if started: result['removed']=run('rm','-f',name,check=False).returncode==0
        print(json.dumps(result,indent=2,ensure_ascii=False))
    return 0 if result['ddl_passed'] and result['smoke_passed'] and result['removed'] and not result.get('error_type') else 1
if __name__=='__main__': raise SystemExit(main())
