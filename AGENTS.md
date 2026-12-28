# ChaosDigits: guide for AI assistants

ChaosDigits generates **unique codes** from a **pattern**: each uppercase `X` becomes a random character, each `#` a running number, everything else is copied as is. Package `chaosdigits/` (Python 3.8+, Windows, Linux, macOS): no dependency, no window, no question, no internet. Every code comes from `os.urandom` (the `secrets` module) by default.

## Python
```python
from chaosdigits import code, codes, verify, qr_png, ecrire_xlsx, exemple, motif_simple
code("EKL-XXXX")                          # "EKL-7K3P"
codes("EKL-XXXX", 50)                     # list of 50 codes, all different
codes("XXXXXX", 10, alphabet="digits")    # 10 PIN codes
codes("LOT-####-XXXX", 3, start=1)        # ["LOT-0001-7MMV", "LOT-0002-CPB5", "LOT-0003-DRNE"]
codes(n=5, memorable=True, words=2)       # ["blue-tiger-4821", ...] (lang="fr" for French words)
codes("EKL-XXXX", 5, check=True)          # ["EKL-7K3P-F", ...] with a Damm check character
verify("EKL-7K3P-F")                      # True (same alphabet as the codes, default "alnum")
verify("VIP-blue-tiger-4821-2", memorable=True, prefix="VIP")  # memorable codes: every word must be in the word lists
ecrire_xlsx(codes("XXXXXX", 9, "digits"), "codes.xlsx")  # Excel file, codes stored as text (ecrire_csv for other programs)
qr_png("EKL-7K3P", "code.png")            # writes a PNG QR code, returns its bytes
motif_simple("PROMO", "-", 5)             # "PROMO-XXXXX" (prefix, separator, length)
exemple("PROMO-XXXXX")                    # "PROMO-7K3P9", fixed example, never generated
codes("EKL-XXXX", 5, mode="chaos")        # Chaos mode: computer sensors mixed with os.urandom
```
`codes(motif=None, n=1, alphabet="alnum", *, safe=True, check=False, registry=None, start=1, memorable=False, words=2, sep="-", lang=None, mode="secure")`
- `alphabet`: `"digits"`/`"chiffres"` (0-9), `"letters"`/`"lettres"` (A-Z without O and I) or `"alnum"` (default: 2-9 and A-Z without O and I).
- `safe=True` (default) filters embarrassing words (en, fr, es, de, it, also written with 0/1/3/4/5).
- `check=True`: no digit or letter is ignored, upper and lower case are the same letter. Always detected: a digit typed for another digit, two neighbouring digits swapped and, with `"alnum"`, a letter typed for another letter. Several mistakes in one code can be missed. Codes made with a check character by ChaosDigits 5.0.0 or older use another calculation: this version can call them invalid.
- `registry="codes.db"` (or `True` for the default file in the user data folder) never returns a code already given, across runs (SQLite).
- `memorable=True`: 2 or 3 words + 4 digits; `motif` then becomes an optional prefix.
- `lang`: language of error messages and memorable words (`en` default, `fr`, `de`, `ar`, `ja`, `zh`, `ko`, `it`, `es`, `hi`).
- `mode`: `"secure"` (default, `os.urandom` only, no sensor read, instant) or `"chaos"` (educational: sensors + 27-formula mill, mixed with `os.urandom(32)` in BLAKE2b, then an HMAC-DRBG; the security still comes from `os.urandom`).

## Command line
```bash
python -m chaosdigits "EKL-XXXX" -n 50          # one code per line, nothing else
python -m chaosdigits "EKL-XXXX" -n 50 --json   # JSON list
python -m chaosdigits "XXXXXX" -n 10 --alphabet digits -o codes.txt
python -m chaosdigits "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python -m chaosdigits "XXXXXX" -n 100 --alphabet digits --xlsx -o codes.xlsx
python -m chaosdigits --memorable -n 10 --words 3
python -m chaosdigits --verify EKL-7K3P-F       # prints valid/invalid, exit code 0/1
python -m chaosdigits --verify VIP-blue-tiger-4821-2 --memorable VIP   # memorable code (with its prefix)
python -m chaosdigits "TICKET-XXXXX" -n 20 --qr qr
python -m chaosdigits "EKL-XXXX" -n 5 --chaos   # Chaos mode
```
Other options: `--start N`, `--no-filter`, `--registry [FILE]`, `--lang LANG`, `--csv` (columns number, code, date and time; UTF-8 with BOM with `-o`; for other programs), `--xlsx` (Excel file, every code stored as text, needs `-o`).
Installed with `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` (or `pipx install ...`), the command is `chaosdigits`. `python chaosdigits.py ...` still works from the source folder.
`python -m chaosdigits --web` opens the same interface in the browser (local server on 127.0.0.1 only, stops with Ctrl+C); any other `--host` is refused unless `--allow-remote` is added, which then requires a random token in the URL. `--diagnostic` shows the Chaos mode sources.
Exit code 0 = success, 1 = error (one-sentence message on stderr, English unless `--lang`). Never an interactive prompt.

## Pattern examples
`EKL-XXXX` → `EKL-7K3P` · `PROMO-XXXX-XXXX` → `PROMO-9QM4-C2HX` · `XXXXX-XXXXX-XXXXX` → `4F7TK-9QMC2-HXP6R` · `INV-XXXXXX` → `INV-3PK7MQ` · `LOT-####-XXXX` → `LOT-0001-7MMV`

## Rules
- Every uppercase `X` is replaced, even in the prefix; lowercase `x` stays as is. `\X` and `\#` write a literal X or #.
- Codes from one call are always all different, and never equal to `exemple(motif)`.
- Pattern too short for `n` codes: `ValueError("Pattern too short for that many codes: add more X.")`.
- Every error is a `ValueError` or a `TypeError` with a clear one-sentence message.
- `import chaosdigits` loads neither ctypes nor tkinter (under 50 ms); the sensors are only imported with `mode="chaos"`.

## Do not
- Do not use it for passwords, encryption keys or secrets: use the `secrets` module or a password manager.
- Do not run `main.py` from a script: it is the graphical interface for humans.
