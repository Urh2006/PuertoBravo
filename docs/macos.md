# Puerto Bravo en macOS

Adaptación para macOS y VoiceOver de [Puerto Bravo: Ley del Asfalto](https://github.com/hxebolax/PuertoBravo).
El juego, sus datos y las traducciones son los del proyecto original. Se mantienen los créditos de [LICENSE](../LICENSE)
y [LICENCIAS.md](../LICENCIAS.md) y el uso no comercial. Se conserva la [licencia del modelo de Gradium](../data/phonon/LICENCIA.txt).

## Descargar la aplicación

[Descargas de Mac](https://github.com/Urh2006/PuertoBravo/releases/latest). Elige arm64 para un Mac con chip de Apple
o x86_64 para Intel. Descomprime el ZIP y mueve Puerto Bravo.app a una carpeta donde puedas escribir, por ejemplo
Aplicaciones de tu usuario. La distribución es comunitaria, sin firma Developer ID ni notarización de Apple.
Si macOS bloquea la apertura, comprueba el origen y la suma SHA-256 antes de decidir si confías en la aplicación.
Para actualizar, conserva la aplicación anterior hasta transferir y comprobar tus partidas y ajustes como se indica abajo.
Las versiones de este repositorio se instalan de forma manual. No instales la actualización de Windows sobre la de Mac.

## English

[Download the Mac release](https://github.com/Urh2006/PuertoBravo/releases/latest). Choose arm64 for Apple Silicon
or x86_64 for Intel. Unzip and move Puerto Bravo.app to a writable folder such as your user Applications folder.
This community build has no Developer ID signature or Apple notarization. Verify its source and SHA-256 before opening.
Turn off VoiceOver arrow-key Quick Nav. Use Enter to choose, Escape to go back and F1 for help. In text fields F2 opens a
native editor. Press Command Q to quit. Hold either Shift with arrows to run. The optional single tap toggles running.

To update, quit the game, keep the old app and use Finder’s Show Package Contents. Copy your partidas and config folders
from Contents/Resources/PuertoBravo/data in the old app to the same location in the new one. Keep your personal mods,
music and components too. Test the save before removing the old app. The editor and server are in Contents/Helpers.
Use Mac releases for updates. The Windows ZIP is for Windows only.

## Instalación desde el código

En el clon existente, con Homebrew instalado, ejecuta `./preparar_macos.command`. Instala Python 3.14 y OpenAL Soft si
faltan, las dependencias en .venv y el modelo Phonon del juego. Comprueba la huella SHA-256 del modelo. Los lanzadores
de Finder usan ese mismo clon. Si lo mueves, vuelve a ejecutar el comando. Se ha probado en Apple Silicon. Para Intel se
seleccionan los paquetes x86-64, a falta de una prueba en un Mac Intel.

- **Puerto Bravo.app** abre el juego. También se puede ejecutar `.venv/bin/python main.py`.
- **Puerto Bravo Editor.app** abre el editor de mods.
- **Puerto Bravo Server.app** abre el panel del servidor. Para la consola usa `.venv/bin/python servidor_main.py`.

No borres la carpeta del juego. Las partidas se guardan en data/partidas, los ajustes en data/config y la música
personal en data/radio/mi_musica. Los componentes opcionales se instalan en el menú del juego. El modelo local
de conversación es opcional, ocupa bastante más que el generador de voces y solo se descarga si lo eliges.

## Aplicación independiente para uso local

Tras preparar el entorno, elige una ruta que no exista y en la que puedas escribir. Por ejemplo, ejecuta
`.venv/bin/python herramientas/aplicacion_macos.py "/Applications/Puerto Bravo.app"`. Se incluye un Python
independiente para la arquitectura del equipo, OpenAL Soft, los paquetes, el modelo de voz y los archivos del juego
versionados en Git. No se incluyen tus partidas ni tus ajustes. Es una instalación local sin firma de distribución.

En Finder, usa «Mostrar contenido del paquete». Las aplicaciones del editor y del servidor están en
`Contents/Helpers`. Los datos están en `Contents/Resources/PuertoBravo/data`. Para conservar partidas y ajustes,
cierra el juego y las herramientas, y copia las carpetas `partidas` y `config` de la instalación anterior a ese
directorio. Conserva también tus mods, música y componentes personales. Comprueba los datos antes de sustituir o
borrar una aplicación. La actualización por Git descrita más abajo solo se aplica al clon.

## VoiceOver y teclado

Activa VoiceOver antes de abrir el juego con Comando F5. Con la navegación rápida con flechas desactivada, usa arriba
y abajo para recorrer las opciones, izquierda y derecha para cambiar valores, Intro para elegir y Escape para volver.
Si el Mac usa las teclas de función para brillo y volumen, añade Fn. F1 explica la opción actual. Re Pág y Av Pág
(Fn arriba y Fn abajo) repasan el historial. En los cuadros de texto, F2 abre un campo nativo que admite dictado,
métodos de entrada y Comando V. Comando Q sale del juego.

Para correr a pie, mantén pulsadas las flechas y cualquiera de las dos teclas Mayúsculas, en cualquier orden.
Con la opción de correr con una pulsación, pulsa y suelta Mayúsculas sola para alternar entre andar y correr.

Con el lector activado, macOS recibe anuncios de accesibilidad y expone la última frase como texto accesible. Los
diálogos grabados mantienen el subtítulo sin volver a leerlo. El ritmo de lectura y la presentación en la línea braille
dependen de VoiceOver. Si lo apagas, el juego usa la voz del sistema. En Opciones puedes forzar esa voz y regular su
velocidad, tono y volumen. Para comprobar izquierda, derecha y profundidad, usa el asistente inicial con auriculares.

## Actualización

Los componentes mantienen el mecanismo de descarga y verificación del juego. El ZIP de Windows no sirve para macOS.
En Opciones, Actualizaciones se consulta la última edición estable de este repositorio, también al arrancar si lo activas.
La etiqueta debe ser macOS-v seguida de la versión del juego. Se descarga el ZIP del procesador en data/actualizacion,
se verifica su tamaño y SHA-256 con los datos de GitHub y se abre la carpeta en Finder. La instalación es manual.
No reemplaces la aplicación anterior sin guardar tus datos. La selección de fuente solo afecta a los componentes.

In Options, Updates, the Mac build checks this fork for stable releases and verifies the size and SHA-256 of the ZIP
for your processor. Finder opens the download folder. Follow the manual installation instructions above.

## Pruebas

Con pytest instalado en el mismo entorno, ejecuta `.venv/bin/python -m pytest pruebas/test_macos.py`. Las pruebas de
claves usan un almacén en memoria. Para comprobar el dispositivo físico hay que jugar con VoiceOver y su línea braille,
conectar y desconectar los auriculares y probar los botones y la vibración del mando. Las pruebas sin ventana no
verifican el orden audible ni la interrupción de frases en cada versión de VoiceOver.
