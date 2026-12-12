"""Programa local nativo de llama.cpp y vínculo de su proceso con el juego."""
import os
import platform
import subprocess
import sys


def programa():
    # Mismo lanzamiento que el de Windows. Tamaño y SHA-256 publicados por ggml-org.
    if platform.machine() == "arm64":
        cpu, tamano, firma = "arm64", 16923124, "ef4758c83e3075f7aa4dd159c6d154712c89c6e009386910e8bc8c4e7e35558c"
    else:
        cpu, tamano, firma = "x64", 12669804, "2aaf514be8f996248dfa63d1d3ac854bbca16fe0eed29315cbc4d2a244b6654d"
    return {"url": f"https://github.com/ggml-org/llama.cpp/releases/download/b12383/llama-b12383-bin-macos-{cpu}.tar.gz",
            "tamano": tamano, "sha256": firma}


def vigilar(padre, hijo):
    """El núcleo avisa cuando termina cualquiera de los dos, incluso al forzar la salida del juego."""
    import select
    import signal
    from contextlib import closing
    with closing(select.kqueue()) as cola:
        eventos = [select.kevent(pid, filter=select.KQ_FILTER_PROC, flags=select.KQ_EV_ADD | select.KQ_EV_ONESHOT,
                                 fflags=select.KQ_NOTE_EXIT) for pid in (padre, hijo)]
        cola.control(eventos, 0)
        print("OK", flush=True)
        salida = cola.control(None, 2)
        if any(e.ident == hijo for e in salida):
            return
        try:
            os.kill(hijo, signal.SIGTERM)
            if not cola.control(None, 1, 3):
                os.kill(hijo, signal.SIGKILL)
        except ProcessLookupError:
            pass


def atar(proceso):
    try:
        # El vigilante desaparece también al cerrar o cambiar de modelo.
        vigilante = subprocess.Popen([sys.executable, "-I", __file__, str(os.getpid()), str(proceso.pid)],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        with vigilante.stdout as salida:
            return salida.readline().strip() == b"OK"
    except OSError:
        return False


if __name__ == "__main__":
    vigilar(int(sys.argv[1]), int(sys.argv[2]))
