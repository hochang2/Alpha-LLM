"""
lock.py — Minimal cross-process file lock.

Needed once multiple run_baseline.py processes (e.g. different Brain accounts
running batches in parallel) share the same local state/parquet files: the
read-modify-write pattern in state.py/run_baseline.py's _append_parquet is not
safe against concurrent writers on its own — two processes can both read the
old file, then each write back their own version, silently dropping whichever
one wrote first (a lost update, not a crash, so it wouldn't even surface as
a visible error).
"""
import os
import time
from contextlib import contextmanager


@contextmanager
def file_lock(path, timeout=30, poll=0.2):
    lock_path = str(path) + ".lock"
    start = time.time()
    fd = None
    while fd is None:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_RDWR)
        except FileExistsError:
            if time.time() - start > timeout:
                raise TimeoutError(f"Timed out waiting for lock: {lock_path}")
            time.sleep(poll)
    try:
        yield
    finally:
        os.close(fd)
        os.remove(lock_path)
