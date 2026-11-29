"""Контроль только собственных процессов; синтетические проверки без ML и fit."""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import queue
import subprocess
import sys
import threading
import time


class MonitorError(RuntimeError):
    def __init__(self, message, report=None):
        super().__init__(message)
        self.report = report or {}


class WindowsJob:
    """KILL_ON_JOB_CLOSE, без breakaway. Commit accounting не является RSS."""
    def __init__(self):
        if os.name != 'nt':
            raise MonitorError('Windows Job Objects require Windows')
        from ctypes import wintypes as w
        size = ctypes.c_size_t

        class Basic(ctypes.Structure):
            _fields_ = [('user', ctypes.c_int64), ('job_user', ctypes.c_int64),
                        ('flags', w.DWORD), ('minimum', size), ('maximum', size),
                        ('active', w.DWORD), ('affinity', size),
                        ('priority', w.DWORD), ('scheduling', w.DWORD)]

        class IO(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in
                        ('reads', 'writes', 'other', 'read_bytes', 'write_bytes', 'other_bytes')]

        class Extended(ctypes.Structure):
            _fields_ = [('basic', Basic), ('io', IO), ('process_limit', size),
                        ('job_limit', size), ('process_peak', size), ('job_peak', size)]

        class Accounting(ctypes.Structure):
            _fields_ = [(n, ctypes.c_int64) for n in ('user', 'kernel', 'period_user', 'period_kernel')] + [
                (n, w.DWORD) for n in ('faults', 'total', 'active', 'terminated')]

        self.extended, self.accounting = Extended, Accounting
        self.api = ctypes.WinDLL('kernel32', use_last_error=True)
        signatures = {
            'CreateJobObjectW': ([ctypes.c_void_p, w.LPCWSTR], w.HANDLE),
            'SetInformationJobObject': ([w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD], w.BOOL),
            'QueryInformationJobObject': ([w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p], w.BOOL),
            'AssignProcessToJobObject': ([w.HANDLE, w.HANDLE], w.BOOL),
            'IsProcessInJob': ([w.HANDLE, w.HANDLE, ctypes.POINTER(w.BOOL)], w.BOOL),
            'OpenProcess': ([w.DWORD, w.BOOL, w.DWORD], w.HANDLE),
            'TerminateJobObject': ([w.HANDLE, w.UINT], w.BOOL),
            'CloseHandle': ([w.HANDLE], w.BOOL),
        }
        for name, (args, restype) in signatures.items():
            fn = getattr(self.api, name)
            fn.argtypes, fn.restype = args, restype
        self.handle = self.api.CreateJobObjectW(None, None)
        if not self.handle:
            raise MonitorError('CreateJobObjectW failed: ' + str(ctypes.get_last_error()))
        limits = Extended()
        limits.basic.flags = 0x2000
        if not self.api.SetInformationJobObject(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            self.close()
            raise MonitorError('SetInformationJobObject failed')

    def _process(self, pid, assign=False):
        rights = 0x1000 | (0x0100 | 0x0001 if assign else 0)
        handle = self.api.OpenProcess(rights, False, pid)
        if not handle:
            raise MonitorError('OpenProcess failed for owned PID ' + str(pid))
        return handle

    def assign(self, pid):
        handle = self._process(pid, True)
        try:
            if not self.api.AssignProcessToJobObject(self.handle, handle):
                raise MonitorError('Job assignment failed; no automatic PID-tree fallback')
        finally:
            self.api.CloseHandle(handle)

    def contains(self, pid):
        from ctypes import wintypes as w
        handle = self._process(pid)
        try:
            value = w.BOOL()
            if not self.api.IsProcessInJob(handle, self.handle, ctypes.byref(value)):
                raise MonitorError('IsProcessInJob failed')
            return bool(value.value)
        finally:
            self.api.CloseHandle(handle)

    def active(self):
        value = self.accounting()
        if not self.api.QueryInformationJobObject(self.handle, 1, ctypes.byref(value), ctypes.sizeof(value), None):
            raise MonitorError('Job accounting failed')
        return int(value.active)

    def commit_peak(self):
        value = self.extended()
        if not self.api.QueryInformationJobObject(self.handle, 9, ctypes.byref(value), ctypes.sizeof(value), None):
            raise MonitorError('Job memory accounting failed')
        return int(value.job_peak)

    def terminate(self):
        if self.handle and not self.api.TerminateJobObject(self.handle, 1):
            raise MonitorError('TerminateJobObject failed')

    def close(self):
        if self.handle:
            self.api.CloseHandle(self.handle)
            self.handle = None


def identity(process):
    return process.pid, process.create_time()


def validate_handshake(message, token, launcher, process_factory, job=None):
    if message.get('kind') != 'ready' or message.get('token') != token:
        raise MonitorError('Invalid worker handshake nonce/type')
    pid = message.get('pid')
    if type(pid) is not int or pid <= 0:
        raise MonitorError('Invalid worker PID')
    worker = process_factory(pid)
    if abs(worker.create_time() - float(message.get('created', -1))) > 1e-6:
        raise MonitorError('Worker PID creation time mismatch')
    ancestry = [worker, *worker.parents()]
    descendant = identity(launcher) in [identity(p) for p in ancestry]
    if not descendant:
        if job is None or not job.contains(pid):
            raise MonitorError('Worker is not owned by the launched process/job')
    if job is not None and not job.contains(pid):
        # The venv redirector can spawn Python before Popen returns to assign
        # the launcher. Attach that already-created, verified descendant before GO.
        if descendant:
            job.assign(pid)
        if not job.contains(pid):
            raise MonitorError('Worker is outside the assigned job')
    return worker


def sample_processes(processes):
    """Сумма одного момента; PID+creation time исключает повторный счёт."""
    import psutil
    rows = {}
    for process in processes:
        try:
            key = identity(process)
            if process.is_running() and process.status() != psutil.STATUS_ZOMBIE:
                rows[key] = int(process.memory_info().rss)
        except psutil.NoSuchProcess:
            continue
    return rows


def run_worker(command, *, cwd, env, token, backend='job', timeout=180.0,
               rss_limit=2 * 1024 ** 3, interval=.02):
    """Gate до нагрузки; stdout содержит только ready/result JSON. Нет fit."""
    import psutil
    if backend not in ('job', 'pid-tree') or timeout <= 0 or rss_limit <= 0:
        raise ValueError('Invalid monitor policy')
    job = WindowsJob() if backend == 'job' else None
    child = None
    tracked = {}
    worker = None
    messages = queue.Queue()
    stderr = bytearray()
    report = dict(backend=backend, containment='job_object' if job else 'best_effort_pid_tree',
                  sampled_tree_peak_rss_bytes=0, launcher_peak_rss_bytes=0,
                  worker_peak_rss_bytes=0, samples=0, historical_F0_enforcement_verified=False,
                  sampled_RSS_is_not_unique_physical_memory=True, real_training_executed=False)
    start = time.monotonic()
    finished_at = None
    stdout_thread = stderr_thread = None

    def read_stdout():
        try:
            for line in iter(lambda: child.stdout.readline(1024 * 1024), ''):
                if len(line) >= 1024 * 1024:
                    raise MonitorError('Worker output limit exceeded')
                messages.put(json.loads(line))
        except Exception as exc:
            messages.put({'reader_error': str(exc)})

    def read_stderr():
        while True:
            block = child.stderr.read(4096)
            if not block:
                return
            if len(stderr) < 32768:
                stderr.extend(block.encode('utf-8')[:32768 - len(stderr)])

    def discover():
        for p in list(tracked.values()):
            try:
                for member in p.children(recursive=True):
                    tracked[identity(member)] = member
            except psutil.NoSuchProcess:
                pass

    def cleanup():
        if child is None:
            return
        try:
            discover()
        except Exception as exc:
            report['cleanup_discovery_error'] = str(exc)
        if job:
            try:
                job.terminate()
            except Exception as exc:
                report['job_termination_error'] = str(exc)
        # Also covers assignment failure before the launcher joined the job.
        for p in reversed(list(tracked.values())):
            try:
                if identity(p) in tracked and p.is_running():
                    p.kill()
            except psutil.NoSuchProcess:
                pass
        limit = time.monotonic() + 5
        while time.monotonic() < limit:
            alive = sample_processes(tracked.values())
            if not alive and (job is None or job.active() == 0):
                child.wait(timeout=1)
                report['cleanup_verified_for_observed_processes'] = True
                return
            time.sleep(.02)
        report['cleanup_verified_for_observed_processes'] = False
        raise MonitorError('Owned processes remain after cleanup', report)

    try:
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        child = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 text=True, encoding='utf-8', errors='strict',
                                 creationflags=flags)
        launcher = psutil.Process(child.pid)
        tracked[identity(launcher)] = launcher
        report['launcher_pid'] = child.pid
        if job:
            job.assign(child.pid)
        stdout_thread = threading.Thread(target=read_stdout, daemon=True)
        stderr_thread = threading.Thread(target=read_stderr, daemon=True)
        stdout_thread.start()
        stderr_thread.start()
        result = None
        while True:
            if time.monotonic() - start > timeout:
                raise MonitorError('Worker timeout')
            discover()
            sample = sample_processes(tracked.values())
            report['samples'] += 1
            report['sampled_tree_peak_rss_bytes'] = max(report['sampled_tree_peak_rss_bytes'], sum(sample.values()))
            report['launcher_peak_rss_bytes'] = max(report['launcher_peak_rss_bytes'], sample.get(identity(launcher), 0))
            if worker is not None:
                report['worker_peak_rss_bytes'] = max(report['worker_peak_rss_bytes'], sample.get(identity(worker), 0))
            if sum(sample.values()) > rss_limit:
                raise MonitorError('Sampled process-tree RSS limit exceeded')
            try:
                message = messages.get(timeout=interval)
            except queue.Empty:
                message = None
            if message is not None:
                if 'reader_error' in message:
                    raise MonitorError('Malformed worker JSON: ' + message['reader_error'])
                if worker is None:
                    worker = validate_handshake(message, token, launcher, psutil.Process, job)
                    tracked[identity(worker)] = worker
                    report['worker_pid'] = worker.pid
                    report['worker_created'] = worker.create_time()
                    child.stdin.write(json.dumps({'go': token}) + '\n')
                    child.stdin.flush()
                    child.stdin.close()
                else:
                    if result is not None or message.get('kind') != 'result' or message.get('token') != token:
                        raise MonitorError('Unexpected/duplicate worker result')
                    result = message['payload']
            if child.poll() is not None:
                finished_at = finished_at or time.monotonic()
                if sample_processes(tracked.values()) or (job and job.active()):
                    if time.monotonic() - finished_at < .2:
                        continue
                    raise MonitorError('Descendant survived worker completion')
                stdout_thread.join(timeout=1)
                if stdout_thread.is_alive():
                    raise MonitorError('Worker output did not reach EOF')
                if message is not None or not messages.empty():
                    continue
                if child.returncode != 0 or worker is None or result is None:
                    raise MonitorError('Worker exited without successful result: ' + stderr.decode('utf-8', 'replace'))
                break
        if job:
            report['job_peak_committed_bytes_not_RSS'] = job.commit_peak()
        report.update(status='passed', observed_processes=len(tracked), elapsed_seconds=time.monotonic() - start,
                      cleanup_verified_for_observed_processes=True)
        return dict(payload=result, monitor=report)
    except BaseException as exc:
        report.update(status='failed', error=str(exc))
        try:
            cleanup()
        except Exception as cleanup_error:
            report['cleanup_error'] = str(cleanup_error)
        raise MonitorError(str(exc), report) from exc
    finally:
        report['observed_processes'] = len(tracked)
        report['observed_process_identities'] = [dict(pid=pid, created=created) for pid, created in tracked]
        if job:
            job.close()
        for thread in (stdout_thread, stderr_thread):
            if thread is not None:
                thread.join(timeout=1)
        if child is not None:
            for stream in (child.stdin, child.stdout, child.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except (OSError, ValueError):
                        pass


def handshake(token, *, wrong=False):
    import psutil
    print(json.dumps(dict(kind='ready', token='wrong' if wrong else token,
                          pid=os.getpid(), created=psutil.Process().create_time())), flush=True)
    response = json.loads(sys.stdin.readline())
    if response != {'go': token}:
        raise MonitorError('Parent did not authorize the worker workload')


def synthetic_worker(mode, token):
    if mode == 'missing':
        time.sleep(30)
        return
    handshake(token, wrong=mode == 'wrong-token')
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    if mode == 'tree':
        code = ('import subprocess,sys,time; '
                'p=subprocess.Popen([sys.executable,"-B","-c","import time; time.sleep(.4)"],'
                'creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)); '
                'print(p.pid,flush=True); p.wait(); time.sleep(.05)')
        p = subprocess.Popen([sys.executable, '-B', '-c', code], stdout=subprocess.PIPE,
                             text=True, creationflags=flags)
        grandchild = int(p.stdout.readline())
        p.wait(timeout=10)
        p.stdout.close()
        payload = dict(synthetic=True, descendant_pids=[p.pid, grandchild], new_fits=0)
    elif mode in ('timeout', 'orphan'):
        p = subprocess.Popen([sys.executable, '-B', '-c', 'import time; time.sleep(30)'], creationflags=flags)
        time.sleep(30 if mode == 'timeout' else .2)
        payload = dict(synthetic=True, descendant_pids=[p.pid], new_fits=0)
    else:
        raise ValueError('Unknown synthetic case')
    print(json.dumps(dict(kind='result', token=token, payload=payload)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--synthetic-worker', choices=('tree', 'timeout', 'orphan', 'wrong-token', 'missing'), required=True)
    parser.add_argument('--token', required=True)
    arguments = parser.parse_args()
    synthetic_worker(arguments.synthetic_worker, arguments.token)
