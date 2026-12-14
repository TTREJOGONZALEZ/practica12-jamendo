"""Práctica 12: Jamendo. Ejecutar: python practica12.py

La llave se lee de token.txt, junto a este archivo. Nunca se entrega.
respuesta.json conserva las respuestas, con la llave sustituida por OCULTO.
Para actualizar los datos, renombrar respuesta.json antes de ejecutar.
Documentación: https://developer.jamendo.com/v3.0/tracks
"""
import json
import re
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

import requests
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent
CACHE = BASE / "respuesta.json"
GENEROS = ["rock", "pop", "jazz", "electronic"]
NOMBRES = {"rock": "Rock", "pop": "Pop", "jazz": "Jazz", "electronic": "Electrónica"}
AZUL, GRIS = "#1C4C9A", "#B9C3D1"
COLORES = ["#E69F00", "#56B4E9", "#009E73", "#0072B2"]
MENSAJES = []

# Las consolas de Windows usan cp1252 y no pueden imprimir "ρ" ni algunos acentos.
for flujo in (sys.stdout, sys.stderr):
    if hasattr(flujo, "reconfigure"):
        flujo.reconfigure(encoding="utf-8", errors="replace")


def informar(texto):
    texto = str(texto)
    print(texto)
    MENSAJES.append(texto)


def leer_token():
    try:
        token = (BASE / "token.txt").read_text(encoding="utf-8-sig").strip()
    except FileNotFoundError:
        raise SystemExit("Falta token.txt junto a practica12.py.")
    # El Client ID observado en esta práctica tiene 8 caracteres hexadecimales.
    if not re.fullmatch(r"[0-9a-fA-F]{8}", token):
        raise SystemExit("Client ID vacío, incompleto o con formato incorrecto. Revisa token.txt.")
    return token


def ocultar(texto, token):
    return re.sub(re.escape(token), "OCULTO", texto, flags=re.IGNORECASE)


def consultar(genero, token):
    parametros = {"client_id": token, "format": "json", "limit": 100,
                  "offset": 0, "tags": genero, "include": "stats musicinfo",
                  "order": "id_asc"}
    try:
        r = requests.get("https://api.jamendo.com/v3.0/tracks/",
                         params=parametros, timeout=45)
    except requests.RequestException:
        # No imprimir la excepción: puede contener la URL con la llave.
        raise SystemExit("No se pudo conectar con Jamendo. Revisa tu conexión e intenta después.")
    errores = {400: "HTTP 400: petición incorrecta; revisa los parámetros.",
               401: "HTTP 401: llave no autorizada; revisa token.txt.",
               403: "HTTP 403: acceso denegado a la aplicación.",
               429: "HTTP 429: límite de consultas alcanzado; intenta más tarde."}
    if r.status_code in errores:
        raise SystemExit(errores[r.status_code])
    if r.status_code != 200:
        raise SystemExit(f"Jamendo respondió HTTP {r.status_code}. No se procesaron los datos.")
    if "json" not in (r.headers.get("Content-Type") or "").lower():
        informar(ocultar(r.text, token)[:300])
        raise SystemExit("La respuesta no es JSON.")
    try:
        datos = r.json()
    except ValueError:
        raise SystemExit("La respuesta tiene formato JSON inválido.")
    if not isinstance(datos, dict) or not isinstance(datos.get("headers"), dict):
        raise SystemExit("La respuesta no tiene la estructura esperada.")
    codigo = datos["headers"].get("code")
    if str(codigo) != "0":
        errores_api = {"5": "Client ID inválido.", "6": "Límite de consultas alcanzado.",
                       "11": "La aplicación está suspendida."}
        detalle = errores_api.get(str(codigo), "Revisa la documentación de errores de Jamendo.")
        raise SystemExit(f"Error de API {codigo}: {detalle}")
    if not isinstance(datos.get("results"), list):
        raise SystemExit("No se encontró una lista de canciones en results.")
    informar(f"{genero}: {len(datos['results'])} registros recibidos.")
    # next y otros enlaces pueden contener el Client ID: sanear todo el JSON.
    return json.loads(ocultar(json.dumps(datos, ensure_ascii=False), token))


