"""Contratos del puerto con VoiceOver, Core Audio, el llavero y Finder."""
import os
import plistlib
import sys
import types

import pytest

from juego import audio, dpapi, ia_macos, lector, voz_macos, voz, rutas, vozgen
from herramientas import aplicacion_macos, lanzadores_macos

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="integración de macOS")


def test_lector_y_braille_sin_duplicar_una_frase_grabada(monkeypatch):
    anuncios, linea = [], []
    monkeypatch.setattr(voz_macos.SalidaMac, "lector", lambda self: True)
    monkeypatch.setattr(voz_macos, "anunciar", lambda t, i: anuncios.append((t, i)))
    monkeypatch.setattr(voz_macos, "publicar", linea.append)
    v = voz.Voz()
    assert isinstance(lector.crear_salida(), voz_macos.SalidaMac)
    v.decir("Opciones", True, guardar=False)
    assert v.texto_actual == "Opciones" and not v.historial
    v.decir("Puerto")
    v.mostrar("Diálogo")
    assert anuncios[:2] == [("Opciones", True), ("Puerto", False)]
    assert all(t != "Diálogo" for t, _ in anuncios)
    assert linea == ["Opciones", "Puerto", "Diálogo"]
    assert v.ultimo() == "Diálogo" and v.hablando() is None


@pytest.mark.parametrize(("texto", "hablado"), [
    ("Auto pilot: no. 2 of 8", "Auto pilot: know. 2 of 8"),
    ("Auto pilot: No", "Auto pilot: know"),
    ("Auto pilot: yes", "Auto pilot: yes"),
    ("No. No news: no messages.", "No. No news: no messages."),
    ("Phone. 12 33 in the morning. 15 euros", "Phone. twelve thirty-three in the morning. 15 euros"),
    ("Phone. 12:33. 15 euros", "Phone. twelve thirty-three. 15 euros"),
    ("Phone. 1 04 at night.", "Phone. one oh four at night."),
    ("Laptop. 10 o'clock in the morning.", "Laptop. ten o'clock in the morning."),
    ("Code 12 33. 127.0.0.1:1233", "Code 12 33. 127.0.0.1:1233"),
])
def test_pronunciacion_inglesa_solo_en_anuncios(monkeypatch, texto, hablado):
    anuncios, linea = [], []
    monkeypatch.setattr(voz_macos.i18n, "actual", lambda: "en")
    monkeypatch.setattr(voz_macos.SalidaMac, "lector", lambda self: True)
    monkeypatch.setattr(voz_macos, "anunciar", lambda t, i: anuncios.append(t))
    monkeypatch.setattr(voz_macos, "publicar", linea.append)
    s = voz_macos.SalidaMac()
    s.speak(texto)
    s.braille(texto)
    assert anuncios == [hablado]
    assert linea == [texto]
    monkeypatch.setattr(voz_macos.i18n, "actual", lambda: "es")
    s.speak(texto)
    assert anuncios[-1] == texto


def test_voz_del_sistema_ajustes_y_vuelta_a_voiceover(monkeypatch):
    import AVFoundation as av
    lector_activo = [False]
    frases, avisos = [], []
    monkeypatch.setattr(voz_macos.SalidaMac, "lector", lambda self: lector_activo[0] and not self.forzar)
    monkeypatch.setattr(voz_macos, "anunciar", lambda t, i: avisos.append(t))
    monkeypatch.setattr(voz_macos, "publicar", lambda t: None)
    v = voz.Voz()
    motor = types.SimpleNamespace(isSpeaking=lambda: bool(frases), speakUtterance_=frases.append,
                                  stopSpeakingAtBoundary_=lambda n: frases.clear())
    v.salida.motor = motor
    v.ajustar_sapi(5, -10, 70)
    v.decir("Hola")
    assert v.hablando() and frases[0].rate() > av.AVSpeechUtteranceDefaultSpeechRate
    assert frases[0].pitchMultiplier() == 0.5 and frases[0].volume() == pytest.approx(0.7)
    lector_activo[0] = True
    v.decir("Adiós")
    assert avisos == ["Adiós"] and not frases and not v.sapi


