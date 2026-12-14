# Análisis musical con Jamendo · Práctica 12

**Tonatiuh Eli Trejo Gonzalez** · Universidad Politécnica de Querétaro
Herramientas de Visualización · Práctica 12

Programa en Python que consulta la [API v3.0 de Jamendo](https://developer.jamendo.com/v3.0/tracks), guarda las respuestas sin la llave, limpia los datos con pandas y responde cuatro preguntas con matplotlib.

## Funcionalidades

| Funcionalidad | Qué hace |
|---|---|
| Consulta a la API | 4 peticiones a `/v3.0/tracks/` (rock, pop, jazz, electronic), 100 canciones cada una, `include=stats musicinfo`, `order=id_asc`, con 1 s de pausa entre ellas. |
| Protección de la llave | Lee el Client ID de `token.txt` (ignorado por git), valida su formato, no imprime excepciones que puedan contener la URL y sustituye la llave por `OCULTO` en todo el JSON guardado. |
| Manejo de errores | Revisa HTTP 400/401/403/429, `Content-Type`, JSON inválido, estructura y el código interno de Jamendo (5, 6, 11). |
| Caché | Si existe `respuesta.json` no se vuelve a consultar la API. |
| Limpieza | Tipos, faltantes, conversiones perdidas, valores inválidos, 38 duplicados por ID, duración en minutos y fecha como `datetime`. Exporta `datos_limpios.csv`. |
| Visualización | Histograma, barras, dispersión (escala symlog, Spearman ρ) y cajas, con títulos que enuncian el hallazgo. Guarda los PNG en `graficas/` y las lecturas en `lecturas.txt`. |
| Bitácora | Toda la salida de la terminal queda en `salida_terminal.txt`. |

## Resultados (362 canciones únicas)

| Pregunta | Gráfica | Respuesta |
|---|---|---|
| ¿En qué duraciones se concentran las canciones? | Histograma | 3.4–3.9 min reúne 66 canciones (18.2 %); mediana 3.75 min. |
| ¿Cómo cambia la duración promedio entre grupos? | Barras | Rock 4.29 min, Electrónica 4.17, Jazz 3.98, Pop 3.82. |
| ¿Qué relación hay entre duración y escuchas? | Dispersión | Spearman ρ = −0.051: asociación débil, sin causalidad. |
| ¿Qué grupo tiene mayor dispersión de duración? | Cajas | Electrónica, rango intercuartílico de 2.64 min. |

## Capturas de pantalla

Capturas reales tomadas en Windows con `herramientas/capturar_pantallas.py`.

**Limpieza de datos en la terminal**
![Limpieza](capturas/01_terminal_limpieza.png)

**Lecturas de las gráficas en la terminal**
![Lecturas](capturas/01_terminal_lecturas.png)

**Ventanas de matplotlib (`plt.show`)**

| | |
|---|---|
| ![Histograma](capturas/02_ventana_figura_1.png) | ![Barras](capturas/02_ventana_figura_2.png) |
| ![Dispersión](capturas/02_ventana_figura_3.png) | ![Cajas](capturas/02_ventana_figura_4.png) |

**Validación de la llave: falta `token.txt`**
![Sin token](capturas/03_validacion_sin_token.png)

**Validación de la llave: formato incorrecto**
![Token inválido](capturas/04_validacion_token_invalido.png)

## Cómo ejecutarlo

```bash
pip install -r requirements.txt
python practica12.py
```

`respuesta.json` ya viene incluido (con la llave oculta), así que el programa funciona sin conexión. Para descargar datos nuevos:

1. Crea `token.txt` junto a `practica12.py` con tu Client ID de Jamendo (8 caracteres hexadecimales).
2. Renombra o mueve `respuesta.json`.
3. Ejecuta `python practica12.py`.

Para regenerar las capturas (solo Windows): `python herramientas/capturar_pantallas.py`.

## Estructura

```
practica12.py                 programa principal
respuesta.json                respuestas de la API, sin la llave
datos_limpios.csv             datos tras la limpieza
graficas/                     las cuatro gráficas en PNG
lecturas.txt                  preguntas y lecturas de cada gráfica
salida_terminal.txt           salida completa de la última ejecución
capturas/                     capturas de pantalla
herramientas/                 script que toma las capturas
docs/ficha_api.pdf            ficha de la API
docs/reporte.pdf              reporte de la práctica
```

## Cambios respecto a la versión original

- La salida se fuerza a UTF-8: en consolas de Windows con cp1252 el programa se detenía con `UnicodeEncodeError` al imprimir «ρ» en la lectura de la gráfica de dispersión.

## Notas

- La muestra se obtiene por etiquetas de consulta; no es aleatoria ni representa todo el catálogo.
- Si una canción aparece en varias etiquetas se asigna a la primera en el orden rock → pop → jazz → electronic.
- Límite anunciado por Jamendo: 35,000 solicitudes al mes para aplicaciones no comerciales; la pausa de 1 s es una medida propia.
