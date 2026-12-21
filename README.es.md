🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · **Español** · [हिन्दी](README.hi.md)

> *Esta traducción puede contener errores: la referencia es el [README en inglés](README.md). Las correcciones son bienvenidas ([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **Códigos únicos en un clic**: códigos promocionales, claves de licencia, códigos PIN, invitaciones, entradas, identificadores…
> Todo se queda en tu ordenador (Windows, Linux o macOS): sin cuenta, sin servidor remoto, sin internet.

![La ventana de ChaosDigits y su acuario ASCII](docs/captures/fenetre-en-linux.png)

ChaosDigits está hecho para **códigos promocionales, licencias, invitaciones, entradas e identificadores**. Para **contraseñas**, usa un gestor de contraseñas (Bitwarden, KeePass…).

| Menú de idiomas | Opciones | Código QR |
|---|---|---|
| ![Menú de idiomas](docs/captures/menu-langue-linux.png) | ![Panel de opciones](docs/captures/options-linux.png) | ![Un código QR](docs/captures/qr-linux.png) |

| Francés | Japonés | `--web` en árabe |
|---|---|---|
| ![Ventana en francés](docs/captures/fenetre-fr-linux.png) | ![Ventana en japonés](docs/captures/fenetre-ja-linux.png) | ![La página --web en árabe](docs/captures/web-ar.png) |

---

## 🚀 Cómo usarlo en 3 pasos

1. **Descargar**: toma `ChaosDigits.exe` (Windows) o `ChaosDigits-linux` en la pestaña **Releases** y haz doble clic.
2. **Elegir un modelo**: *Dígitos*, *Código promo*, *Clave de licencia*, *Código PIN*, *Letras + dígitos*, *Fácil de recordar* o *Entrada QR*.
3. **Hacer clic en Generar**: los códigos aparecen al instante. Haz clic en un código para copiarlo, o usa **Copiar todo** / **Guardar** (texto, CSV para Excel o todos los QR en un .zip).

No hay nada más que hacer. ChaosDigits se abre en el idioma de tu sistema (10 idiomas, botón 🌐 arriba a la izquierda, la elección se recuerda) y prepara su azar en segundo plano.

Detrás de las tarjetas nadan algunos peces hechos de caracteres ASCII (un acuario dibujado por el código, sin imagen). Para una ventana quieta: **Detalles → Efectos → Ninguno** (se recuerda), `python main.py --no-effects` o `CHAOSDIGITS_EFFECTS=off`.

---

## 🧰 Los modelos

| Modelo | Prefijo | Separador | Longitud | Ejemplo |
|---|---|---|---|---|
| Dígitos | (ninguno) | (ninguno) | 16 | `4821937560482193` |
| Código promo | `PROMO` | `-` | 5 | `PROMO-7K3P9` |
| Clave de licencia | (ninguno) | `-` | 20 | `7K3P9-QM4C2-HXR6T-WNF8J` |
| Código PIN | (ninguno) | (ninguno) | 6 | `482193` |
| Letras + dígitos | (ninguno) | (ninguno) | 12 | `7K3P9QM4C2HX` |
| Fácil de recordar | (ninguno) | `-` | 2 palabras | `blue-tiger-4821` |
| Entrada QR | `TICKET` | `-` | 10 | `TICKET-7K3P9-QM4C2` + su código QR |

---

## 🏷️ Prefijo, separador, longitud

La pantalla principal tiene 3 campos simples: **Prefijo** (por ejemplo `PROMO`), **Separador** (`-`, ninguno, espacio, `_` o `.`) y **Longitud**. El patrón se construye solo: `PROMO` + `-` + 5 caracteres = `PROMO-XXXXX`. Cambia `PROMO` por `OFERTA` y todo se actualiza.

A la derecha, un **Ejemplo** en gris cursiva muestra cómo será un código (`OFERTA-7K3P9`). Mantiene los mismos caracteres de relleno y el generador nunca lo produce.

Usuarios avanzados: **Opciones → Patrón personalizado** permite escribir el patrón directamente. Cada `X` se convierte en un carácter aleatorio, cada `#` en un número, todo lo demás se queda igual.

| Patrón | Resultado de ejemplo |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `INV-XXXXXX` | `INV-3PK7MQ` |

Las letras van en mayúsculas, sin `0`, `O`, `1` ni `I` para evitar confusiones. Los códigos de una misma generación son siempre todos distintos. Un **filtro de palabras ofensivas** (activado por defecto, en Opciones) descarta los códigos que formarían una palabrota, incluso escrita con cifras (`0`=O, `1`=I, `3`=E, `4`=A, `5`=S).

---

## 🔢 Numeración

Cada `#` se convierte en un número correlativo: `LOT-####-XXXX` da `LOT-0001-7MMV`, `LOT-0002-CPB5`… Elige el primer número en **Opciones → Empezar en** (1 por defecto).

---

## 📱 Códigos QR

Cada código tiene un botón **QR**: muestra un código QR grande y **Guardar como PNG**. **Guardar → Todos los QR en un .zip** los guarda todos de una vez. El modelo *Entrada QR* muestra el código QR junto a la lista. El codificador QR y la escritura PNG están escritos en Python puro (sin biblioteca).

---

## 🧠 Códigos fáciles de recordar

El modelo *Fácil de recordar* da códigos como `blue-tiger-4821`: 2 o 3 palabras sencillas y 4 cifras, fáciles de dictar por teléfono. Unas 600 palabras en inglés y 600 en francés, elegidas sencillas e inofensivas; las palabras francesas se usan cuando la interfaz está en francés.

---

## ✅ Verificar un código

**Opciones → Añadir un carácter de control** añade un carácter al final de cada código (`EKL-7K3P-F`). Detecta cualquier error de un carácter y cualquier intercambio de dos vecinos. **Opciones → Verificar un código** responde ✅ válido o ❌ no válido.

**Opciones → No repetir nunca un código ya dado** guarda un pequeño registro local (SQLite, en tu carpeta de usuario): los códigos ya dados nunca vuelven, incluso tras reiniciar. **Vaciar el registro** pide confirmación antes.

---

## 🧩 En tu proyecto (Python)

Copia `chaosdigits.py` en tu proyecto: sin instalación, sin dependencias.

```python
from chaosdigits import code, codes, verify, qr_png
code("EKL-XXXX")                        # "EKL-7K3P"
codes("EKL-XXXX", 50)                   # 50 códigos, todos distintos
codes("XXXXXX", 10, alphabet="digits")  # 10 códigos PIN
codes("LOT-####-XXXX", 3, start=1)      # LOT-0001-…, LOT-0002-…, LOT-0003-…
codes(n=10, memorable=True)             # blue-tiger-4821, …
codes("EKL-XXXX", 5, check=True)        # EKL-7K3P-F, …
verify("EKL-7K3P-F")                    # True
qr_png("EKL-7K3P", "code.png")          # escribe code.png y devuelve sus bytes
```

Otras opciones: `alphabet="digits"`, `"letters"` o `"alnum"` (por defecto), `safe=False` (sin filtro de palabras), `registry="codes.db"`, `words=3`, `lang="es"`. En caso de error recibes un `ValueError` o un `TypeError` con un mensaje claro de una frase.

---

## ⌨️ Línea de comandos

```bash
python chaosdigits.py "EKL-XXXX" -n 50
python chaosdigits.py "EKL-XXXX" -n 50 --json
python chaosdigits.py "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python chaosdigits.py --memorable -n 10
python chaosdigits.py --verify EKL-7K3P-F
python chaosdigits.py "TICKET-XXXXX" -n 20 --qr qr
```

Un código por línea, nada más, fácil de usar en un script. Otras opciones: `--alphabet digits|letters|alnum`, `--start`, `--no-filter`, `--registry [ARCHIVO]`, `--words 2|3`, `--lang es`, `--help`. Código de salida `0` si todo va bien, `1` si hay error. `--csv` escribe las columnas número, código, fecha y hora (UTF-8 con BOM cuando se escribe en un archivo, para Excel).

Instalarlo como comando: `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` (o `pipx install …`), y luego `chaosdigits "EKL-XXXX" -n 50`.

---

## 🐧 Linux y 🌐 `--web`

| Lo que tienes | Lo que ejecutas |
|---|---|
| Un escritorio (Ubuntu, Fedora, Mint…) | `sudo apt install python3-tk`, `pip install customtkinter`, y luego `python3 main.py` |
| Un escritorio, sin instalar nada | el binario **`ChaosDigits-linux`**: `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Una VM o un servidor sin pantalla | `python3 chaosdigits.py --web` o la línea de comandos |
| Solo el comando | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` |

`python chaosdigits.py --web` inicia un pequeño servidor **solo en tu ordenador** (`127.0.0.1`) y abre tu navegador: los mismos modelos, las mismas Opciones, códigos QR, CSV y .zip, en 10 idiomas (el árabe de derecha a izquierda). Todo está dentro de `chaosdigits.py`: sin CDN, sin archivos externos. `--host 0.0.0.0` hace la página visible en tu red **sin contraseña** (se muestra una advertencia).

En Linux, ChaosDigits lee 16 sensores nativos de `/proc` y `/sys` (sin root, sin comandos externos). Lo que falta muestra «Fallo» y el resto sigue. `python chaosdigits.py --diagnostic` muestra el estado de cada fuente.

---

## 🤖 Fácil de usar con una IA o una automatización

Ninguna interfaz que adivinar: unas pocas funciones, un comando, un patrón, un número. [`AGENTS.md`](AGENTS.md) lo explica todo en unas líneas. Dile a tu asistente: «usa chaosdigits.py con codes("MI-PREFIJO-XXXX", n)».

---

## 🔬 ¿De dónde viene el azar?

ChaosDigits lee los sensores de tu ordenador (ratón, relojes, jitter de la CPU, red, ventanas…): **33 fuentes** en Windows, **24** en Linux, **7** en macOS. Cada medida se convierte en **ASCII**, se mezcla en un **molino de 27 fórmulas matemáticas** y siempre se combina con `os.urandom`. Los caracteres se sacan **sin sesgo**. El botón **Detalles** lista las fuentes con su estado OK / Fallo. Nada sale de tu ordenador: el contenido del portapapeles, los títulos de las ventanas y las teclas pulsadas nunca se leen.

---

## ✅ Avance del proyecto

- [x] 7 modelos: Dígitos, Código promo, Clave de licencia, Código PIN, Letras + dígitos, Fácil de recordar, Entrada QR
- [x] Campos Prefijo, Separador y Longitud con un Ejemplo gris en directo (nunca producido)
- [x] 10 idiomas (en, fr, de, ar, ja, zh, ko, it, es, hi), menú 🌐, idioma del sistema en el primer inicio
- [x] Filtro de palabras ofensivas (en, fr, es, de, it, con las variantes 0/1/3/4/5)
- [x] Códigos QR en Python puro, PNG por código, todos los QR en un .zip
- [x] Códigos fáciles de recordar (2 o 3 palabras + 4 cifras, inglés y francés)
- [x] Carácter de control (algoritmo de Damm) y «Verificar un código»
- [x] No repetir nunca un código (registro SQLite local)
- [x] Numeración con `#` y «Empezar en»
- [x] CSV para Excel (número, código, fecha y hora, UTF-8 con BOM)
- [x] Las mismas funciones en `--web`, el árabe de derecha a izquierda
- [x] Ventana mostrada primero, sensores leídos en segundo plano, ratón leído cada 50 ms
- [x] Biblioteca, línea de comandos, `--diagnostic`, `pip`/`pipx`, `AGENTS.md`
- [x] CI en Windows, Ubuntu, macOS y un contenedor Python 3.8 sin tkinter, capturas automáticas
- [ ] Revisión de las traducciones por hablantes nativos (ver [CONTRIBUTING.md](CONTRIBUTING.md))
- [ ] Diseño de derecha a izquierda de la ventana Tk para el árabe (la página `--web` ya lo tiene)
- [ ] Prueba de las fuentes en un PC Windows real y un portátil Linux real
- [ ] Release con `ChaosDigits.exe` y `ChaosDigits-linux` (+ SHA-256)

---

## 🛠️ Desde el código fuente

Python 3.8+ y una sola dependencia, solo para la ventana (el motor, la línea de comandos y `--web` no tienen ninguna): `pip install customtkinter`, y luego `python main.py`. Compilar: `build.bat` (Windows) o `./build.sh` (Linux). Pruebas: `python tests/test_moulin.py`, `python tests/test_v3.py`, `python tests/test_v4.py`.

---

## 🙏 Créditos y licencia

Creado por VortexLabs Arts. El acuario ASCII, el codificador QR, la escritura PNG y las listas de palabras se escribieron para ChaosDigits: sin código de terceros. Traducciones: ver [CONTRIBUTING.md](CONTRIBUTING.md).

Licencia MIT: ¡haz con él lo que quieras!
