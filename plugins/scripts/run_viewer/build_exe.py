"""Empaqueta el visor de runs como ejecutable único con PyInstaller.

Uso (desde cualquier carpeta):
    python plugins/scripts/run_viewer/build_exe.py [--name run-viewer]

Requiere PyInstaller y PyYAML (`pip install pyinstaller pyyaml`).
El resultado queda en plugins/scripts/run_viewer/dist/<nombre>[.exe].
Compilar en cada sistema operativo: PyInstaller no hace compilación cruzada.
"""
import argparse, os, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent


def main(argv=None):
    ap = argparse.ArgumentParser(description='Empaqueta el visor de runs con PyInstaller')
    ap.add_argument('--name', default='run-viewer', help='nombre del ejecutable')
    a = ap.parse_args(argv)
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        sys.exit('ERROR: falta PyInstaller (pip install pyinstaller pyyaml)')
    sep = os.pathsep  # separador de --add-data: ';' en Windows, ':' en Linux/macOS
    cmd = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile', '--console',
           '--name', a.name,
           *(['--collect-all', 'winpty'] if os.name == 'nt' else []),  # terminal integrada (ConPTY, pywinpty)
           '--paths', str(HERE.parent / 'iap_kbm_core'),  # paquete iap-kbm-core (fuente común)
           '--add-data', str(HERE / 'index.html') + sep + '.',   # páginas del visor (rutas absolutas: el spec vive en build/)
           '--add-data', str(HERE / 'kb.html') + sep + '.',
           '--distpath', str(HERE / 'dist'), '--workpath', str(HERE / 'build'), '--specpath', str(HERE / 'build'),
           str(HERE / 'server.py')]
    proc = subprocess.run(cmd, cwd=str(HERE))
    if proc.returncode != 0: sys.exit(proc.returncode)
    exe = HERE / 'dist' / (a.name + ('.exe' if os.name == 'nt' else ''))
    print('Ejecutable:', exe, '(%.1f MB)' % (exe.stat().st_size / 1e6) if exe.exists() else '(no generado)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
