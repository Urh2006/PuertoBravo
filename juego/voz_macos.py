"""Anuncios de VoiceOver y voz del sistema para el juego y las herramientas wx."""
import re

from . import i18n, registro


# Solo las opciones negativas y la hora del teléfono y del portátil. El texto y el braille no cambian.
_NEGATIVA = re.compile(r"(:[ \t]+)no(?=$|[.,;!?](?:\s|$))", re.IGNORECASE)
_RELOJ = re.compile(r"(\b(?:Phone|Laptop)\. )([01]?\d|2[0-3])(?:[ :]([0-5][0-9])\b|(?= o'clock\b))")


def _hora_inglesa(m):
    from Foundation import NSLocale, NSNumberFormatter, NSNumberFormatterSpellOutStyle
    formato = NSNumberFormatter.alloc().init()
    formato.setLocale_(NSLocale.localeWithLocaleIdentifier_("en_US"))
    formato.setNumberStyle_(NSNumberFormatterSpellOutStyle)
    texto = m[1] + str(formato.stringFromNumber_(int(m[2])))
    if m[3] is None:
        return texto
    minuto = int(m[3])
    if minuto == 0:
        return texto + " o'clock"
    return texto + (" oh " if minuto < 10 else " ") + str(formato.stringFromNumber_(minuto))


def _anuncio(texto):
    if i18n.actual() != "en":
        return texto
    # El homófono evita que VoiceOver expanda «no.» como una abreviatura delante de la posición del menú.
    return _RELOJ.sub(_hora_inglesa, _NEGATIVA.sub(r"\1know", texto))


def en_principal(accion):
    # También llegan mensajes del hilo del editor y de descargas en segundo plano.
    from Foundation import NSThread, NSOperationQueue
    if NSThread.isMainThread():
        accion()
    else:
        NSOperationQueue.mainQueue().addOperationWithBlock_(accion)


def ventana_juego():
    import AppKit as ak
    app = ak.NSApplication.sharedApplication()
    return next((v for v in app.windows() if v.isVisible() and v.className().startswith("SDL")), None)


def activar():
    import AppKit as ak
    app = ak.NSApplication.sharedApplication()
    ventana = ventana_juego()
    if ventana:
        app.activateIgnoringOtherApps_(True)
        ventana.makeKeyAndOrderFront_(None)


def anunciar(texto, interrumpir):
    import AppKit as ak
    app = ak.NSApplication.sharedApplication()
    prioridad = ak.NSAccessibilityPriorityHigh if interrumpir else ak.NSAccessibilityPriorityMedium
    ak.NSAccessibilityPostNotificationWithUserInfo(
        app.mainWindow() or app.keyWindow() or ventana_juego() or app, ak.NSAccessibilityAnnouncementRequestedNotification,
        {ak.NSAccessibilityAnnouncementKey: texto, ak.NSAccessibilityPriorityKey: prioridad})


def publicar(texto):
    """Expone también los subtítulos de diálogos grabados sin crear un segundo anuncio de voz."""
    import AppKit as ak
    ventana = ventana_juego()
    if ventana:
        vista = ventana.contentView()
        vista.setAccessibilityElement_(True)
        vista.setAccessibilityRole_(ak.NSAccessibilityStaticTextRole)
        vista.setAccessibilityValue_(texto)


class SalidaMac:
    def __init__(self, forzar=False):
        self.forzar = forzar
        self.motor = None
        self.velocidad = self.tono = 0
        self.volumen = 100
        self.ultimo_lector = False

    def lector(self):
        from AppKit import NSWorkspace
        return not self.forzar and NSWorkspace.sharedWorkspace().isVoiceOverEnabled()

    def set_rate(self, valor):
        self.velocidad = valor

    def set_pitch(self, valor):
        self.tono = valor

    def set_volume(self, valor):
        self.volumen = valor

    def _parar(self):
        if self.motor and self.motor.isSpeaking():
            self.motor.stopSpeakingAtBoundary_(0)

    def callar(self):
        def parar():
            self._parar()
            if self.ultimo_lector and self.lector():
                anunciar("\u200b", True)
        en_principal(parar)

    def hablando(self):
        if self.ultimo_lector:
            return None
        return bool(self.motor and self.motor.isSpeaking())

    def braille(self, texto):
        en_principal(lambda: publicar(texto))

    def speak(self, texto, interrupt=False):
        en_principal(lambda: self._decir(texto, interrupt))

    def _decir(self, texto, interrumpir):
        if self.lector():
            try:
                self._parar()
                anunciar(_anuncio(texto), interrumpir)
                self.ultimo_lector = True
                return
            except Exception:
                registro.excepcion("voz", "No se pudo anunciar el mensaje a VoiceOver")
        self.ultimo_lector = False
        import AVFoundation as av
        if self.motor is None:
            self.motor = av.AVSpeechSynthesizer.alloc().init()
        if interrumpir:
            self._parar()
        frase = av.AVSpeechUtterance.speechUtteranceWithString_(texto)
        voz = av.AVSpeechSynthesisVoice.voiceWithLanguage_(i18n.actual())
        if voz:
            frase.setVoice_(voz)
        frase.setRate_(av.AVSpeechUtteranceDefaultSpeechRate + self.velocidad * 0.035)
        frase.setPitchMultiplier_(2 ** (self.tono / 10))
        frase.setVolume_(self.volumen / 100)
        self.motor.speakUtterance_(frase)
