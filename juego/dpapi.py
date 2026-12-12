"""Protección de las claves de IA con DPAPI en Windows y el llavero del usuario en macOS."""
import ctypes
import sys

from . import llavero

_ENTROPIA = b"puerto-bravo|claves-ia"           # no es secreta: separa lo de este juego de lo de otros programas


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_char))]


def disponible():
    return sys.platform in ("win32", "darwin")


def _blob(datos):
    buf = ctypes.create_string_buffer(datos, len(datos))
    return _Blob(len(datos), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def _llamar(funcion, datos):
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    k32.LocalFree.argtypes = [ctypes.c_void_p]
    k32.LocalFree.restype = ctypes.c_void_p
    entrada, _b1 = _blob(datos)
    entropia, _b2 = _blob(_ENTROPIA)
    salida = _Blob()
    funcion.restype = wintypes.BOOL
    ok = funcion(ctypes.byref(entrada), None, ctypes.byref(entropia), None, None, 0x1, ctypes.byref(salida))  # 0x1: sin preguntar nada
    if not ok:
        raise OSError(ctypes.GetLastError(), "DPAPI")
    try:
        return ctypes.string_at(salida.pbData, salida.cbData)
    finally:
        k32.LocalFree(ctypes.cast(salida.pbData, ctypes.c_void_p))


def proteger(datos):
    """Bytes que solo podrá leer esta cuenta de Windows. OSError si no se puede."""
    if sys.platform == "darwin":
        return llavero.proteger(bytes(datos))
    if not disponible():
        raise OSError("DPAPI solo existe en Windows")
    return _llamar(ctypes.windll.crypt32.CryptProtectData, bytes(datos))


def desproteger(datos):
    """Lo que protegió proteger(). OSError si no se puede: otro usuario, otro equipo o un archivo dañado."""
    if sys.platform == "darwin":
        return llavero.desproteger(bytes(datos))
    if not disponible():
        raise OSError("DPAPI solo existe en Windows")
    return _llamar(ctypes.windll.crypt32.CryptUnprotectData, bytes(datos))
