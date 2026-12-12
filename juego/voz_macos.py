"""Anuncios de VoiceOver y voz del sistema para el juego y las herramientas wx."""
from . import i18n, registro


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
                anunciar(texto, interrumpir)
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
