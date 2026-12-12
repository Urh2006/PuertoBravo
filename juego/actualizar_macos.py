"""Actualización del clon con la revisión de Git que autoriza el manifiesto firmado."""
import os
import re
import subprocess
import sys

from . import rutas
from .i18n import tr

ORIGEN = "https://github.com/hxebolax/PuertoBravo.git"


def _git(*argumentos):
    entorno = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["/usr/bin/git", *argumentos], cwd=rutas.base(), env=entorno, check=True, timeout=180,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()


def _limpio():
    # Nunca combinar cambios locales, tocar ramas de desarrollo ni sustituir opciones o mods modificados.
    return _git("branch", "--show-current") == "main" and not _git("status", "--porcelain", "--untracked-files=normal")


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
