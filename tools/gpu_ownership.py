"""Nested process-local ownership of the shared Historic Battles lock.
An existing lock is never adopted, even if its PID looks stale.
"""
import os,threading
from pathlib import Path
_owner=None
_depth=0
_identity=None
_path=None
_mutex=threading.RLock()
def acquire():
    global _owner,_depth,_identity,_path
    with _mutex:
        current=(os.getpid(),threading.get_ident())
        if _owner==current:
            assert_owned()
            _depth+=1
            return current
        if _owner is not None:raise RuntimeError("GPU already owned in this process")
        path=Path.home()/".historic-battles-anubis.lock"
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
        try:
            os.write(fd,str(os.getpid()).encode())
            st=os.fstat(fd)
            _identity=(st.st_dev,st.st_ino)
        except BaseException:
            path.unlink()
            raise
        finally:os.close(fd)
        _path=path;_owner=current;_depth=1
        return current
def assert_owned():
    if _owner!=(os.getpid(),threading.get_ident()) or _depth<1:raise RuntimeError("GPU ownership mismatch")
    st=_path.lstat()
    if (st.st_dev,st.st_ino)!=_identity or _path.read_text()!=str(os.getpid()):
        raise RuntimeError("GPU lock replaced; refusing to proceed")
def release(token):
    global _owner,_depth,_identity,_path
    with _mutex:
        if token!=_owner:raise RuntimeError("GPU ownership mismatch")
        assert_owned()
        _depth-=1
        if not _depth:
            _path.unlink()
            _owner=None;_identity=None;_path=None
