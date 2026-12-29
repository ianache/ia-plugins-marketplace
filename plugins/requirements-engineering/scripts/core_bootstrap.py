"""Reusable core bootstrap for marketplace plugins."""
import os, pathlib, sys, shutil, subprocess, tempfile, hashlib, urllib.request, time, sysconfig
from contextlib import contextmanager

@contextmanager
def installation_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        handle.seek(0, 2)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        deadline = time.monotonic() + 300
        while True:
            handle.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise RuntimeError("Core installation lock timeout")
                time.sleep(0.25)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)

def verify(target, version):
    code = "import sys,pathlib; sys.path.insert(0,sys.argv[1]); import iap_kbm_core as c; from iap_kbm_core import run_core; assert c.__version__==sys.argv[2]; assert pathlib.Path(c.__file__).resolve().is_relative_to(pathlib.Path(sys.argv[1]).resolve())"
    return subprocess.run([sys.executable,"-I","-c",code,str(target),version],capture_output=True,timeout=60).returncode == 0

def ensure_core(version, base_url=None, cache_root=None):
    root = pathlib.Path(cache_root or pathlib.Path.home()/".iap_kbm"/"core")
    target = root/version/(sysconfig.get_platform()+"-"+sys.implementation.cache_tag)
    url = base_url or "https://github.com/ianache/ia-plugins-marketplace/releases/download/core-v"+version
    wheel = "iap_kbm_core-"+version+"-py3-none-any.whl"
    with installation_lock(target.with_name(target.name+".lock")):
        if (target/".complete").is_file() and (target/".complete").read_text()==version and verify(target,version):
            return target
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            tmp=pathlib.Path(tmp)
            for name in (wheel,"SHA256SUMS"):
                for attempt in range(3):
                    try:
                        with urllib.request.urlopen(url+"/"+name,timeout=60) as response:
                            (tmp/name).write_bytes(response.read())
                        break
                    except OSError:
                        if attempt==2: raise
                        time.sleep(2**attempt)
            hashes={line.split()[1].lstrip("*"):line.split()[0] for line in (tmp/"SHA256SUMS").read_text().splitlines() if len(line.split())==2}
            if hashlib.sha256((tmp/wheel).read_bytes()).hexdigest()!=hashes.get(wheel):
                raise RuntimeError("Core wheel checksum mismatch")
            staged=tmp/"installed"
            subprocess.run([sys.executable,"-m","pip","install","--disable-pip-version-check","--no-input","--ignore-installed","--target",str(staged),str(tmp/wheel)],check=True,timeout=240)
            if not verify(staged,version): raise RuntimeError("Core import verification failed")
            (staged/".complete").write_text(version)
            if target.exists(): shutil.rmtree(target)
            staged.rename(target)
    return target