def test_proteccion_del_archivo_de_claves():
    original = b"solo para la prueba"
    protegido = dpapi.proteger(original)
    assert original not in protegido and dpapi.desproteger(protegido) == original
    with pytest.raises(OSError):
        dpapi.desproteger(protegido[:-8])


def test_salida_elegida_y_reserva():
    sd = types.SimpleNamespace(query_hostapis=lambda: [{"name": "Core Audio", "devices": [0, 1, 2], "default_output_device": 1}],
                               query_devices=lambda d: {"name": ["Micro", "Mac", "USB"][d], "max_output_channels": 2 if d else 0})
    assert audio.Mezclador._dispositivo(sd) == 1
    assert audio.Mezclador._dispositivo(sd, "USB") == 2
    assert audio.Mezclador._dispositivo(sd, "Micro") is None
    assert audio._ajustes_salida(sd) is None


def test_arquitecturas(monkeypatch):
    monkeypatch.setattr(ia_macos.platform, "machine", lambda: "arm64")
    assert ia_macos.programa()["url"].endswith("-arm64.tar.gz")
    assert set(vozgen.capacidades().values()) == {None}
    monkeypatch.setattr(ia_macos.platform, "machine", lambda: "x86_64")
    assert ia_macos.programa()["url"].endswith("-x64.tar.gz")


def test_lanzadores_y_finder(tmp_path, monkeypatch):
    lanzadores_macos.crear(tmp_path)
    assert len(list(tmp_path.glob("*.app"))) == 3
    for app in tmp_path.glob("*.app"):
        contenido = app / "Contents"
        datos = plistlib.loads((contenido / "Info.plist").read_bytes())
        assert os.access(contenido / "MacOS" / datos["CFBundleExecutable"], os.X_OK)
    abierto = []
    monkeypatch.delattr(os, "startfile")
    monkeypatch.setattr(rutas.subprocess, "run", lambda args: abierto.append(args) or types.SimpleNamespace(returncode=0))
    rutas.abrir("Mi música")
    assert abierto == [["/usr/bin/open", "--", "Mi música"]]


def test_aplicacion_independiente(tmp_path, monkeypatch):
    app = tmp_path / "Puerto Bravo.app"
    monkeypatch.setattr(aplicacion_macos, "RAIZ", tmp_path)
    monkeypatch.setattr(aplicacion_macos, "entorno", lambda recursos: None)
    monkeypatch.setattr(aplicacion_macos.subprocess, "check_output", lambda *a, **k: b"main.py\0")
    (tmp_path / "main.py").touch()
    (tmp_path / "data/phonon").mkdir(parents=True)
    (tmp_path / "data/phonon/model.q8.gguf").touch()
    (tmp_path / "data/partidas").mkdir()
    aplicacion_macos.instalar(app)
    juego = app / "Contents/Resources/PuertoBravo"
    assert (juego / "main.py").is_file() and not (juego / "data/partidas").exists()
    for paquete in [app, *app.glob("Contents/Helpers/*.app")]:
        ejecutable = paquete / "Contents/MacOS/PuertoBravo"
        assert os.access(ejecutable, os.X_OK) and str(tmp_path) not in ejecutable.read_text()
    with pytest.raises(FileExistsError):
        aplicacion_macos.instalar(app)


def test_actualizacion_solo_con_revision_firmada_y_sin_cambios(monkeypatch, tmp_path):
    from juego import actualizar_macos as mac
    llamadas = []
    estado = {"branch": "macos-voiceover", "status": "", "rev-parse": "a" * 40}

    def git(*args):
        llamadas.append(args)
        return estado.get(args[0], "")

    monkeypatch.setattr(mac, "_git", git)
    monkeypatch.setattr(rutas, "base", lambda: str(tmp_path))
    with pytest.raises(ValueError):
        mac.preparar("b" * 40)
    (tmp_path / ".git").mkdir()
    for invalida in ("", "main", "--all", "a" * 39, "x" * 40):
        with pytest.raises(ValueError):
            mac.preparar(invalida)
    assert not llamadas
    estado["branch"] = "desarrollo"
    with pytest.raises(ValueError):
        mac.preparar("b" * 40)
    estado["branch"] = "macos-voiceover"
    preparada = mac.preparar("b" * 40)
    assert ("merge-base", "--is-ancestor", *preparada) in llamadas
    estado["status"] = " M main.py"
    assert not mac.instalar(*preparada)
    assert all(orden[0] != "merge" for orden in llamadas)
    estado["status"] = ""
    assert mac.instalar(*preparada)
    assert llamadas[-1] == ("merge", "--ff-only", "--no-overwrite-ignore", "b" * 40)


