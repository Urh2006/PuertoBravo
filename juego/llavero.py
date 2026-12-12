"""Clave de cifrado por cuenta de macOS. El archivo del juego solo contiene datos autenticados."""
from functools import lru_cache

SERVICIO = "PuertoBravo"
CUENTA = "claves-ia"


@lru_cache(maxsize=1)
def _almacen():
    from keyring.backends.macOS import Keyring
    return Keyring()


def _cifrador(crear):
    from cryptography.fernet import Fernet
    from keyring.errors import KeyringError
    try:
        almacen = _almacen()
        clave = almacen.get_password(SERVICIO, CUENTA)
        if clave is None and crear:
            clave = Fernet.generate_key().decode("ascii")
            almacen.set_password(SERVICIO, CUENTA, clave)
        if not clave:
            raise OSError("No se encontró la clave en el llavero")
        return Fernet(clave.encode("ascii"))
    except (KeyringError, ValueError) as error:
        raise OSError("No se pudo acceder al llavero") from error


def proteger(datos):
    return _cifrador(True).encrypt(datos)


def desproteger(datos):
    from cryptography.fernet import InvalidToken
    try:
        return _cifrador(False).decrypt(datos)
    except InvalidToken as error:
        raise OSError("No se pudo descifrar el archivo") from error
