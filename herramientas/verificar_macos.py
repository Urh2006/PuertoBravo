"""Comprueba el paquete distribuible sin abrir una partida ni modificar los archivos del jugador."""
from pathlib import Path
import os
import plistlib
import subprocess
import sys
import tempfile


def verificar(app):
    contenido = app / "Contents"
    recursos = contenido / "Resources"
    juego = recursos / "PuertoBravo"
    for nombre in ("partidas", "config", "logs", "voces_generadas"):
        assert not (juego / "data" / nombre).exists(), nombre
    assert not (recursos / "pb_sync.py").exists()
    assert (juego / "data/phonon/model.q8.gguf").is_file()
    for ruta in app.rglob("*"):
        if ruta.is_symlink():
            assert ruta.exists() and ruta.resolve().is_relative_to(app)
    programas = [app, *list((contenido / "Helpers").glob("*.app"))]
    assert len(programas) == 3
    for programa in programas:
        carpeta = programa / "Contents"
        datos = plistlib.loads((carpeta / "Info.plist").read_bytes())
        assert os.access(carpeta / "MacOS" / datos["CFBundleExecutable"], os.X_OK)
    with tempfile.TemporaryDirectory() as vacio:
        entorno = dict(os.environ, PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", HOME=vacio)
        entorno.pop("PYTHONPATH", None)
        subprocess.run([contenido / "MacOS/PuertoBravo", "--probar-motor-voz"], check=True, env=entorno, cwd=vacio, timeout=90)
        subprocess.run([recursos / "python/bin/python3.14", "-B", "-c", """
from pathlib import Path
import ctypes, sys, platform
import AppKit, AVFoundation, wx, pygame, sounddevice, soundfile, ptts, numpy, psutil
from cryptography.fernet import Fernet
from juego import audio_al, voz_macos
from editor.ventana import VentanaEditor
from panel_servidor.ventana import VentanaPanel
ruta = Path(audio_al.ruta_dll()).resolve()
assert ruta == Path.cwd().parent / "libopenal.dylib"
ctypes.CDLL(str(ruta))
assert Path(sys.executable).resolve().is_relative_to(Path.cwd().parent)
print(platform.machine(), ruta.name, "correcto")
"""], cwd=juego, check=True, env=entorno, timeout=90)


if __name__ == "__main__":
    verificar(Path(sys.argv[1]).resolve())