def obtener_respuestas():
    if CACHE.exists():
        informar("Leyendo respuesta.json: no se hicieron consultas a la API.")
        try:
            datos = json.loads(CACHE.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            raise SystemExit("No se pudo leer respuesta.json. Revisa el archivo; no se sobrescribió.")
        if not isinstance(datos, dict) or datos.get("version") != 1:
            raise SystemExit("respuesta.json no tiene el formato de este programa.")
        return datos
    token = leer_token()
    datos = {"version": 1, "fecha_consulta_utc": datetime.now(timezone.utc).isoformat(),
             "nota": "Client ID oculto en enlaces; respuestas sin limpiar.", "consultas": []}
    for i, genero in enumerate(GENEROS):
        if i:
            time.sleep(1)  # Pausa voluntaria, no es el límite oficial del servicio.
        datos["consultas"].append({"genero": genero, "respuesta": consultar(genero, token)})
    temporal = CACHE.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    temporal.replace(CACHE)
    informar("Respuesta guardada sin la llave en respuesta.json.")
    return datos


def limpiar(datos):
    filas = []
    try:
        for consulta in datos["consultas"]:
            for cancion in consulta["respuesta"]["results"]:
                stats = cancion.get("stats") or {}
                filas.append({"id": cancion.get("id"), "cancion": cancion.get("name"),
                              "artista": cancion.get("artist_name"),
                              "genero": consulta["genero"], "duracion_seg": cancion.get("duration"),
                              "escuchas": stats.get("rate_listened_total"),
                              "fecha": cancion.get("releasedate")})
    except (KeyError, TypeError, AttributeError):
        raise SystemExit("Estructura inesperada en las canciones guardadas.")
    if not filas:
        raise SystemExit("No hay canciones para analizar.")
    df = pd.DataFrame(filas)
    df = df.replace(r"^\s*$", pd.NA, regex=True)
    informar(f"\nRegistros iniciales: {len(df)}")
    informar("\nTipos al cargar:\n" + df.dtypes.to_string())
    informar("\nFaltantes iniciales:\n" + df.isna().sum().to_string())
    for columna in ["duracion_seg", "escuchas"]:
        antes = df[columna].notna()
        df[columna] = pd.to_numeric(df[columna], errors="coerce")
        df[columna] = df[columna].replace([np.inf, -np.inf], np.nan)
        informar(f"{columna}: {(antes & df[columna].isna()).sum()} valores perdidos al convertir.")
    antes = df["fecha"].notna()
    df["fecha"] = pd.to_datetime(df["fecha"], format="%Y-%m-%d", errors="coerce")
    informar(f"fecha: {(antes & df['fecha'].isna()).sum()} valores perdidos al convertir.")
    inicial = len(df)
    df = df.dropna(subset=["id", "genero", "duracion_seg", "escuchas"]).copy()
    informar(f"Eliminadas por faltar datos esenciales: {inicial - len(df)}")
    inicial = len(df)
    df = df[(df.duracion_seg > 0) & (df.escuchas >= 0) & df.genero.isin(GENEROS)].copy()
    informar(f"Eliminadas por duración, escuchas o género inválidos: {inicial - len(df)}")
    df["id"] = df["id"].astype(str)
    inicial = len(df)
    df = df.drop_duplicates(subset="id", keep="first").copy()
    informar(f"Duplicados por ID eliminados: {inicial - len(df)}")
    informar("Si una canción está en varios grupos, se conserva el primero: rock, pop, jazz, electronic.")
    df["duracion_min"] = df.duracion_seg / 60
    informar("\nTipos finales:\n" + df.dtypes.to_string())
    informar("\nFaltantes finales:\n" + df.isna().sum().to_string())
    informar(f"\nRegistros utilizables: {len(df)}")
    informar("\nCanciones por grupo:\n" + df.groupby("genero").size().to_string())
    if len(df) < 200 or set(df.genero) != set(GENEROS):
        raise SystemExit("La muestra no cumple aún 200 canciones válidas y cuatro grupos. Comparte el resumen para ajustar la consulta.")
    df.to_csv(BASE / "datos_limpios.csv", index=False, encoding="utf-8-sig")
    return df


def graficar(df):
    carpeta = BASE / "graficas"
    carpeta.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    lecturas = ["Resultados de la muestra de Jamendo; no representan toda la música.",
                "Los grupos proceden de etiquetas de consulta y pueden solaparse; se deduplicó por ID."]

    def guardar(nombre, pregunta, lectura):
        plt.gcf().text(.01, .01, f"Fuente: Jamendo | n = {len(df)} canciones únicas", fontsize=8)
        plt.tight_layout(rect=(0, .04, 1, 1))
        plt.savefig(carpeta / nombre, dpi=180, bbox_inches="tight")  # Antes de show.
        lecturas.extend(["", pregunta, lectura])
        informar(lectura)

    plt.figure(figsize=(8, 5))
    conteos, bordes, barras = plt.hist(df.duracion_min, bins="auto", color=GRIS, edgecolor="white")
    moda = int(np.argmax(conteos))
    barras[moda].set_facecolor(AZUL)
    intervalo = f"{bordes[moda]:.1f}–{bordes[moda+1]:.1f} min"
    plt.title(f"El intervalo más frecuente es {intervalo}")
    plt.xlabel("Duración (minutos)"); plt.ylabel("Canciones (cantidad)")
    guardar("01_distribucion.png", "¿En qué duraciones se concentran las canciones?",
            f"El intervalo {intervalo} reúne {int(conteos[moda])} canciones ({conteos[moda]/len(df):.1%}). "
            f"La mediana es {df.duracion_min.median():.2f} minutos; el intervalo más frecuente no implica mayoría.")

    medias = df.groupby("genero").duracion_min.mean().sort_values(ascending=False)
    plt.figure(figsize=(8, 5))
    plt.bar([NOMBRES[g] for g in medias.index], medias.values, color=[AZUL] + [GRIS]*3)
    plt.title(f"{NOMBRES[medias.index[0]]} tiene la mayor duración media")
    plt.xlabel("Grupo por etiqueta musical"); plt.ylabel("Duración media (minutos)")
    guardar("02_comparacion.png", "¿Cómo cambia la duración promedio entre grupos?",
            f"{NOMBRES[medias.index[0]]} registra {medias.iloc[0]:.2f} minutos en promedio, "
            f"frente a {medias.iloc[-1]:.2f} de {NOMBRES[medias.index[-1]]}. "
            "La comparación corresponde a la muestra y puede verse afectada por canciones muy largas.")

    # Pearson entre rangos: correlación de Spearman sin depender de scipy.
    rho = df.duracion_min.rank().corr(df.escuchas.rank())
    plt.figure(figsize=(8, 5))
    for genero, color in zip(GENEROS, COLORES):
        grupo = df[df.genero == genero]
        plt.scatter(grupo.duracion_min, grupo.escuchas, color=color, alpha=.65, s=24, label=NOMBRES[genero])
    plt.yscale("symlog", linthresh=1)  # Conserva las canciones con cero escuchas.
    if pd.isna(rho):
        titulo = "La falta de variación impide calcular la correlación"
        interpretacion = "La correlación no se puede calcular porque una variable no presenta variación."
    else:
        fuerza = "débil" if abs(rho) < .3 else "moderada" if abs(rho) < .7 else "fuerte"
        signo = "positiva" if rho >= 0 else "negativa"
        titulo = f"La asociación duración–escuchas es {fuerza} (ρ = {rho:.2f})"
        interpretacion = f"Spearman ρ = {rho:.3f}: asociación {signo} {fuerza} según umbrales descriptivos 0.3 y 0.7."
    plt.title(titulo)
    plt.xlabel("Duración (minutos)"); plt.ylabel("Escuchas acumuladas (escala symlog)")
    plt.legend(title="Grupo")
    guardar("03_relacion.png", "¿Qué relación hay entre duración y escuchas?",
            interpretacion + " No demuestra causalidad; la antigüedad y promoción también pueden influir.")

    iqr = df.groupby("genero").duracion_min.agg(lambda x: x.quantile(.75) - x.quantile(.25))
    mayor = iqr.idxmax()
    plt.figure(figsize=(8, 5))
    cajas = plt.boxplot([df.loc[df.genero == g, "duracion_min"] for g in GENEROS], patch_artist=True)
    for g, caja in zip(GENEROS, cajas["boxes"]):
        caja.set_facecolor(AZUL if g == mayor else GRIS)
    plt.xticks(range(1, 5), [NOMBRES[g] for g in GENEROS])
    plt.title(f"{NOMBRES[mayor]} tiene la mayor dispersión del 50 % central")
    plt.xlabel("Grupo por etiqueta musical"); plt.ylabel("Duración (minutos)")
    guardar("04_dispersion.png", "¿Qué grupo presenta mayor dispersión de duración?",
            f"{NOMBRES[mayor]} tiene un rango intercuartílico de {iqr.max():.2f} minutos. "
            "Los puntos fuera de los bigotes son posibles valores atípicos, no necesariamente errores.")
    (BASE / "lecturas.txt").write_text("\n".join(lecturas), encoding="utf-8")
    informar("\nSe guardaron cuatro imágenes en graficas/ y sus lecturas en lecturas.txt.")
    plt.show()


def main():
    try:
        graficar(limpiar(obtener_respuestas()))
    except SystemExit as error:
        informar(str(error))
        raise SystemExit(1)
    finally:
        (BASE / "salida_terminal.txt").write_text("\n".join(MENSAJES), encoding="utf-8")


if __name__ == "__main__":
    main()
