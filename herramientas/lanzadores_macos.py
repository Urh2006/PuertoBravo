"""Aplicaciones pequeñas de Finder. Todas usan el mismo código, entorno y carpeta de datos."""
from pathlib import Path
import plistlib
import shlex
import sys

RAIZ = Path(__file__).resolve().parents[1]
PROGRAMAS = (("Puerto Bravo", "main"), ("Puerto Bravo Editor", "editor_mods"), ("Puerto Bravo Server", "servidor_panel"))


def crear(destino):
    for nombre, modulo in PROGRAMAS:
        contenido = destino / (nombre + ".app") / "Contents"
        ejecutable = contenido / "MacOS" / "PuertoBravo"
        ejecutable.parent.mkdir(parents=True, exist_ok=True)
        identificador = "org.puertobravo." + modulo.replace("_", "-")
        datos = {"CFBundleName": nombre, "CFBundleDisplayName": nombre, "CFBundleIdentifier": identificador,
                 "CFBundlePackageType": "APPL", "CFBundleExecutable": ejecutable.name, "CFBundleVersion": "1",
                 "NSHighResolutionCapable": True, "NSPrincipalClass": "NSApplication"}
        (contenido / "Info.plist").write_bytes(plistlib.dumps(datos))
        ejecutable.write_text(f"""#!/bin/sh
set -eu
cd {shlex.quote(str(RAIZ))}
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python {modulo}.py "$@"
""", encoding="utf-8")
        ejecutable.chmod(0o755)


if __name__ == "__main__":
    crear(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else RAIZ)
