"""Empaqueta el juego y las herramientas para Finder sin depender del clon ni del Python de Homebrew."""
import hashlib
import os
from pathlib import Path
import platform
import plistlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

RAIZ = Path(__file__).resolve().parents[1]
FIRMAS = {"arm64": ("aarch64", "fc033ff8bcac2d58601590d86883d681631f3482132c143672e7fc3179954c47"),
          "x86_64": ("x86_64", "5b311f2a30a753001da0a43c004c54e11045fc94784a92cc2eb71c4b432d4ee7")}


def entorno(recursos):
    cpu, firma = FIRMAS[platform.machine()]
    url = ("https://github.com/astral-sh/python-build-standalone/releases/download/20261211/"
           f"cpython-3.14.11%2B20261211-{cpu}-apple-darwin-install_only_stripped.tar.gz")
    with tempfile.TemporaryFile(dir=recursos) as archivo:
        with urllib.request.urlopen(url, timeout=90) as respuesta:
            shutil.copyfileobj(respuesta, archivo)
        archivo.seek(0)
        if hashlib.file_digest(archivo, "sha256").hexdigest() != firma:
            raise ValueError("Huella de Python incorrecta")
        archivo.seek(0)
        with tarfile.open(fileobj=archivo, mode="r:gz") as t:
            t.extractall(recursos, filter="data")
    python = recursos / "python"
    paquetes = python / "lib/python3.14/site-packages"
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", "--disable-pip-version-check", "--no-compile",
                    "--only-binary=:all:", "--target", str(paquetes), "-r", str(RAIZ / "requirements-macos.txt")], check=True)
    openal = Path(os.environ.get("OPENAL_MACOS") or subprocess.check_output(["brew", "--prefix", "openal-soft"], text=True).strip())
    for nombre in ("COPYING", "LICENSE-pffft"):
        shutil.copy2(openal / nombre, recursos / ("OpenAL-" + nombre))
    shutil.copy2(openal / "lib/libopenal.dylib", recursos / "libopenal.dylib")


def programa(app, nombre, modulo, auxiliar=False):
    contenido = app / "Contents"
    ejecutable = contenido / "MacOS/PuertoBravo"
    ejecutable.parent.mkdir(parents=True, exist_ok=True)
    meta = {"CFBundleName": nombre, "CFBundleDisplayName": nombre, "CFBundleIdentifier": "org.puertobravo." + modulo.replace("_", "-"),
            "CFBundlePackageType": "APPL", "CFBundleExecutable": ejecutable.name, "CFBundleVersion": "1", "NSHighResolutionCapable": True}
    (contenido / "Info.plist").write_bytes(plistlib.dumps(meta))
    subida = "../../../.." if auxiliar else ".."
    ejecutable.write_text(f'''#!/bin/sh
set -eu
cd "$(dirname "$0")/{subida}/Resources/PuertoBravo"
unset PYTHONHOME PYTHONPATH __PYVENV_LAUNCHER__
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
exec ../python/bin/python3.14 {modulo}.py "$@"
''', encoding="utf-8")
    ejecutable.chmod(0o755)


def instalar(app):
    app.mkdir(exist_ok=False)
    recursos = app / "Contents/Resources"
    recursos.mkdir(parents=True)
    entorno(recursos)
    juego = recursos / "PuertoBravo"
    # Lista cerrada de archivos versionados. Las partidas y claves privadas nunca se distribuyen.
    archivos = subprocess.check_output(["git", "ls-files", "-z", "--", "juego", "editor", "servidor", "panel_servidor",
                                        "data", "*.md", "*.txt", "LICENSE", ":(top)*.py"], cwd=RAIZ).decode().split("\0")
    for nombre in archivos + ["data/phonon/model.q8.gguf"]:
        if not nombre or ("/" in nombre and nombre.split("/")[0] not in ("juego", "editor", "servidor", "panel_servidor", "data")):
            continue
        destino = juego / nombre
        destino.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(RAIZ / nombre, destino)
    for nombre, modulo in (("Puerto Bravo Editor", "editor_mods"), ("Puerto Bravo Server", "servidor_panel")):
        programa(app / "Contents/Helpers" / (nombre + ".app"), nombre, modulo, True)
    programa(app, "Puerto Bravo", "main")


if __name__ == "__main__":
    instalar(Path(sys.argv[1]).resolve())
