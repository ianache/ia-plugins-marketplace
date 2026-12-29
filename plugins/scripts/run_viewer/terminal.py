"""Terminal integrada del visor: un pseudo-terminal por sesión, leído por un hilo y consultado por el navegador.

Windows: ConPTY mediante pywinpty. Linux/macOS: pty de la biblioteca estándar.
No gestiona autenticación: quien la usa (server.py) debe comprobar token y cabeceras antes.
"""
import base64, os, pathlib, shutil, subprocess, sys, threading, uuid

MAX_SESSIONS = 3          # sesiones vivas a la vez
BUF_LIMIT = 512 * 1024    # bytes de salida retenidos por sesión (lo antiguo se descarta)


def _env_sin_sesion():
    """Entorno heredado sin la sesión del visor: la terminal abre una sesión nueva de Claude Code."""
    return {k: v for k, v in os.environ.items() if k != 'CLAUDE_CODE_SESSION_ID'}


class PtySession:
    def __init__(self, argv, cwd, rows=30, cols=120):
        self.lock = threading.Lock()
        self.buf = bytearray()
        self.base = 0            # posición absoluta del primer byte retenido
        self.total = 0           # bytes recibidos en total
        self.alive = True
        self.exit_code = None
        self._closed = False
        if sys.platform == 'win32':
            from winpty import PtyProcess  # pywinpty (ConPTY)
            self._p = PtyProcess.spawn(argv, cwd=str(cwd), env=_env_sin_sesion(), dimensions=(rows, cols))
            self._fd = None
        else:
            import fcntl, pty, struct, termios
            master, slave = pty.openpty()
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', rows, cols, 0, 0))
            self._p = subprocess.Popen(argv, cwd=str(cwd), env=_env_sin_sesion(), stdin=slave, stdout=slave, stderr=slave,
                                       start_new_session=True, close_fds=True)
            os.close(slave)
            self._fd = master
        threading.Thread(target=self._reader, daemon=True).start()

    def _chunks(self):
        if self._fd is None:
            while True:
                try:
                    txt = self._p.read(4096)
                except (EOFError, OSError):  # OSError: el socket se cerró al cerrar la sesión
                    return
                if not txt: return
                yield txt.encode('utf-8', errors='replace')
        else:
            while True:
                try:
                    data = os.read(self._fd, 4096)
                except OSError:
                    return
                if not data: return
                yield data

    def _reader(self):
        for data in self._chunks():
            with self.lock:
                self.buf += data; self.total += len(data)
                if len(self.buf) > BUF_LIMIT:
                    drop = len(self.buf) - BUF_LIMIT
                    del self.buf[:drop]; self.base += drop
        with self.lock:
            self.alive = False
        try:
            if self._fd is None: self.exit_code = self._p.exitstatus
            else: self.exit_code = self._p.wait()
        except Exception:
            self.exit_code = None

    def read_from(self, pos):
        """Salida desde la posición `pos` (bytes ya recibidos por el cliente)."""
        with self.lock:
            truncated = pos < self.base
            start = max(pos, self.base) - self.base
            data = bytes(self.buf[start:])
            return {'data': base64.b64encode(data).decode('ascii'), 'pos': self.total, 'alive': self.alive,
                    'exit_code': self.exit_code, 'truncated': truncated}

    def write(self, text):
        if not self.alive: return
        if self._fd is None: self._p.write(text)
        else: os.write(self._fd, text.encode('utf-8', errors='replace'))

    def resize(self, rows, cols):
        if not self.alive: return
        if self._fd is None:
            self._p.setwinsize(rows, cols)
        else:
            import fcntl, struct, termios
            fcntl.ioctl(self._fd, termios.TIOCSWINSZ, struct.pack('HHHH', rows, cols, 0, 0))

    def close(self):
        if self._closed: return
        self._closed = True
        try:
            if self._fd is None:
                # pywinpty abre dos sockets locales que solo libera close(); él mismo termina el proceso si sigue vivo.
                # No llamar antes a terminate(): isalive() marca closed=True y close() se saltaría los sockets.
                self._p.close(force=True)
            else:
                if self._p.poll() is None: self._p.kill()
                os.close(self._fd)
        except Exception:
            pass
        with self.lock:
            self.alive = False


_SESSIONS = {}
_LOCK = threading.Lock()


def claude_bin():
    """Ejecutable de Claude Code; en Windows puede ser un .cmd, que se lanza con cmd.exe."""
    found = shutil.which('claude')
    if not found: return None
    return ['cmd.exe', '/c', found] if sys.platform == 'win32' and found.lower().endswith(('.cmd', '.bat')) else [found]


def start(argv, cwd):
    """Abre una sesión. Devuelve su id, o None si ya hay MAX_SESSIONS vivas."""
    with _LOCK:
        for sid in [k for k, s in _SESSIONS.items() if not s.alive]:
            _SESSIONS.pop(sid).close()
        if sum(1 for s in _SESSIONS.values() if s.alive) >= MAX_SESSIONS: return None
        sid = uuid.uuid4().hex
        _SESSIONS[sid] = PtySession(argv, pathlib.Path(cwd))
        return sid


def get(sid):
    with _LOCK: return _SESSIONS.get(sid)


def close(sid):
    with _LOCK: s = _SESSIONS.pop(sid, None)
    if s: s.close()
    return s is not None


def close_all():
    with _LOCK:
        items = list(_SESSIONS.values()); _SESSIONS.clear()
    for s in items: s.close()