@pytest.mark.parametrize("cpu", ["arm64", "x86_64"])
def test_edicion_mac(monkeypatch, cpu):
    import io
    import json
    from juego import actualizar_macos as mac
    monkeypatch.setattr(mac.platform, "machine", lambda: cpu)
    archivo = f"PuertoBravo-macOS-{cpu}.zip"
    paquete = dict(name=archivo, state="uploaded", size=100, digest="sha256:" + "a" * 64)
    edicion = dict(tag_name="macOS-v2.0.0", draft=False, prerelease=False, assets=[paquete])

    def abrir(url):
        assert url == "https://api.github.com/repos/Urh2006/PuertoBravo/releases/latest"
        return io.BytesIO(json.dumps(edicion).encode())

    info = mac.comprobar(abrir, "1.0")
    assert info.urls == ["https://github.com/Urh2006/PuertoBravo/releases/download/macOS-v2.0.0/" + archivo]
    assert mac.comprobar(abrir, "2.0.0") is None
    edicion["prerelease"] = True
    assert mac.comprobar(abrir, "1.0") is None
    edicion["prerelease"] = False
    paquete["name"] = "PuertoBravo.exe"
    with pytest.raises(mac.A.ErrorRed):
        mac.comprobar(abrir, "1.0")


def test_avisos_por_turnos_con_voiceover(monkeypatch):
    anuncios, linea = [], []
    monkeypatch.setattr(voz_macos.SalidaMac, "lector", lambda self: True)
    monkeypatch.setattr(voz_macos, "anunciar", lambda t, i: anuncios.append(t))
    monkeypatch.setattr(voz_macos, "publicar", linea.append)
    v = voz.Voz()
    v.cfg = {"voz_prioridad": "si", "distancias": "metros", "voz_canal_gps": "windows"}
    v.turnos.estado = lambda: "prisa"
    v.turnos.reloj = lambda: 10.0
    v.decir("Gira", canal="gps", guardar=False)
    v.decir("Puerto", guardar=False)
    assert v.texto_actual == "Gira" and linea == anuncios == ["Gira"]
    v.turnos.reloj = lambda: 20.0
    v.paso()
    assert v.texto_actual == "Puerto" and linea == anuncios == ["Gira", "Puerto"]
    assert not v.canales


def test_seleccionar_informe_en_finder(monkeypatch, tmp_path):
    from juego import informe_fallo
    llamadas = []
    def ejecutar(args):
        llamadas.append(args)
        return types.SimpleNamespace(returncode=0)
    monkeypatch.setattr(informe_fallo.subprocess, "run", ejecutar)
    ruta = tmp_path / "informe de fallo.zip"
    assert informe_fallo.mostrar_en_carpeta(ruta)
    assert llamadas == [["/usr/bin/open", "-R", str(ruta)]]


def test_carpeta_de_partidas_exportadas(monkeypatch, tmp_path):
    from juego import menus_partidas
    abiertas = []
    app = types.SimpleNamespace(cfg={}, decir=lambda *args: None)
    destino = tmp_path / "Partidas exportadas"
    monkeypatch.setattr(menus_partidas.PE, "carpeta", lambda cfg: str(destino))
    monkeypatch.setattr(rutas, "abrir", abiertas.append)
    menus_partidas.abrir_carpeta(app)
    assert destino.is_dir() and abiertas == [str(destino)]
