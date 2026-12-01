"""Process-local nesting over the existing machine/user production lock.
Never adopts an existing lock from another process, even if its PID looks stale.
"""
import os,threading
from pathlib import Path
_owner=None
_depth=0
def acquire():
    global _owner,_depth
    current=(os.getpid(),threading.get_ident())
    if _owner==current:
        _depth+=1
        return current
    if _owner is not None:raise RuntimeError("GPU already owned in this process")
    path=Path.home()/".historic-battles-anubis.lock"
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    try:
        os.write(fd,str(os.getpid()).encode())
    except BaseException:
        path.unlink()
        raise
    finally:os.close(fd)
    _owner=current;_depth=1
    return current
def release(token):
    global _owner,_depth
    if token!=_owner or token!=(os.getpid(),threading.get_ident()) or _depth<1:
        raise RuntimeError("GPU ownership mismatch")
    _depth-=1
    if not _depth:
        (Path.home()/".historic-battles-anubis.lock").unlink()
        _owner=None
