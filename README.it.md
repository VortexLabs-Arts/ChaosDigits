🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · **Italiano** · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *Questa traduzione può contenere errori: il riferimento è il [README in inglese](README.md). Le correzioni sono benvenute ([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **Codici unici con un clic**: codici promo, chiavi di licenza, codici PIN, inviti, biglietti, identificativi…
> **Sicuro per impostazione predefinita** (`os.urandom`), istantaneo, e tutto resta sul tuo computer: niente account, niente server, niente internet.

ChaosDigits trasforma un modello come `PROMO-XXXXX` in tutti i codici diversi che ti servono. È una finestra (Windows, Linux, macOS), un comando, una pagina nel browser e una piccola libreria Python. Una **Modalità Caos** facoltativa e didattica mostra l'entropia dei sensori del tuo computer.

![La finestra di ChaosDigits e il suo acquario ASCII](docs/captures/fenetre-en-linux.png)

| Opzioni | Codice QR | Modalità Caos (Dettagli) |
|---|---|---|
| ![Pannello Opzioni](docs/captures/options-linux.png) | ![Un codice QR](docs/captures/qr-linux.png) | ![La Modalità Caos nel pannello Dettagli](docs/captures/mode-chaos-linux.png) |

| Francese | Giapponese | `--web` in arabo |
|---|---|---|
| ![Finestra in francese](docs/captures/fenetre-fr-linux.png) | ![Finestra in giapponese](docs/captures/fenetre-ja-linux.png) | ![La pagina --web in arabo](docs/captures/web-ar.png) |

---

## 📦 Installazione

> ⚠️ **Versione preliminare**: i download nella scheda **Releases** sono contrassegnati come *Pre-release*. Superano i test automatici, ma possono ancora contenere bug. Ogni versione riporta le impronte SHA-256 dei suoi file.

| Hai | Fai così |
|---|---|
| Windows | scarica `ChaosDigits.exe` dalla scheda **Releases** e fai doppio clic |
| Linux con un desktop | scarica `ChaosDigits-linux`, poi `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Python 3.8+ (qualsiasi sistema) | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` (o `pip install …`), poi `chaosdigits "EKL-XXXX" -n 10` |
| Il codice sorgente | `pip install customtkinter`, poi `python main.py` (finestra) o `python -m chaosdigits` (comando) |

Su Linux, la finestra avviata dal codice sorgente richiede anche `sudo apt install python3-tk`. Il motore, il comando e `--web` hanno bisogno solo di Python.

---

## 🚀 3 passi

1. **Apri ChaosDigits**: parte nella lingua del tuo sistema (10 lingue, pulsante 🌐, scelta ricordata).
2. **Scegli un modello**: *Cifre*, *Codice promo*, *Chiave di licenza*, *Codice PIN*, *Lettere + cifre*, *Facile da ricordare* o *Biglietto QR*.
3. **Clicca su Genera**: i codici compaiono subito. Clicca su un codice per copiarlo, o usa **Copia tutto** / **Salva** (testo, CSV per Excel, tutti i QR in un .zip).

---

## 🏷️ Prefisso, separatore, lunghezza

Tre campi costruiscono il modello per te: **Prefisso** `PROMO` + **Separatore** `-` + **Lunghezza** 5 = `PROMO-XXXXX`. L'**Esempio** grigio a destra (`PROMO-7K3P9`) mostra la forma di un codice e non viene mai generato.

In un modello personalizzato (**Opzioni**), ogni `X` diventa un carattere casuale, ogni `#` un numero progressivo, tutto il resto resta com'è:

| Modello | Esempio |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `LOT-####-XXXX` | `LOT-0001-7MMV` |

---

## ✨ Funzionalità

- **7 modelli** e un modello personalizzato, lettere senza `0`, `O`, `1` o `I` per evitare confusione.
- **Tutti diversi**: i codici di una generazione non si ripetono mai; il **registro** facoltativo (SQLite locale) non dà mai due volte lo stesso codice, anche dopo un riavvio.
- **Filtro delle parole imbarazzanti** (en, fr, es, de, it, anche scritte con `0`/`1`/`3`/`4`/`5`), attivo per impostazione predefinita.
- **Carattere di controllo** (algoritmo di Damm): rileva ogni errore di battitura su un carattere e ogni scambio di due vicini; **Verifica un codice** risponde ✅ o ❌.
- **Numerazione** con `#` e *Inizia da*.
- **Codici facili da ricordare** come `blue-tiger-4821` (parole inglesi o francesi).
- **Codici QR** in Python puro: un PNG per codice, o tutti in un .zip.
- **CSV per Excel** (numero, codice, data e ora, UTF-8 con BOM).
- **10 lingue**: inglese, francese, tedesco, arabo (da destra a sinistra nella pagina web), giapponese, cinese, coreano, italiano, spagnolo, hindi.
- **Acquario ASCII** dietro le schede; **Dettagli → Effetti → Nessuno** per una finestra immobile (o `--no-effects`), la rotellina del mouse scorre gli elenchi.

---

## 🧩 Libreria

```python
from chaosdigits import code, codes, verify, qr_png
codes("EKL-XXXX", 50)   # 50 codici, tutti diversi
```

Opzioni: `alphabet="digits"|"letters"|"alnum"`, `check=True`, `start=1`, `memorable=True`, `words=3`, `registry="codes.db"`, `safe=False`, `lang="it"`, `mode="chaos"`. Gli errori sono un `ValueError` o un `TypeError` con un messaggio di una frase.

---

## ⌨️ Riga di comando

```bash
python -m chaosdigits "EKL-XXXX" -n 50
python -m chaosdigits "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python -m chaosdigits --memorable -n 10
python -m chaosdigits --verify EKL-7K3P-F
python -m chaosdigits "TICKET-XXXXX" -n 20 --qr qr
```

Un codice per riga, nient'altro. Altre opzioni: `--json`, `--alphabet digits|letters|alnum`, `--start N`, `--no-filter`, `--registry [FILE]`, `--words 2|3`, `--lang it`, `--chaos`, `--help`. Codice di uscita `0` in caso di successo, `1` in caso di errore. Installato con pip/pipx, il comando si chiama semplicemente `chaosdigits`.

---

## 🌐 Modalità web

`python -m chaosdigits --web` apre la stessa interfaccia nel browser, servita dal tuo computer solo su `127.0.0.1` (si ferma con Ctrl+C): modelli, Opzioni, codici QR, CSV, .zip, 10 lingue. Tutto è dentro il pacchetto: niente CDN, nessun file esterno.

Ogni altro `--host` viene rifiutato. Per aprirla di proposito alla tua rete: `--host 0.0.0.0 --allow-remote`. In quel caso serve un token casuale nell'indirizzo, compare un avviso e la Modalità Caos è disattivata per i visitatori remoti.

---

## 🌀 Modalità Caos

Spunta **Modalità Caos** in **Dettagli** (finestra o pagina web), oppure usa `--chaos` o `mode="chaos"`. ChaosDigits legge allora i sensori del tuo computer (mouse, orologi, jitter della CPU, rete, dischi…: 33 fonti su Windows, 24 su Linux, 7 su macOS), trasforma ogni misura in ASCII, la mescola in un mulino di 27 formule matematiche ed elenca le fonti con il loro stato OK / Errore. `python -m chaosdigits --diagnostic` mostra lo stesso nel terminale.

**La Modalità Caos è didattica: mostra l'entropia del tuo PC, ma la sicurezza viene da `os.urandom`.** Il risultato dei sensori e del mulino è sempre mescolato con `os.urandom(32)` in BLAKE2b, poi i caratteri vengono estratti da un HMAC-DRBG (SHA-256) inizializzato con questa miscela e rinfrescato con `os.urandom` a ogni generazione. Senza Modalità Caos non viene letto alcun sensore.

---

## 🤖 Uso con un'IA

Nessuna interfaccia da indovinare: un modello, un numero, una funzione o un comando. [`AGENTS.md`](AGENTS.md) spiega tutto in poche righe. Di' al tuo assistente: "usa `codes("MIO-PREFISSO-XXXX", n)` di chaosdigits".

---

## 🔒 Sicurezza

- Ogni codice viene da `os.urandom` (modulo `secrets`), estratto **senza distorsioni** (campionamento per rifiuto).
- Niente lascia il tuo computer. La modalità web ascolta solo su `127.0.0.1`, a meno che tu non aggiunga `--allow-remote` (e allora con un token).
- La Modalità Caos non legge mai gli appunti, i titoli delle finestre o i tasti digitati.
- ChaosDigits serve per i codici, **non per password o chiavi di cifratura**: usa un gestore di password (Bitwarden, KeePass…) o il modulo `secrets`.

---

## 📄 Licenza e crediti

Licenza MIT: fanne ciò che vuoi. Realizzato da VortexLabs Arts. L'acquario ASCII, l'encoder QR, lo scrittore PNG e gli elenchi di parole sono stati scritti per ChaosDigits: nessun codice di terzi. Traduzioni e contributi: [CONTRIBUTING.md](CONTRIBUTING.md). Test: `python tests/test_v5.py` (e `test_moulin.py`, `test_v3.py`, `test_v4.py`); build: `build.bat` (Windows) o `./build.sh` (Linux).
