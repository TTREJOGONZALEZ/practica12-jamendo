"""Toma capturas reales de pantalla del programa en Windows.

Ejecutar desde la raíz del proyecto: python herramientas/capturar_pantallas.py
Abre ventanas de consola (conhost) y las ventanas de matplotlib, las captura
con Pillow y guarda los PNG en capturas/. Requiere Windows y Pillow.
"""
import ctypes
import shutil
import subprocess
import tempfile
import time
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "capturas"
user32 = ctypes.windll.user32
ctypes.windll.shcore.SetProcessDpiAwareness(2)  # Coordenadas reales en pantallas escaladas.


def ventanas(fragmento):
    encontradas = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def revisar(hwnd, _):
        largo = user32.GetWindowTextLengthW(hwnd)
        if largo and user32.IsWindowVisible(hwnd):
            buf = ctypes.create_unicode_buffer(largo + 1)
            user32.GetWindowTextW(hwnd, buf, largo + 1)
            if fragmento in buf.value:
                encontradas.append((hwnd, buf.value))
        return True

    user32.EnumWindows(revisar, 0)
    return encontradas


def esperar(fragmento, cantidad=1, limite=40):
    fin = time.time() + limite
    while time.time() < fin:
        halladas = ventanas(fragmento)
        if len(halladas) >= cantidad:
            return halladas
        time.sleep(.5)
    raise SystemExit(f"No apareció la ventana '{fragmento}'.")


def al_frente(hwnd):
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.keybd_event(0x12, 0, 0, 0)  # Pulsar Alt permite cambiar la ventana activa.
    user32.SetForegroundWindow(hwnd)
    user32.keybd_event(0x12, 0, 2, 0)
    # Colocar arriba a la izquierda y por encima de las demás.
    user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001)  # HWND_TOPMOST, SWP_NOSIZE
    user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, 0x0001)  # HWND_NOTOPMOST


def capturar(hwnd, nombre):
    al_frente(hwnd)
    time.sleep(1.2)
    rect = wintypes.RECT()
    # DWMWA_EXTENDED_FRAME_BOUNDS: el borde visible, sin la sombra.
    ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rect), ctypes.sizeof(rect))
    imagen = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom), all_screens=True)
    imagen.save(SALIDA / nombre)
    print("Guardada", nombre)


def cerrar(hwnd):
    user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE


def consola(titulo, carpeta, comando, columnas=120, lineas=40, previo=""):
    """Abre una consola clásica con título propio y ejecuta el comando."""
    orden = (f'title {titulo} & mode con: cols={columnas} lines={lineas} & chcp 65001 >nul & cls & '
             f'{previo}echo ^> {comando} & {comando}')
    # Cadena completa para que Windows no escape las comillas del comando.
    return subprocess.Popen(f'conhost.exe cmd.exe /k "{orden}"', cwd=carpeta)


def main():
    SALIDA.mkdir(exist_ok=True)

    # 1) Primera página de la salida (limpieza), paginada con more y sin ventanas.
    consola("Practica12-limpieza", RAIZ, "python practica12.py | more", columnas=140, lineas=37,
            previo="set MPLBACKEND=Agg& ")
    hwnd = esperar("Practica12-limpieza")[0][0]
    time.sleep(8)
    capturar(hwnd, "01_terminal_limpieza.png")
    cerrar(hwnd)
    time.sleep(1)

    # 2) Ejecución completa: consola + cuatro ventanas de matplotlib (plt.show).
    consola("Practica12-ejecucion", RAIZ, "python practica12.py", columnas=140, lineas=36)
    figuras = esperar("Figure", 4)
    hwnd_consola = esperar("Practica12-ejecucion")[0][0]
    capturar(hwnd_consola, "01_terminal_lecturas.png")
    for hwnd, titulo in sorted(figuras, key=lambda f: f[1]):
        numero = titulo.split()[-1]
        capturar(hwnd, f"02_ventana_figura_{numero}.png")
        cerrar(hwnd)
    time.sleep(1.5)
    cerrar(hwnd_consola)

    # 3) Validaciones de la llave en una copia sin respuesta.json (no toca el proyecto).
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copy(RAIZ / "practica12.py", tmp)
        casos = [("Practica12-sin-token", None, "03_validacion_sin_token.png"),
                 ("Practica12-token-invalido", "abc123", "04_validacion_token_invalido.png")]
        for titulo, contenido, archivo in casos:
            token = tmp / "token.txt"
            if contenido is None:
                token.unlink(missing_ok=True)
            else:
                token.write_text(contenido, encoding="utf-8")
            consola(titulo, tmp, "python practica12.py", columnas=100, lineas=12)
            hwnd = esperar(titulo)[0][0]
            time.sleep(6)
            capturar(hwnd, archivo)
            cerrar(hwnd)
            time.sleep(1)


if __name__ == "__main__":
    main()
