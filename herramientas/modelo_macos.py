"""Recupera solo el modelo Phonon de la distribución oficial. Licencia en data/phonon/LICENCIA.txt."""
import hashlib
import io
import os
from pathlib import Path
import tempfile
import urllib.request
import zipfile

MODELO = Path(__file__).resolve().parents[1] / "data/phonon/model.q8.gguf"
URL = "https://github.com/hxebolax/PuertoBravo/releases/download/v1.8.6/PuertoBravo_v1.8.6.zip"
SHA256 = "f5b769a942dab2a36c174522241e232d1421e6c9b0cb805d11094f5d9c888286"


class ArchivoRemoto(io.RawIOBase):
    """Lectura por rangos para que zipfile consulte el índice sin descargar el juego para Windows."""
    def __init__(self):
        with urllib.request.urlopen(urllib.request.Request(URL, method="HEAD"), timeout=60) as respuesta:
            self.url = respuesta.url
            self.tamano = int(respuesta.headers["Content-Length"])
        self.pos = 0
        self.inicio = -1
        self.bloque = b""

    def seekable(self):
        return True

    def seek(self, offset, whence=0):
        self.pos = (0, self.pos, self.tamano)[whence] + offset
        return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        if self.pos >= self.tamano or not n:
            return b""
        fin = self.tamano if n < 0 else min(self.tamano, self.pos + n)
        if self.inicio < 0 or self.pos < self.inicio or fin > self.inicio + len(self.bloque):
            self.inicio = max(0, self.tamano - 4_000_000) if self.pos >= self.tamano - 4_000_000 else self.pos
            hasta = min(self.tamano, max(fin, self.inicio + 4_000_000))
            peticion = urllib.request.Request(self.url, headers={"Range": f"bytes={self.inicio}-{hasta - 1}"})
            with urllib.request.urlopen(peticion, timeout=90) as respuesta:
                if respuesta.status != 206:
                    raise OSError("El servidor no permite la descarga parcial.")
                self.bloque = respuesta.read(hasta - self.inicio)
        datos = self.bloque[self.pos - self.inicio:fin - self.inicio]
        self.pos += len(datos)
        return datos


def instalar():
    if MODELO.exists():
        return
    firma = hashlib.sha256()
    with tempfile.NamedTemporaryFile(dir=MODELO.parent, delete_on_close=False) as salida:
        with zipfile.ZipFile(ArchivoRemoto()) as archivo, archivo.open("data/phonon/model.q8.gguf") as entrada:
            while bloque := entrada.read(1024 * 1024):
                firma.update(bloque)
                salida.write(bloque)
        if firma.hexdigest() != SHA256:
            raise ValueError("El modelo de voz no coincide con el original.")
        salida.close()
        os.link(salida.name, MODELO)


if __name__ == "__main__":
    instalar()
