#!/usr/bin/env python3
"""WSL interop adapter for an existing Windows Godot console executable.
Only translate explicit filesystem arguments; never alter res:// or user scene arguments."""
import os,subprocess,sys
from pathlib import Path

def translated(args,convert):
    result=[];i=0
    while i<len(args):
        token=args[i];result.append(token);i+=1
        if token=="--":
            result.extend(args[i:]);break
        if token in {"--path","--write-movie"}:
            if i==len(args):raise ValueError("Missing Godot path")
            path=Path(args[i]).absolute()
            result.append(convert(str(path)));i+=1
    return result

def windows_path(path):
    return subprocess.check_output(["wslpath","-w",path],text=True).strip()

def main():
    exe=Path(os.environ["HISTORIC_BATTLES_WINDOWS_GODOT"])
    if not exe.is_file() or exe.suffix.lower()!=".exe":raise ValueError("Existing Windows Godot console executable required")
    if not Path("/proc/sys/fs/binfmt_misc/WSLInterop").exists() and not os.environ.get("WSL_INTEROP"):raise ValueError("WSL interop unavailable")
    args=translated(sys.argv[1:],windows_path)
    return subprocess.run([str(exe),*args],stdin=subprocess.DEVNULL).returncode
if __name__=="__main__":raise SystemExit(main())
