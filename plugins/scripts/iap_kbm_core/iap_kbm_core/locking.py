"""Process-level workspace serialization; locks release on process exit."""
from contextlib import contextmanager
from pathlib import Path
import os


@contextmanager
def workspace_lock(workspace):
    root = Path(workspace).resolve()
    if ".iap_kbm" in (part.lower() for part in root.parts):
        raise ValueError(f"Workspace is inside .iap_kbm: {root}. Pass --workspace as the absolute path of the project root (the folder that holds or will hold .iap_kbm).")
    if not root.is_dir():
        raise ValueError(f"Workspace must exist: {root}. Do not create it; pass --workspace as the absolute path of the project root (the folder that holds or will hold .iap_kbm).")
    path = root / ".iap-kbm-workflow.lock"
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(path), flags, 0o600)
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)
