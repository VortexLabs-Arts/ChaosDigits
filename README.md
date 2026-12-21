🌐 **English** · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

# 🎲 ChaosDigits

> **Unique codes in one click**: promo codes, license keys, PIN codes, invitations, tickets, identifiers…
> Everything stays on your computer (Windows, Linux or macOS): no account, no remote server, no internet.

![The ChaosDigits window and its ASCII aquarium](docs/captures/fenetre-en-linux.png)

ChaosDigits is made for **promo codes, licenses, invitations, tickets and identifiers**. For **passwords**, use a password manager (Bitwarden, KeePass…).

| Language menu | Options | QR code |
|---|---|---|
| ![Language menu](docs/captures/menu-langue-linux.png) | ![Options panel](docs/captures/options-linux.png) | ![A QR code](docs/captures/qr-linux.png) |

| French | Japanese | `--web` in Arabic |
|---|---|---|
| ![Window in French](docs/captures/fenetre-fr-linux.png) | ![Window in Japanese](docs/captures/fenetre-ja-linux.png) | ![The --web page in Arabic](docs/captures/web-ar.png) |

---

## 🚀 How to use it in 3 steps

1. **Download**: get `ChaosDigits.exe` (Windows) or `ChaosDigits-linux` from the **Releases** tab, then double-click it.
2. **Pick a preset**: *Digits*, *Promo code*, *License key*, *PIN code*, *Letters + digits*, *Memorable* or *QR ticket*.
3. **Click Generate**: the codes appear at once. Click a code to copy it, or use **Copy all** / **Save** (text, Excel CSV, or all QR codes in a .zip).

Nothing else to do. ChaosDigits opens in your system's language (10 languages, 🌐 button at the top left, the choice is remembered) and prepares its randomness in the background.

Behind the cards swim a few fish made of ASCII characters (an aquarium drawn by the code, no image). For a still window: **Details → Effects → None** (remembered), `python main.py --no-effects`, or `CHAOSDIGITS_EFFECTS=off`.

---

## 🧰 The presets

| Preset | Prefix | Separator | Length | Example |
|---|---|---|---|---|
| Digits | (none) | (none) | 16 | `4821937560482193` |
| Promo code | `PROMO` | `-` | 5 | `PROMO-7K3P9` |
| License key | (none) | `-` | 20 | `7K3P9-QM4C2-HXR6T-WNF8J` |
| PIN code | (none) | (none) | 6 | `482193` |
| Letters + digits | (none) | (none) | 12 | `7K3P9QM4C2HX` |
| Memorable | (none) | `-` | 2 words | `blue-tiger-4821` |
| QR ticket | `TICKET` | `-` | 10 | `TICKET-7K3P9-QM4C2` + its QR code |

---

## 🏷️ Prefix, separator, length

The main screen has 3 simple fields: **Prefix** (for example `PROMO`), **Separator** (`-`, none, space, `_` or `.`) and **Length**. The pattern is built for you: `PROMO` + `-` + 5 characters = `PROMO-XXXXX`. Change `PROMO` to `SALE` and everything follows.

On the right, a grey italic **Example** shows what a code will look like (`SALE-7K3P9`). It keeps the same filler characters and is never produced by the generator.

Advanced users: **Options → Custom pattern** lets you type the pattern directly. Each `X` becomes a random character, each `#` a number, everything else stays as is.

| Pattern | Example result |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `INV-XXXXXX` | `INV-3PK7MQ` |

Letters are uppercase, without `0`, `O`, `1` or `I` to avoid confusion. Codes from one generation are always all different. An **embarrassing words filter** (on by default, in Options) removes codes that would spell a rude word, even written with digits (`0`=O, `1`=I, `3`=E, `4`=A, `5`=S).

---

## 🔢 Numbering

Each `#` becomes a running number: `LOT-####-XXXX` gives `LOT-0001-7MMV`, `LOT-0002-CPB5`… Choose the first number in **Options → Start at** (default 1).

---

## 📱 QR codes

Each code has a **QR** button: it shows a large QR code and **Save as PNG**. **Save → All QR codes in a .zip** saves them all at once. The *QR ticket* preset shows the QR code right next to the list. The QR encoder and the PNG writer are written in pure Python (no library).

---

## 🧠 Memorable codes

The *Memorable* preset gives codes like `blue-tiger-4821`: 2 or 3 simple words and 4 digits, easy to read out loud over the phone. About 600 English words and 600 French words, chosen to be simple and harmless; French words are used when the interface is in French.

---

## ✅ Check a code

**Options → Add a check character** adds one character at the end of each code (`EKL-7K3P-F`). It catches every typo on one character and every swap of two neighbours. **Options → Check a code** says ✅ valid or ❌ invalid.

**Options → Never repeat a code already given** keeps a small local registry (SQLite, in your user folder): codes already given never come back, even after a restart. **Clear the registry** asks for confirmation first.

---

## 🧩 In your project (Python)

Copy `chaosdigits.py` into your project: no install, no dependency.

```python
from chaosdigits import code, codes, verify, qr_png
code("EKL-XXXX")                        # "EKL-7K3P"
codes("EKL-XXXX", 50)                   # 50 codes, all different
codes("XXXXXX", 10, alphabet="digits")  # 10 PIN codes
codes("LOT-####-XXXX", 3, start=1)      # LOT-0001-…, LOT-0002-…, LOT-0003-…
codes(n=10, memorable=True)             # blue-tiger-4821, …
codes("EKL-XXXX", 5, check=True)        # EKL-7K3P-F, …
verify("EKL-7K3P-F")                    # True
qr_png("EKL-7K3P", "code.png")          # writes code.png, returns its bytes
```

