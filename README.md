# 🎲 ShintMikuji

Formerly ChaosDigits ([coming from version 5.0.0?](docs/releases/6.0.0.md#coming-from-version-500)). The new name comes from *omikuji*, the paper fortunes drawn at random in Japanese shrines.

> **Unique codes in one click**: promo codes, license keys, PIN codes, invitations, tickets, identifiers…
> **Secure by default** (`os.urandom`), instant, and everything stays on your computer: no account, no server, no internet.

ShintMikuji turns a pattern like `PROMO-XXXXX` into as many different codes as you need. It is a window (Windows, Linux), and a command, a page in your browser and a small Python library (Windows, Linux, macOS). An optional, educational **Chaos mode** shows the entropy of your computer's sensors.

| Light theme | Dark theme |
|---|---|
| ![The ShintMikuji window and its ASCII aquarium, light theme](docs/captures/fenetre-en-linux.png) | ![The same window, dark theme](docs/captures/fenetre-en-sombre-linux.png) |

| Options | QR code | Chaos mode (Details) |
|---|---|---|
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/captures/options-sombre-linux.png"><img alt="Options panel" src="docs/captures/options-linux.png"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/captures/qr-sombre-linux.png"><img alt="A QR code" src="docs/captures/qr-linux.png"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/captures/mode-chaos-sombre-linux.png"><img alt="Chaos mode in the Details panel" src="docs/captures/mode-chaos-linux.png"></picture> |

| French | Japanese | `--web` in Arabic |
|---|---|---|
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/captures/fenetre-fr-sombre-linux.png"><img alt="Window in French" src="docs/captures/fenetre-fr-linux.png"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/captures/fenetre-ja-sombre-linux.png"><img alt="Window in Japanese" src="docs/captures/fenetre-ja-linux.png"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/captures/web-ar-sombre.png"><img alt="The --web page in Arabic" src="docs/captures/web-ar.png"></picture> |

---

## 📦 Installation

> **Downloads**: [the latest version](https://github.com/VortexLabs-Arts/ShintMikuji/releases/latest), with the SHA-256 checksums of its files.

| You have | Do this |
|---|---|
| Windows | download `ShintMikuji.exe` from [Releases](https://github.com/VortexLabs-Arts/ShintMikuji/releases/latest) and double-click it. The file is not signed: if Windows shows a warning, click **More info**, then **Run anyway** |
| Linux with a desktop | download `ShintMikuji-linux` from [Releases](https://github.com/VortexLabs-Arts/ShintMikuji/releases/latest), then `chmod +x ShintMikuji-linux && ./ShintMikuji-linux` |
| Python 3.8+ (Windows, Linux, macOS) | `pipx install git+https://github.com/VortexLabs-Arts/ShintMikuji`, then `shintmikuji --web` (page in your browser) or `shintmikuji "EKL-XXXX" -n 10` (command) |
| A Python project | `pip install git+https://github.com/VortexLabs-Arts/ShintMikuji`, then [`from shintmikuji import codes`](#-library) |
| The source code | `pip install -r requirements.txt`, then `python main.py` (window) or `python -m shintmikuji` (command) |

On Linux, the window from source also needs `sudo apt install python3-tk`. The engine, the command and `--web` need nothing but Python.

On macOS, use the command or the web page: the window has never been tried on a Mac.

---

## 🚀 3 steps

1. **Open ShintMikuji**: it starts in your system's language (10 languages, 🌐 button, remembered).
2. **Pick a preset**: *Digits*, *Promo code*, *License key*, *PIN code*, *Letters + digits*, *Memorable* or *QR ticket*.
3. **Click Generate**: the codes appear at once. Click a code to copy it, or use **Copy all** / **Save** (text, Excel, CSV, all QR codes in a .zip).

---

## 🏷️ Prefix, separator, length

Three fields build the pattern for you: **Prefix** `PROMO` + **Separator** `-` + **Length** 5 = `PROMO-XXXXX`. The grey **Example** on the right (`PROMO-7K3P9`) shows the shape of a code and is never generated.

In a custom pattern (**Options**), each `X` becomes a random character, each `#` a running number, everything else stays as is:

| Pattern | Example |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `LOT-####-XXXX` | `LOT-0001-7MMV` |

---

## ✨ Features

- **7 presets** and a custom pattern, letters without `0`, `O`, `1` or `I` to avoid confusion.
- **All different**: codes from one generation never repeat; the option **Never repeat a code already given** (or `--registry`) remembers them in a file on your computer, the registry, even after a restart.
- **Embarrassing words filter** (en, fr, es, de, it, also written with `0`/`1`/`3`/`4`/`5`), on by default.
- **Check character** (Damm algorithm): with letters + digits, it always catches one digit typed for another, one letter typed for another and two neighbouring digits swapped; **Check a code** says ✅ or ❌ ([what it catches](#-check-character)).
- **Numbering** with `#` and *Start at*.
- **Memorable codes** like `blue-tiger-4821` (English or French words).
- **QR codes** in pure Python: PNG per code, or all of them in a .zip.
- **Excel file** (.xlsx) where every code is stored as text: `004821` keeps its zeros, 16-digit codes keep every digit.
- **CSV for other programs** (number, code, date and time, UTF-8 with BOM): the exact codes. To open codes in a spreadsheet, use the Excel file: a spreadsheet turns the digits of a CSV into numbers.
- **10 languages**: English, French, German, Arabic (right to left on the web page), Japanese, Chinese, Korean, Italian, Spanish, Hindi.
- **Light and dark themes**: the window and the page follow your system; **Details → Theme** keeps the one you choose.
- **ASCII aquarium** behind the cards; **Details → Effects → None** for a still window (or `--no-effects`), the mouse wheel scrolls the lists.

---

## ✅ Check character

`check=True`, `--check` or **Add a check character** ends each code with one more character. Every digit and every letter of the code counts, prefix and number included; upper and lower case are the same letter, and separators are ignored. The tests try every possible pair of characters:

| Codes made with | Always caught | Can be missed |
|---|---|---|
| Letters + digits | a digit typed for another digit, a letter for another letter, two neighbouring digits or letters swapped | a digit and a letter mixed up in 4 pairs: `0`/`K`, `1`/`M`, `5`/`I`, `7`/`O` |
| Letters | a digit typed for another digit, two neighbouring digits swapped, a letter for another letter or two neighbouring letters swapped, except `K`/`O` and `M`/`I` | those 2 pairs, and one letter for each digit |
| Digits | a digit typed for another digit, two neighbouring digits swapped | in a prefix, 22 pairs of letters out of 325, and 2 or 3 letters for each digit |
| Memorable words | a word that is not in the word lists and, when the words are separated, one wrong letter, one wrong digit, two neighbouring letters or digits swapped | with the separator *none*, a wrong letter that makes other known words |

A single character cannot catch everything: codes with several mistakes can still look valid. For memorable codes, give the prefix too: `verify("VIP-blue-tiger-4821-2", memorable=True, prefix="VIP")`.

Codes made with a check character by version 5.0.0 or older use another calculation: this version can call them invalid.

---

## 🧩 Library

```python
from shintmikuji import code, codes, verify, qr_png
codes("EKL-XXXX", 50)   # 50 codes, all different
```

Options: `alphabet="digits"|"letters"|"alnum"`, `check=True`, `start=1`, `memorable=True`, `words=3`, `registry="codes.db"`, `safe=False`, `lang="fr"`, `mode="chaos"`. Errors are a `ValueError` or a `TypeError` with a one-sentence message.

---

## ⌨️ Command line

```bash
shintmikuji "EKL-XXXX" -n 50
shintmikuji "LOT-####-XXXX" -n 100 --check --xlsx -o codes.xlsx
shintmikuji --memorable -n 10
shintmikuji --verify EKL-7K3P-F
shintmikuji "TICKET-XXXXX" -n 20 --qr qr
```

One code per line, nothing else. Other options: `--json`, `--csv`, `--alphabet digits|letters|alnum`, `--start N`, `--no-filter`, `--registry [FILE]`, `--words 2|3`, `--lang fr`, `--chaos`, `--help`. Exit code `0` on success, `1` on error. From the source code, without installing, write `python -m shintmikuji` instead of `shintmikuji`.

---

## 🌐 Web mode

`shintmikuji --web` opens the same interface in your browser, served by your own computer on `127.0.0.1` only (stop it with Ctrl+C): presets, Options, QR codes, Excel, CSV, .zip, 10 languages. Everything is inside the package: no CDN, no external file.

Any other `--host` is refused. To open it to your network on purpose: `--host 0.0.0.0 --allow-remote`. A random token is then required in the address, a warning is shown, Chaos mode is off, and the registry cannot be cleared from that page. The address travels over plain HTTP: people on the same network can read it, so use it on a network you trust.

---

## 🌀 Chaos mode

Tick **Chaos mode** in **Details** (window or web page), use `--chaos` or `mode="chaos"`. ShintMikuji then reads your computer's sensors (mouse, clocks, CPU jitter, network, disks…: 33 sources on Windows, 24 on Linux, 7 on macOS), turns each measure into ASCII, stirs it in a mill of 27 mathematical formulas and lists the sources with their OK / Failed status. `shintmikuji --diagnostic` shows the same in the terminal.

**Chaos mode is educational: it shows your PC's entropy, but the security comes from `os.urandom`.** The result of the sensors and the mill is always mixed with `os.urandom(32)` in BLAKE2b, then the characters are drawn by an HMAC-DRBG (SHA-256) seeded with that mix and refreshed with `os.urandom` on every generation. Without Chaos mode, no sensor is read at all.

---

## 🤖 Use with an AI

No interface to guess: a pattern, a number, one function or one command. [`AGENTS.md`](AGENTS.md) explains it in a few lines. Tell your assistant: "use `codes("MY-PREFIX-XXXX", n)` from shintmikuji".

---

## 🔒 Security

- Every code comes from `os.urandom` (the `secrets` module), drawn **without bias** (rejection sampling).
- Nothing leaves your computer. The web mode listens on `127.0.0.1` only unless you add `--allow-remote` (then with a token).
- Chaos mode never reads what the clipboard contains, window titles or which keys you type. On Windows it reads only clipboard metadata: its change counter, how many formats it holds and which common types are present. Mouse movements, wheel turns and the rhythm of key presses are kept in memory for a few seconds, and only while Chaos mode is on.
- ShintMikuji is for codes, **not for passwords or encryption keys**: use a password manager (Bitwarden, KeePass…) or the `secrets` module.

---

## 📄 License and credits

MIT license: do what you want with it. Made by VortexLabs Arts. The ASCII aquarium, the QR encoder, the PNG writer and the word lists were written for ShintMikuji: no third-party code. Translations, contributions and tests: [CONTRIBUTING.md](CONTRIBUTING.md). To build the program yourself: `build.bat` (Windows) or `./build.sh` (Linux).
