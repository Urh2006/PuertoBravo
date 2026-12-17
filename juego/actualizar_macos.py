"""Ediciones estables de macOS y actualización del clon con revisión firmada."""
import json
import os
import platform
import re
import subprocess
import sys

from . import actualizador as A, rutas
from .i18n import tr

REPO = "Urh2006/PuertoBravo"
ORIGEN = f"https://github.com/{REPO}.git"
PAGINA = f"https://github.com/{REPO}/releases/latest"
API = f"https://api.github.com/repos/{REPO}/releases/latest"


def comprobar(abrir=None, actual=None):
    """Solo versiones estables del puerto. La URL del paquete se construye aquí."""
    try:
        with (abrir or A.abrir_red)(API) as respuesta:
            edicion = json.loads(respuesta.read(512 * 1024))
        etiqueta = edicion["tag_name"]
        if edicion["draft"] or edicion["prerelease"] or etiqueta == "macOS-2026.12.13":
            return None
        if not etiqueta.startswith("macOS-v") or not A.version_valida(etiqueta[7:]):
            raise ValueError
        version = etiqueta[7:]
        if not A.es_mas_nueva(version, actual or A.VERSION):
            return None
        cpu = platform.machine()
        if cpu not in ("arm64", "x86_64"):
            raise ValueError
        archivo = f"PuertoBravo-macOS-{cpu}.zip"
        paquete, = [a for a in edicion["assets"] if a["name"] == archivo and a["state"] == "uploaded"]
        suma = paquete["digest"]
        tamano = paquete["size"]
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", suma) or type(tamano) is not int or not 0 < tamano <= A.MAX_DESCARGA:
            raise ValueError
        url = f"https://github.com/{REPO}/releases/download/{etiqueta}/{archivo}"
        return A.Info(version, archivo, suma[7:], tamano, [url], str(edicion.get("body") or ""), "github")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        raise A.ErrorRed(tr("No se pudo comprobar si hay una versión nueva.")) from e


def _git(*argumentos):
    entorno = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["/usr/bin/git", *argumentos], cwd=rutas.base(), env=entorno, check=True, timeout=180,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()


def _limpio():
    # Nunca combinar cambios locales, tocar ramas de desarrollo ni sustituir opciones o mods modificados.
    return _git("branch", "--show-current") == "macos-voiceover" and not _git("status", "--porcelain", "--untracked-files=normal")


def preparar(revision):
    if not re.fullmatch("[0-9a-f]{40}", revision) or not os.path.exists(os.path.join(rutas.base(), ".git")):
        raise ValueError(tr("Esta versión no incluye una actualización firmada para macOS."))
    if not _limpio():
        raise ValueError(tr("La carpeta contiene cambios locales o una rama de desarrollo. No se ha modificado."))
    origen = _git("rev-parse", "HEAD")
    _git("fetch", "--no-tags", "--no-write-fetch-head", ORIGEN, revision)
    _git("merge-base", "--is-ancestor", origen, revision)
    _git("cat-file", "-e", revision + ":preparar_macos.command")
    if _git("diff", "--name-only", origen, revision, "--", "requirements-macos.txt"):
        raise ValueError(tr("Esta versión cambia las dependencias. Actualiza a mano y ejecuta preparar_macos.command."))
    return origen, revision


def instalar(origen, revision):
    """Solo al salir del bucle y cerrar los datos. Git rechaza un avance que pisaría archivos del jugador."""
    try:
        if not _limpio() or _git("rev-parse", "HEAD") != origen:
            return False
        _git("merge", "--ff-only", "--no-overwrite-ignore", revision)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def reiniciar(preparada):
    resultado = "--tras-actualizar" if instalar(*preparada) else "--actualizacion-fallida"
    os.execv(sys.executable, [sys.executable, os.path.join(rutas.base(), "main.py"), resultado])
