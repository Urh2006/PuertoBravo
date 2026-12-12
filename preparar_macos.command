#!/bin/zsh
# Ejecutar una vez en el clon del juego. No crea una segunda copia de los datos.
set -eu
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v brew >/dev/null; then
    echo "Se necesita Homebrew (https://brew.sh)."
    exit 1
fi
if ! command -v python3.14 >/dev/null; then
    brew install python@3.14
fi
if ! brew list --versions openal-soft >/dev/null; then
    brew install openal-soft
fi
if [[ ! -x .venv/bin/python ]]; then
    python3.14 -m venv .venv
fi
.venv/bin/python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: -r requirements-macos.txt
.venv/bin/python -B herramientas/modelo_macos.py
.venv/bin/python -B herramientas/lanzadores_macos.py "$@"
echo "Ya se pueden abrir Puerto Bravo, Puerto Bravo Editor y Puerto Bravo Server."
