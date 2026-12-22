🌐 [English](README.md) · [Français](README.fr.md) · **Deutsch** · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *Diese Übersetzung kann Fehler enthalten: maßgeblich ist das [englische README](README.md). Korrekturen sind willkommen ([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **Eindeutige Codes mit einem Klick**: Gutscheincodes, Lizenzschlüssel, PIN-Codes, Einladungen, Tickets, Kennungen…
> **Standardmäßig sicher** (`os.urandom`), sofort, und alles bleibt auf deinem Computer: kein Konto, kein Server, kein Internet.

ChaosDigits macht aus einem Muster wie `PROMO-XXXXX` so viele verschiedene Codes, wie du brauchst. Es ist ein Fenster (Windows, Linux, macOS), ein Befehl, eine Seite im Browser und eine kleine Python-Bibliothek. Ein optionaler, lehrreicher **Chaos-Modus** zeigt die Entropie der Sensoren deines Computers.

![Das ChaosDigits-Fenster und sein ASCII-Aquarium](docs/captures/fenetre-en-linux.png)

| Optionen | QR-Code | Chaos-Modus (Details) |
|---|---|---|
| ![Optionen](docs/captures/options-linux.png) | ![Ein QR-Code](docs/captures/qr-linux.png) | ![Der Chaos-Modus im Details-Bereich](docs/captures/mode-chaos-linux.png) |

| Französisch | Japanisch | `--web` auf Arabisch |
|---|---|---|
| ![Fenster auf Französisch](docs/captures/fenetre-fr-linux.png) | ![Fenster auf Japanisch](docs/captures/fenetre-ja-linux.png) | ![Die --web-Seite auf Arabisch](docs/captures/web-ar.png) |

---

## 📦 Installation

> ⚠️ **Vorabversion**: Die Downloads im Reiter **Releases** sind als *Pre-release* gekennzeichnet. Sie bestehen die automatischen Tests, können aber noch Fehler enthalten. Zu jeder Version gibt es die SHA-256-Prüfsummen der Dateien.

| Du hast | Dann so |
|---|---|
| Windows | `ChaosDigits.exe` im Reiter **Releases** herunterladen und doppelklicken |
| Linux mit Desktop | `ChaosDigits-linux` herunterladen, dann `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Python 3.8+ (jedes System) | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` (oder `pip install …`), dann `chaosdigits "EKL-XXXX" -n 10` |
| Den Quellcode | `pip install customtkinter`, dann `python main.py` (Fenster) oder `python -m chaosdigits` (Befehl) |

Unter Linux braucht das Fenster aus dem Quellcode zusätzlich `sudo apt install python3-tk`. Engine, Befehl und `--web` brauchen nur Python.

---

## 🚀 3 Schritte

1. **ChaosDigits öffnen**: es startet in der Sprache deines Systems (10 Sprachen, Knopf 🌐, Wahl wird gespeichert).
2. **Vorlage wählen**: *Ziffern*, *Gutschein*, *Lizenzschlüssel*, *PIN-Code*, *Buchst. + Ziffern*, *Merkbar* oder *QR-Ticket*.
3. **Auf Erzeugen klicken**: die Codes erscheinen sofort. Klicke auf einen Code, um ihn zu kopieren, oder nutze **Alle kopieren** / **Speichern** (Text, CSV für Excel, alle QR-Codes als .zip).

---

## 🏷️ Präfix, Trennzeichen, Länge

Drei Felder bauen das Muster für dich: **Präfix** `PROMO` + **Trennzeichen** `-` + **Länge** 5 = `PROMO-XXXXX`. Das graue **Beispiel** rechts (`PROMO-7K3P9`) zeigt die Form eines Codes und wird nie erzeugt.

In einem eigenen Muster (**Optionen**) wird jedes `X` zu einem zufälligen Zeichen, jedes `#` zu einer fortlaufenden Nummer, alles andere bleibt, wie es ist:

| Muster | Beispiel |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `LOT-####-XXXX` | `LOT-0001-7MMV` |

---

## ✨ Funktionen

- **7 Vorlagen** und ein eigenes Muster, Buchstaben ohne `0`, `O`, `1` oder `I`, um Verwechslungen zu vermeiden.
- **Alle verschieden**: die Codes einer Erzeugung wiederholen sich nie; das optionale **Register** (lokales SQLite) gibt keinen Code zweimal aus, auch nicht nach einem Neustart.
- **Filter für peinliche Wörter** (en, fr, es, de, it, auch mit `0`/`1`/`3`/`4`/`5` geschrieben), standardmäßig an.
- **Prüfzeichen** (Damm-Algorithmus): erkennt jeden Tippfehler in einem Zeichen und jede Vertauschung zweier Nachbarn; **Code prüfen** antwortet ✅ oder ❌.
- **Nummerierung** mit `#` und *Beginnen bei*.
- **Merkbare Codes** wie `blue-tiger-4821` (englische oder französische Wörter).
- **QR-Codes** in reinem Python: ein PNG pro Code oder alle in einer .zip.
- **CSV für Excel** (Nummer, Code, Datum und Uhrzeit, UTF-8 mit BOM).
- **10 Sprachen**: Englisch, Französisch, Deutsch, Arabisch (von rechts nach links auf der Webseite), Japanisch, Chinesisch, Koreanisch, Italienisch, Spanisch, Hindi.
- **ASCII-Aquarium** hinter den Karten; **Details → Effekte → Keine** für ein ruhiges Fenster (oder `--no-effects`), das Mausrad scrollt die Listen.

---

## 🧩 Bibliothek

```python
from chaosdigits import code, codes, verify, qr_png
codes("EKL-XXXX", 50)   # 50 Codes, alle verschieden
```

Optionen: `alphabet="digits"|"letters"|"alnum"`, `check=True`, `start=1`, `memorable=True`, `words=3`, `registry="codes.db"`, `safe=False`, `lang="de"`, `mode="chaos"`. Fehler sind ein `ValueError` oder ein `TypeError` mit einer Meldung in einem Satz.

---

## ⌨️ Kommandozeile

```bash
python -m chaosdigits "EKL-XXXX" -n 50
python -m chaosdigits "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python -m chaosdigits --memorable -n 10
python -m chaosdigits --verify EKL-7K3P-F
python -m chaosdigits "TICKET-XXXXX" -n 20 --qr qr
```

Ein Code pro Zeile, sonst nichts. Weitere Optionen: `--json`, `--alphabet digits|letters|alnum`, `--start N`, `--no-filter`, `--registry [DATEI]`, `--words 2|3`, `--lang de`, `--chaos`, `--help`. Exit-Code `0` bei Erfolg, `1` bei einem Fehler. Mit pip/pipx installiert heißt der Befehl einfach `chaosdigits`.

---

## 🌐 Web-Modus

`python -m chaosdigits --web` öffnet dieselbe Oberfläche im Browser, bereitgestellt von deinem eigenen Computer, nur auf `127.0.0.1` (Beenden mit Strg+C): Vorlagen, Optionen, QR-Codes, CSV, .zip, 10 Sprachen. Alles steckt im Paket: kein CDN, keine externe Datei.

Jeder andere `--host` wird abgelehnt. Um es bewusst für dein Netzwerk zu öffnen: `--host 0.0.0.0 --allow-remote`. Dann wird ein zufälliges Token in der Adresse verlangt, eine Warnung erscheint, und der Chaos-Modus ist für entfernte Besucher aus.

---

## 🌀 Chaos-Modus

Hake **Chaos-Modus** unter **Details** an (Fenster oder Webseite), oder nutze `--chaos` bzw. `mode="chaos"`. ChaosDigits liest dann die Sensoren deines Computers (Maus, Uhren, CPU-Jitter, Netzwerk, Laufwerke…: 33 Quellen unter Windows, 24 unter Linux, 7 unter macOS), wandelt jede Messung in ASCII um, rührt sie in einer Mühle aus 27 mathematischen Formeln und listet die Quellen mit ihrem Status OK / Fehler auf. `python -m chaosdigits --diagnostic` zeigt dasselbe im Terminal.

**Der Chaos-Modus ist lehrreich: Er zeigt die Entropie deines PCs, aber die Sicherheit kommt von `os.urandom`.** Das Ergebnis der Sensoren und der Mühle wird immer mit `os.urandom(32)` in BLAKE2b gemischt; danach zieht ein HMAC-DRBG (SHA-256), der mit dieser Mischung geseedet und bei jeder Erzeugung mit `os.urandom` aufgefrischt wird, die Zeichen. Ohne Chaos-Modus wird kein einziger Sensor gelesen.

---

## 🤖 Mit einer KI nutzen

Keine Oberfläche zu erraten: ein Muster, eine Zahl, eine Funktion oder ein Befehl. [`AGENTS.md`](AGENTS.md) erklärt alles in wenigen Zeilen. Sag deinem Assistenten: „nutze `codes("MEIN-PRAEFIX-XXXX", n)` aus chaosdigits".

---

## 🔒 Sicherheit

- Jeder Code stammt aus `os.urandom` (Modul `secrets`) und wird **ohne Verzerrung** gezogen (Rejection Sampling).
- Nichts verlässt deinen Computer. Der Web-Modus hört nur auf `127.0.0.1`, außer du fügst `--allow-remote` hinzu (dann mit Token).
- Der Chaos-Modus liest nie die Zwischenablage, Fenstertitel oder getippte Tasten.
- ChaosDigits ist für Codes, **nicht für Passwörter oder Schlüssel zur Verschlüsselung**: nutze einen Passwortmanager (Bitwarden, KeePass…) oder das Modul `secrets`.

---

## 📄 Lizenz und Danksagung

MIT-Lizenz: mach damit, was du willst. Gemacht von VortexLabs Arts. Das ASCII-Aquarium, der QR-Encoder, der PNG-Schreiber und die Wortlisten wurden für ChaosDigits geschrieben: kein fremder Code. Übersetzungen und Beiträge: [CONTRIBUTING.md](CONTRIBUTING.md). Tests: `python tests/test_v5.py` (sowie `test_moulin.py`, `test_v3.py`, `test_v4.py`); Build: `build.bat` (Windows) oder `./build.sh` (Linux).
