🌐 [English](README.md) · [Français](README.fr.md) · **Deutsch** · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *Diese Übersetzung kann Fehler enthalten: maßgeblich ist das [englische README](README.md). Korrekturen sind willkommen ([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **Eindeutige Codes mit einem Klick**: Gutscheincodes, Lizenzschlüssel, PIN-Codes, Einladungen, Tickets, Kennungen…
> Alles bleibt auf deinem Computer (Windows, Linux oder macOS): kein Konto, kein entfernter Server, kein Internet.

![Das ChaosDigits-Fenster und sein ASCII-Aquarium](docs/captures/fenetre-en-linux.png)

ChaosDigits ist gemacht für **Gutscheincodes, Lizenzen, Einladungen, Tickets und Kennungen**. Für **Passwörter** nutze einen Passwortmanager (Bitwarden, KeePass…).

| Sprachmenü | Optionen | QR-Code |
|---|---|---|
| ![Sprachmenü](docs/captures/menu-langue-linux.png) | ![Optionen](docs/captures/options-linux.png) | ![Ein QR-Code](docs/captures/qr-linux.png) |

| Französisch | Japanisch | `--web` auf Arabisch |
|---|---|---|
| ![Fenster auf Französisch](docs/captures/fenetre-fr-linux.png) | ![Fenster auf Japanisch](docs/captures/fenetre-ja-linux.png) | ![Die --web-Seite auf Arabisch](docs/captures/web-ar.png) |

---

## 🚀 In 3 Schritten

1. **Herunterladen**: hol dir `ChaosDigits.exe` (Windows) oder `ChaosDigits-linux` im Reiter **Releases** und doppelklicke darauf.
2. **Vorlage wählen**: *Ziffern*, *Gutschein*, *Lizenzschlüssel*, *PIN-Code*, *Buchst. + Ziffern*, *Merkbar* oder *QR-Ticket*.
3. **Auf Erzeugen klicken**: die Codes erscheinen sofort. Klicke auf einen Code, um ihn zu kopieren, oder nutze **Alle kopieren** / **Speichern** (Text, CSV für Excel oder alle QR-Codes als .zip).

Sonst ist nichts zu tun. ChaosDigits öffnet sich in der Sprache deines Systems (10 Sprachen, 🌐-Knopf oben links, die Wahl wird gespeichert) und bereitet seinen Zufall im Hintergrund vor.

Hinter den Karten schwimmen ein paar Fische aus ASCII-Zeichen (ein vom Code gezeichnetes Aquarium, ohne Bild). Für ein ruhiges Fenster: **Details → Effekte → Keine** (wird gespeichert), `python main.py --no-effects` oder `CHAOSDIGITS_EFFECTS=off`.

---

## 🧰 Die Vorlagen

| Vorlage | Präfix | Trennzeichen | Länge | Beispiel |
|---|---|---|---|---|
| Ziffern | (keins) | (keins) | 16 | `4821937560482193` |
| Gutschein | `PROMO` | `-` | 5 | `PROMO-7K3P9` |
| Lizenzschlüssel | (keins) | `-` | 20 | `7K3P9-QM4C2-HXR6T-WNF8J` |
| PIN-Code | (keins) | (keins) | 6 | `482193` |
| Buchstaben + Ziffern | (keins) | (keins) | 12 | `7K3P9QM4C2HX` |
| Merkbar | (keins) | `-` | 2 Wörter | `blue-tiger-4821` |
| QR-Ticket | `TICKET` | `-` | 10 | `TICKET-7K3P9-QM4C2` + sein QR-Code |

---

## 🏷️ Präfix, Trennzeichen, Länge

Der Hauptbildschirm hat 3 einfache Felder: **Präfix** (zum Beispiel `PROMO`), **Trennzeichen** (`-`, keins, Leerzeichen, `_` oder `.`) und **Länge**. Das Muster wird für dich gebaut: `PROMO` + `-` + 5 Zeichen = `PROMO-XXXXX`. Ersetze `PROMO` durch `SALE`, und alles passt sich an.

Rechts zeigt ein graues, kursives **Beispiel**, wie ein Code aussehen wird (`SALE-7K3P9`). Es behält dieselben Füllzeichen und wird vom Generator nie erzeugt.

Für Fortgeschrittene: **Optionen → Eigenes Muster** erlaubt, das Muster direkt einzugeben. Jedes `X` wird ein Zufallszeichen, jedes `#` eine Nummer, alles andere bleibt, wie es ist.

| Muster | Beispielergebnis |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `INV-XXXXXX` | `INV-3PK7MQ` |

Buchstaben sind Großbuchstaben, ohne `0`, `O`, `1` und `I`, um Verwechslungen zu vermeiden. Die Codes einer Erzeugung sind immer alle verschieden. Ein **Filter für peinliche Wörter** (standardmäßig an, in Optionen) entfernt Codes, die ein Schimpfwort bilden würden, auch mit Ziffern geschrieben (`0`=O, `1`=I, `3`=E, `4`=A, `5`=S).

---

## 🔢 Nummerierung

Jedes `#` wird eine fortlaufende Nummer: `LOT-####-XXXX` ergibt `LOT-0001-7MMV`, `LOT-0002-CPB5`… Die erste Nummer wählst du unter **Optionen → Beginnen bei** (Standard 1).

---

## 📱 QR-Codes

Jeder Code hat einen **QR**-Knopf: er zeigt einen großen QR-Code und **Als PNG speichern**. **Speichern → Alle QR-Codes als .zip** speichert alle auf einmal. Die Vorlage *QR-Ticket* zeigt den QR-Code direkt neben der Liste. QR-Encoder und PNG-Schreiber sind in reinem Python geschrieben (keine Bibliothek).

---

## 🧠 Merkbare Codes

Die Vorlage *Merkbar* liefert Codes wie `blue-tiger-4821`: 2 oder 3 einfache Wörter und 4 Ziffern, leicht am Telefon vorzulesen. Etwa 600 englische und 600 französische Wörter, einfach und harmlos ausgewählt; französische Wörter werden verwendet, wenn die Oberfläche auf Französisch ist.

---

## ✅ Einen Code prüfen

**Optionen → Prüfzeichen hinzufügen** hängt ein Zeichen an jeden Code an (`EKL-7K3P-F`). Es erkennt jeden Tippfehler in einem Zeichen und jede Vertauschung zweier Nachbarn. **Optionen → Code prüfen** antwortet ✅ gültig oder ❌ ungültig.

**Optionen → Nie einen bereits vergebenen Code wiederholen** führt ein kleines lokales Register (SQLite, in deinem Benutzerordner): bereits vergebene Codes kommen nie wieder, auch nach einem Neustart. **Register leeren** fragt vorher nach.

---

## 🧩 In deinem Projekt (Python)

Kopiere `chaosdigits.py` in dein Projekt: keine Installation, keine Abhängigkeit.

```python
from chaosdigits import code, codes, verify, qr_png
code("EKL-XXXX")                        # "EKL-7K3P"
codes("EKL-XXXX", 50)                   # 50 Codes, alle verschieden
codes("XXXXXX", 10, alphabet="digits")  # 10 PIN-Codes
codes("LOT-####-XXXX", 3, start=1)      # LOT-0001-…, LOT-0002-…, LOT-0003-…
codes(n=10, memorable=True)             # blue-tiger-4821, …
codes("EKL-XXXX", 5, check=True)        # EKL-7K3P-F, …
verify("EKL-7K3P-F")                    # True
qr_png("EKL-7K3P", "code.png")          # schreibt code.png und gibt die Bytes zurück
```

Weitere Optionen: `alphabet="digits"`, `"letters"` oder `"alnum"` (Standard), `safe=False` (ohne Wortfilter), `registry="codes.db"`, `words=3`, `lang="de"`. Bei einem Fehler bekommst du einen `ValueError` oder `TypeError` mit einer klaren Meldung in einem Satz.

---

## ⌨️ Kommandozeile

```bash
python chaosdigits.py "EKL-XXXX" -n 50
python chaosdigits.py "EKL-XXXX" -n 50 --json
python chaosdigits.py "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python chaosdigits.py --memorable -n 10
python chaosdigits.py --verify EKL-7K3P-F
python chaosdigits.py "TICKET-XXXXX" -n 20 --qr qr
```

Ein Code pro Zeile, sonst nichts, leicht in ein Skript einzubauen. Weitere Optionen: `--alphabet digits|letters|alnum`, `--start`, `--no-filter`, `--registry [DATEI]`, `--words 2|3`, `--lang de`, `--help`. Rückgabewert `0` bei Erfolg, `1` bei Fehler. `--csv` schreibt die Spalten Nummer, Code, Datum und Uhrzeit (UTF-8 mit BOM, wenn in eine Datei geschrieben, für Excel).

Als Befehl installieren: `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` (oder `pipx install …`), dann `chaosdigits "EKL-XXXX" -n 50`.

---

## 🐧 Linux und 🌐 `--web`

| Was du hast | Was du startest |
|---|---|
| Einen Desktop (Ubuntu, Fedora, Mint…) | `sudo apt install python3-tk`, `pip install customtkinter`, dann `python3 main.py` |
| Einen Desktop, ohne etwas zu installieren | die Datei **`ChaosDigits-linux`**: `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Eine VM oder einen Server ohne Bildschirm | `python3 chaosdigits.py --web` oder die Kommandozeile |
| Nur den Befehl | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` |

`python chaosdigits.py --web` startet einen kleinen Server **nur auf deinem Computer** (`127.0.0.1`) und öffnet deinen Browser: dieselben Vorlagen, dieselben Optionen, QR-Codes, CSV und .zip, in 10 Sprachen (Arabisch von rechts nach links). Alles steckt in `chaosdigits.py`: kein CDN, keine externe Datei. `--host 0.0.0.0` macht die Seite in deinem Netzwerk **ohne Passwort** sichtbar (eine Warnung wird angezeigt).

Unter Linux liest ChaosDigits 16 native Sensoren aus `/proc` und `/sys` (ohne root, ohne externen Befehl). Was fehlt, zeigt „Fehler“, und der Rest läuft weiter. `python chaosdigits.py --diagnostic` zeigt den Zustand jeder Quelle.

---

## 🤖 Einfach mit einer KI oder Automatisierung

Keine Oberfläche zu erraten: ein paar Funktionen, ein Befehl, ein Muster, eine Zahl. [`AGENTS.md`](AGENTS.md) erklärt alles in wenigen Zeilen. Sag deinem Assistenten einfach: „nutze chaosdigits.py mit codes("MEIN-PRAEFIX-XXXX", n)“.

---

## 🔬 Woher kommt der Zufall?

ChaosDigits liest die Sensoren deines Computers (Maus, Uhren, CPU-Jitter, Netzwerk, Fenster…): **33 Quellen** unter Windows, **24** unter Linux, **7** unter macOS. Jede Messung wird in **ASCII** umgewandelt, von einer **Mühle aus 27 mathematischen Formeln** durchgemischt und immer mit `os.urandom` vermengt. Die Zeichen werden **ohne Verzerrung** gezogen. Der Knopf **Details** listet die Quellen mit ihrem Zustand OK / Fehler. Nichts verlässt deinen Computer: Inhalt der Zwischenablage, Fenstertitel und getippte Tasten werden nie gelesen.

---

## ✅ Projektstand

- [x] 7 Vorlagen: Ziffern, Gutschein, Lizenzschlüssel, PIN-Code, Buchstaben + Ziffern, Merkbar, QR-Ticket
- [x] Felder Präfix, Trennzeichen und Länge mit einem grauen Live-Beispiel (wird nie erzeugt)
- [x] 10 Sprachen (en, fr, de, ar, ja, zh, ko, it, es, hi), 🌐-Menü, Systemsprache beim ersten Start
- [x] Filter für peinliche Wörter (en, fr, es, de, it, mit den Varianten 0/1/3/4/5)
- [x] QR-Codes in reinem Python, PNG pro Code, alle QR-Codes als .zip
- [x] Merkbare Codes (2 oder 3 Wörter + 4 Ziffern, Englisch und Französisch)
- [x] Prüfzeichen (Damm-Algorithmus) und „Code prüfen“
- [x] Nie einen Code wiederholen (lokales SQLite-Register)
- [x] Nummerierung mit `#` und „Beginnen bei“
- [x] CSV für Excel (Nummer, Code, Datum und Uhrzeit, UTF-8 mit BOM)
- [x] Dieselben Funktionen in `--web`, Arabisch von rechts nach links
- [x] Fenster zuerst sichtbar, Sensoren im Hintergrund, Maus alle 50 ms abgefragt
- [x] Bibliothek, Kommandozeile, `--diagnostic`, `pip`/`pipx`, `AGENTS.md`
- [x] CI unter Windows, Ubuntu, macOS und in einem Python-3.8-Container ohne tkinter, automatische Bildschirmfotos
- [ ] Durchsicht der Übersetzungen durch Muttersprachler (siehe [CONTRIBUTING.md](CONTRIBUTING.md))
- [ ] Layout von rechts nach links im Tk-Fenster für Arabisch (die `--web`-Seite hat es schon)
- [ ] Test der Quellen auf einem echten Windows-PC und einem echten Linux-Laptop
- [ ] Release mit `ChaosDigits.exe` und `ChaosDigits-linux` (+ SHA-256)

---

## 🛠️ Aus dem Quellcode

Python 3.8+ und eine einzige Abhängigkeit, nur für das Fenster (Engine, Kommandozeile und `--web` haben keine): `pip install customtkinter`, dann `python main.py`. Bauen: `build.bat` (Windows) oder `./build.sh` (Linux). Tests: `python tests/test_moulin.py`, `python tests/test_v3.py`, `python tests/test_v4.py`.

---

## 🙏 Danksagung und Lizenz

Erstellt von VortexLabs Arts. Das ASCII-Aquarium, der QR-Encoder, der PNG-Schreiber und die Wortlisten wurden für ChaosDigits geschrieben: kein fremder Code. Übersetzungen: siehe [CONTRIBUTING.md](CONTRIBUTING.md).

MIT-Lizenz: mach damit, was du willst!
