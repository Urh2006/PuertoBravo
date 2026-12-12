"""Consulta en vivo las salidas de Core Audio sin reiniciar PortAudio ni interrumpir la mezcla."""
import ctypes as c
from functools import lru_cache


class Direccion(c.Structure):
    _fields_ = [("selector", c.c_uint32), ("ambito", c.c_uint32), ("elemento", c.c_uint32)]


@lru_cache(maxsize=1)
def _bibliotecas():
    audio = c.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
    cf = c.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    comunes = [c.c_uint32, c.POINTER(Direccion), c.c_uint32, c.c_void_p, c.POINTER(c.c_uint32)]
    audio.AudioObjectGetPropertyDataSize.argtypes = comunes
    audio.AudioObjectGetPropertyData.argtypes = comunes + [c.c_void_p]
    cf.CFStringGetCString.argtypes = [c.c_void_p, c.c_char_p, c.c_long, c.c_uint32]
    cf.CFStringGetCString.restype = c.c_bool
    cf.CFRelease.argtypes = [c.c_void_p]
    cf.CFRelease.restype = None
    return audio, cf


def _leer(objeto, selector, ambito=b"glob", tipo=c.c_uint32):
    audio, _ = _bibliotecas()
    direccion = Direccion(int.from_bytes(selector, "big"), int.from_bytes(ambito, "big"), 0)
    tamano = c.c_uint32()
    args = (objeto, c.byref(direccion), 0, None, c.byref(tamano))
    if audio.AudioObjectGetPropertyDataSize(*args) or not tamano.value or tamano.value % c.sizeof(tipo):
        return []
    datos = (tipo * (tamano.value // c.sizeof(tipo)))()
    if audio.AudioObjectGetPropertyData(*args, datos):
        return []
    return datos[:tamano.value // c.sizeof(tipo)]


def _nombre(dispositivo):
    _, cf = _bibliotecas()
    nombres = _leer(dispositivo, b"lnam", tipo=c.c_void_p)
    if nombres and nombres[0]:
        try:
            texto = c.create_string_buffer(4096)
            if cf.CFStringGetCString(nombres[0], texto, len(texto), 0x08000100):
                return texto.value.decode("utf-8").strip()
        finally:
            cf.CFRelease(nombres[0])
    return ""


def disponibles():
    return [nombre for d in _leer(1, b"dev#") if _leer(d, b"stm#", b"outp") and (nombre := _nombre(d))]


def por_defecto():
    ids = _leer(1, b"dOut")
    return _nombre(ids[0]) if ids and ids[0] else ""
