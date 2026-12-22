🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · **Español** · [हिन्दी](README.hi.md)

> *Esta traducción puede contener errores: la referencia es el [README en inglés](README.md). Las correcciones son bienvenidas ([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **Códigos únicos en un clic**: códigos promocionales, claves de licencia, códigos PIN, invitaciones, entradas, identificadores…
> **Seguro por defecto** (`os.urandom`), instantáneo, y todo se queda en tu ordenador: sin cuenta, sin servidor, sin internet.

ChaosDigits convierte un patrón como `PROMO-XXXXX` en todos los códigos distintos que necesites. Es una ventana (Windows, Linux, macOS), un comando, una página en tu navegador y una pequeña biblioteca de Python. Un **Modo Caos** opcional y didáctico muestra la entropía de los sensores de tu ordenador.

![La ventana de ChaosDigits y su acuario ASCII](docs/captures/fenetre-en-linux.png)

| Opciones | Código QR | Modo Caos (Detalles) |
|---|---|---|
| ![Panel de opciones](docs/captures/options-linux.png) | ![Un código QR](docs/captures/qr-linux.png) | ![El Modo Caos en el panel Detalles](docs/captures/mode-chaos-linux.png) |

| Francés | Japonés | `--web` en árabe |
|---|---|---|
| ![Ventana en francés](docs/captures/fenetre-fr-linux.png) | ![Ventana en japonés](docs/captures/fenetre-ja-linux.png) | ![La página --web en árabe](docs/captures/web-ar.png) |

---

## 📦 Instalación

> ⚠️ **Versión preliminar**: las descargas de la pestaña **Releases** están marcadas como *Pre-release*. Pasan las pruebas automáticas, pero aún pueden contener errores. Cada versión incluye las huellas SHA-256 de sus archivos.

| Tienes | Haz esto |
|---|---|
| Windows | descarga `ChaosDigits.exe` en la pestaña **Releases** y haz doble clic |
| Linux con escritorio | descarga `ChaosDigits-linux` y luego `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Python 3.8+ (cualquier sistema) | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` (o `pip install …`), luego `chaosdigits "EKL-XXXX" -n 10` |
| El código fuente | `pip install customtkinter`, luego `python main.py` (ventana) o `python -m chaosdigits` (comando) |

En Linux, la ventana lanzada desde el código fuente también necesita `sudo apt install python3-tk`. El motor, el comando y `--web` solo necesitan Python.

---

## 🚀 3 pasos

1. **Abre ChaosDigits**: arranca en el idioma de tu sistema (10 idiomas, botón 🌐, la elección se recuerda).
2. **Elige un modelo**: *Dígitos*, *Código promo*, *Clave de licencia*, *Código PIN*, *Letras + dígitos*, *Fácil de recordar* o *Entrada QR*.
3. **Haz clic en Generar**: los códigos aparecen al instante. Haz clic en un código para copiarlo, o usa **Copiar todo** / **Guardar** (texto, CSV para Excel, todos los QR en un .zip).

---

## 🏷️ Prefijo, separador, longitud

Tres campos construyen el patrón por ti: **Prefijo** `PROMO` + **Separador** `-` + **Longitud** 5 = `PROMO-XXXXX`. El **Ejemplo** gris a la derecha (`PROMO-7K3P9`) muestra la forma de un código y nunca se genera.

En un patrón personalizado (**Opciones**), cada `X` se convierte en un carácter aleatorio, cada `#` en un número correlativo, y todo lo demás se queda igual:

| Patrón | Ejemplo |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `LOT-####-XXXX` | `LOT-0001-7MMV` |

---

## ✨ Funciones

- **7 modelos** y un patrón personalizado, letras sin `0`, `O`, `1` ni `I` para evitar confusiones.
- **Todos distintos**: los códigos de una generación nunca se repiten; el **registro** opcional (SQLite local) nunca da dos veces el mismo código, ni siquiera tras reiniciar.
- **Filtro de palabras ofensivas** (en, fr, es, de, it, también escritas con `0`/`1`/`3`/`4`/`5`), activo por defecto.
- **Carácter de control** (algoritmo de Damm): detecta cualquier error de tecleo en un carácter y cualquier intercambio de dos vecinos; **Verificar un código** responde ✅ o ❌.
- **Numeración** con `#` y *Empezar en*.
- **Códigos fáciles de recordar** como `blue-tiger-4821` (palabras en inglés o francés).
- **Códigos QR** en Python puro: un PNG por código, o todos en un .zip.
- **CSV para Excel** (número, código, fecha y hora, UTF-8 con BOM).
- **10 idiomas**: inglés, francés, alemán, árabe (de derecha a izquierda en la página web), japonés, chino, coreano, italiano, español, hindi.
- **Acuario ASCII** detrás de las tarjetas; **Detalles → Efectos → Ninguno** para una ventana quieta (o `--no-effects`), la rueda del ratón desplaza las listas.

---

## 🧩 Biblioteca

```python
from chaosdigits import code, codes, verify, qr_png
codes("EKL-XXXX", 50)   # 50 códigos, todos distintos
```

Opciones: `alphabet="digits"|"letters"|"alnum"`, `check=True`, `start=1`, `memorable=True`, `words=3`, `registry="codes.db"`, `safe=False`, `lang="es"`, `mode="chaos"`. Los errores son un `ValueError` o un `TypeError` con un mensaje de una frase.

---

## ⌨️ Línea de comandos

```bash
python -m chaosdigits "EKL-XXXX" -n 50
python -m chaosdigits "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python -m chaosdigits --memorable -n 10
python -m chaosdigits --verify EKL-7K3P-F
python -m chaosdigits "TICKET-XXXXX" -n 20 --qr qr
```

Un código por línea, nada más. Otras opciones: `--json`, `--alphabet digits|letters|alnum`, `--start N`, `--no-filter`, `--registry [ARCHIVO]`, `--words 2|3`, `--lang es`, `--chaos`, `--help`. Código de salida `0` si todo va bien, `1` si hay un error. Instalado con pip/pipx, el comando se llama simplemente `chaosdigits`.

---

## 🌐 Modo web

`python -m chaosdigits --web` abre la misma interfaz en tu navegador, servida por tu propio ordenador solo en `127.0.0.1` (se detiene con Ctrl+C): modelos, Opciones, códigos QR, CSV, .zip, 10 idiomas. Todo está dentro del paquete: sin CDN, sin archivos externos.

Cualquier otro `--host` se rechaza. Para abrirlo a propósito a tu red: `--host 0.0.0.0 --allow-remote`. Entonces se exige un token aleatorio en la dirección, se muestra un aviso y el Modo Caos se desactiva para los visitantes remotos.

---

## 🌀 Modo Caos

Marca **Modo Caos** en **Detalles** (ventana o página web), o usa `--chaos` o `mode="chaos"`. ChaosDigits lee entonces los sensores de tu ordenador (ratón, relojes, fluctuación de la CPU, red, discos…: 33 fuentes en Windows, 24 en Linux, 7 en macOS), convierte cada medida en ASCII, la remueve en un molino de 27 fórmulas matemáticas y lista las fuentes con su estado OK / Fallo. `python -m chaosdigits --diagnostic` muestra lo mismo en la terminal.

**El Modo Caos es didáctico: muestra la entropía de tu PC, pero la seguridad viene de `os.urandom`.** El resultado de los sensores y del molino siempre se mezcla con `os.urandom(32)` en BLAKE2b; después, un HMAC-DRBG (SHA-256) sembrado con esa mezcla, y refrescado con `os.urandom` en cada generación, saca los caracteres. Sin Modo Caos no se lee ningún sensor.

---

## 🤖 Uso con una IA

Ninguna interfaz que adivinar: un patrón, un número, una función o un comando. [`AGENTS.md`](AGENTS.md) lo explica todo en pocas líneas. Dile a tu asistente: «usa `codes("MI-PREFIJO-XXXX", n)` de chaosdigits».

---

## 🔒 Seguridad

- Cada código viene de `os.urandom` (módulo `secrets`) y se saca **sin sesgo** (muestreo por rechazo).
- Nada sale de tu ordenador. El modo web solo escucha en `127.0.0.1`, salvo que añadas `--allow-remote` (y entonces con un token).
- El Modo Caos nunca lee el portapapeles, los títulos de las ventanas ni las teclas pulsadas.
- ChaosDigits sirve para códigos, **no para contraseñas ni claves de cifrado**: usa un gestor de contraseñas (Bitwarden, KeePass…) o el módulo `secrets`.

---

## 📄 Licencia y créditos

Licencia MIT: haz con él lo que quieras. Hecho por VortexLabs Arts. El acuario ASCII, el codificador QR, el escritor PNG y las listas de palabras se escribieron para ChaosDigits: sin código de terceros. Traducciones y contribuciones: [CONTRIBUTING.md](CONTRIBUTING.md). Pruebas: `python tests/test_v5.py` (y `test_moulin.py`, `test_v3.py`, `test_v4.py`); compilación: `build.bat` (Windows) o `./build.sh` (Linux).