Other options: `alphabet="digits"`, `"letters"` or `"alnum"` (default), `safe=False` (no word filter), `registry="codes.db"`, `words=3`, `lang="fr"`. On error you get a `ValueError` or a `TypeError` with a clear one-sentence message.

---

## ⌨️ Command line

```bash
python chaosdigits.py "EKL-XXXX" -n 50
python chaosdigits.py "EKL-XXXX" -n 50 --json
python chaosdigits.py "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python chaosdigits.py --memorable -n 10
python chaosdigits.py --verify EKL-7K3P-F
python chaosdigits.py "TICKET-XXXXX" -n 20 --qr qr
```

One code per line, nothing else, easy to plug into a script. Other options: `--alphabet digits|letters|alnum`, `--start`, `--no-filter`, `--registry [FILE]`, `--words 2|3`, `--lang fr`, `--help`. Exit code `0` on success, `1` on error. `--csv` writes the columns number, code, date and time (UTF-8 with BOM when written to a file, for Excel).

Install it as a command: `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` (or `pipx install …`), then `chaosdigits "EKL-XXXX" -n 50`.

---

## 🐧 Linux and 🌐 `--web`

| What you have | What you run |
|---|---|
| A desktop (Ubuntu, Fedora, Mint…) | `sudo apt install python3-tk`, `pip install customtkinter`, then `python3 main.py` |
| A desktop, without installing anything | the **`ChaosDigits-linux`** binary: `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| A VM or a server without a screen | `python3 chaosdigits.py --web` or the command line |
| Just the command | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` |

`python chaosdigits.py --web` starts a small server **on your computer only** (`127.0.0.1`) and opens your browser: same presets, same Options, QR codes, CSV and .zip, in 10 languages (Arabic right to left). Everything is inside `chaosdigits.py`: no CDN, no external file. `--host 0.0.0.0` makes the page visible on your network **without a password** (a warning is shown).

On Linux, ChaosDigits reads 16 native sensors from `/proc` and `/sys` (no root, no external command). Whatever is missing shows "Failed" and the rest goes on. `python chaosdigits.py --diagnostic` shows the state of every source.

---

## 🤖 Easy to use with an AI or an automation

No interface to guess: a few functions, one command, a pattern, a number. [`AGENTS.md`](AGENTS.md) explains everything in a few lines. Just tell your assistant: "use chaosdigits.py with codes("MY-PREFIX-XXXX", n)".

---

## 🔬 Where does the randomness come from?

ChaosDigits reads your computer's sensors (mouse, clocks, CPU jitter, network, windows…): **33 sources** on Windows, **24** on Linux, **7** on macOS. Each measure is turned into **ASCII**, stirred by a **mill of 27 mathematical formulas**, and always mixed with `os.urandom`. Characters are drawn **without bias**. The **Details** button lists the sources with their OK / Failed status. Nothing leaves your computer: clipboard content, window titles and typed keys are never read.

---

## ✅ Project progress

- [x] 7 presets: Digits, Promo code, License key, PIN code, Letters + digits, Memorable, QR ticket
- [x] Prefix, Separator and Length fields with a live grey Example (never produced)
- [x] 10 languages (en, fr, de, ar, ja, zh, ko, it, es, hi), 🌐 menu, system language at first launch
- [x] Embarrassing words filter (en, fr, es, de, it, with 0/1/3/4/5 variants)
- [x] QR codes in pure Python, PNG per code, all QR codes in a .zip
- [x] Memorable codes (2 or 3 words + 4 digits, English and French)
- [x] Check character (Damm algorithm) and "Check a code"
- [x] Never repeat a code (local SQLite registry)
- [x] Numbering with `#` and "Start at"
- [x] CSV for Excel (number, code, date and time, UTF-8 with BOM)
- [x] Same features in `--web`, Arabic right to left
- [x] Window shown first, sensors read in the background, mouse sampled every 50 ms
- [x] Library, command line, `--diagnostic`, `pip`/`pipx`, `AGENTS.md`
- [x] CI on Windows, Ubuntu, macOS and a Python 3.8 container without tkinter, automatic screenshots
- [ ] Native speakers' review of the translations (see [CONTRIBUTING.md](CONTRIBUTING.md))
- [ ] Right-to-left layout of the Tk window for Arabic (the `--web` page already is)
- [ ] Testing the sources on a real Windows PC and a real Linux laptop
- [ ] Release with `ChaosDigits.exe` and `ChaosDigits-linux` (+ SHA-256)

---

## 🛠️ From the source code

Python 3.8+ and one dependency, only for the window (the engine, the command line and `--web` have none): `pip install customtkinter`, then `python main.py`. Build: `build.bat` (Windows) or `./build.sh` (Linux). Tests: `python tests/test_moulin.py`, `python tests/test_v3.py`, `python tests/test_v4.py`.

---

## 🙏 Credits and license

Made by VortexLabs Arts. The ASCII aquarium, the QR encoder, the PNG writer and the word lists were written for ChaosDigits: no third-party code. Translations: see [CONTRIBUTING.md](CONTRIBUTING.md).

MIT license: do what you want with it!
