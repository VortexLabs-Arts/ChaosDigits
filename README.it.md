🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · **Italiano** · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *Questa traduzione può contenere errori: il riferimento è il [README in inglese](README.md). Le correzioni sono benvenute ([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **Codici unici con un clic**: codici promo, chiavi di licenza, codici PIN, inviti, biglietti, identificativi…
> Tutto resta sul tuo computer (Windows, Linux o macOS): nessun account, nessun server remoto, niente internet.

![La finestra di ChaosDigits e il suo acquario ASCII](docs/captures/fenetre-en-linux.png)

ChaosDigits è fatto per **codici promo, licenze, inviti, biglietti e identificativi**. Per le **password**, usa un gestore di password (Bitwarden, KeePass…).

| Menu delle lingue | Opzioni | Codice QR |
|---|---|---|
| ![Menu delle lingue](docs/captures/menu-langue-linux.png) | ![Pannello Opzioni](docs/captures/options-linux.png) | ![Un codice QR](docs/captures/qr-linux.png) |

| Francese | Giapponese | `--web` in arabo |
|---|---|---|
| ![Finestra in francese](docs/captures/fenetre-fr-linux.png) | ![Finestra in giapponese](docs/captures/fenetre-ja-linux.png) | ![La pagina --web in arabo](docs/captures/web-ar.png) |

---

## 🚀 Come usarlo in 3 passi

1. **Scaricare**: prendi `ChaosDigits.exe` (Windows) o `ChaosDigits-linux` nella scheda **Releases**, poi fai doppio clic.
2. **Scegliere un modello**: *Cifre*, *Codice promo*, *Chiave di licenza*, *Codice PIN*, *Lettere + cifre*, *Facile da ricordare* o *Biglietto QR*.
3. **Cliccare su Genera**: i codici compaiono subito. Clicca su un codice per copiarlo, o usa **Copia tutto** / **Salva** (testo, CSV per Excel, o tutti i QR in un .zip).

Non c'è altro da fare. ChaosDigits si apre nella lingua del tuo sistema (10 lingue, pulsante 🌐 in alto a sinistra, la scelta viene ricordata) e prepara la sua casualità in sottofondo.

Dietro le schede nuotano alcuni pesci fatti di caratteri ASCII (un acquario disegnato dal codice, senza immagini). Per una finestra ferma: **Dettagli → Effetti → Nessuno** (ricordato), `python main.py --no-effects` o `CHAOSDIGITS_EFFECTS=off`.

---

## 🧰 I modelli

| Modello | Prefisso | Separatore | Lunghezza | Esempio |
|---|---|---|---|---|
| Cifre | (nessuno) | (nessuno) | 16 | `4821937560482193` |
| Codice promo | `PROMO` | `-` | 5 | `PROMO-7K3P9` |
| Chiave di licenza | (nessuno) | `-` | 20 | `7K3P9-QM4C2-HXR6T-WNF8J` |
| Codice PIN | (nessuno) | (nessuno) | 6 | `482193` |
| Lettere + cifre | (nessuno) | (nessuno) | 12 | `7K3P9QM4C2HX` |
| Facile da ricordare | (nessuno) | `-` | 2 parole | `blue-tiger-4821` |
| Biglietto QR | `TICKET` | `-` | 10 | `TICKET-7K3P9-QM4C2` + il suo codice QR |

---

## 🏷️ Prefisso, separatore, lunghezza

La schermata principale ha 3 campi semplici: **Prefisso** (per esempio `PROMO`), **Separatore** (`-`, nessuno, spazio, `_` o `.`) e **Lunghezza**. Il modello si costruisce da solo: `PROMO` + `-` + 5 caratteri = `PROMO-XXXXX`. Sostituisci `PROMO` con `SALDI` e tutto si aggiorna.

A destra, un **Esempio** in grigio corsivo mostra come sarà un codice (`SALDI-7K3P9`). Mantiene gli stessi caratteri di riempimento e il generatore non lo produce mai.

Utenti esperti: **Opzioni → Modello personalizzato** permette di scrivere il modello direttamente. Ogni `X` diventa un carattere casuale, ogni `#` un numero, tutto il resto resta com'è.

| Modello | Risultato di esempio |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `INV-XXXXXX` | `INV-3PK7MQ` |

Le lettere sono maiuscole, senza `0`, `O`, `1` né `I` per evitare confusione. I codici di una stessa generazione sono sempre tutti diversi. Un **filtro delle parole imbarazzanti** (attivo per impostazione predefinita, in Opzioni) scarta i codici che formerebbero una parolaccia, anche scritta con cifre (`0`=O, `1`=I, `3`=E, `4`=A, `5`=S).

---

## 🔢 Numerazione

Ogni `#` diventa un numero progressivo: `LOT-####-XXXX` dà `LOT-0001-7MMV`, `LOT-0002-CPB5`… Scegli il primo numero in **Opzioni → Inizia da** (1 predefinito).

---

## 📱 Codici QR

Ogni codice ha un pulsante **QR**: mostra un grande codice QR e **Salva come PNG**. **Salva → Tutti i QR in un .zip** li salva tutti in una volta. Il modello *Biglietto QR* mostra il codice QR accanto alla lista. Il codificatore QR e la scrittura PNG sono scritti in Python puro (nessuna libreria).

---

## 🧠 Codici facili da ricordare

Il modello *Facile da ricordare* dà codici come `blue-tiger-4821`: 2 o 3 parole semplici e 4 cifre, facili da dettare al telefono. Circa 600 parole inglesi e 600 francesi, scelte semplici e innocue; le parole francesi si usano quando l'interfaccia è in francese.

---

## ✅ Verificare un codice

**Opzioni → Aggiungi un carattere di controllo** aggiunge un carattere alla fine di ogni codice (`EKL-7K3P-F`). Rileva ogni errore di battitura su un carattere e ogni scambio di due vicini. **Opzioni → Verifica un codice** risponde ✅ valido o ❌ non valido.

**Opzioni → Non ripetere mai un codice già dato** tiene un piccolo registro locale (SQLite, nella tua cartella utente): i codici già dati non tornano mai, nemmeno dopo un riavvio. **Svuota il registro** chiede prima una conferma.

---

## 🧩 Nel tuo progetto (Python)

Copia `chaosdigits.py` nel tuo progetto: nessuna installazione, nessuna dipendenza.

```python
from chaosdigits import code, codes, verify, qr_png
code("EKL-XXXX")                        # "EKL-7K3P"
codes("EKL-XXXX", 50)                   # 50 codici, tutti diversi
codes("XXXXXX", 10, alphabet="digits")  # 10 codici PIN
codes("LOT-####-XXXX", 3, start=1)      # LOT-0001-…, LOT-0002-…, LOT-0003-…
codes(n=10, memorable=True)             # blue-tiger-4821, …
codes("EKL-XXXX", 5, check=True)        # EKL-7K3P-F, …
verify("EKL-7K3P-F")                    # True
qr_png("EKL-7K3P", "code.png")          # scrive code.png e restituisce i suoi byte
```

Altre opzioni: `alphabet="digits"`, `"letters"` o `"alnum"` (predefinito), `safe=False` (senza filtro di parole), `registry="codes.db"`, `words=3`, `lang="it"`. In caso di errore ricevi un `ValueError` o un `TypeError` con un messaggio chiaro di una frase.

---

## ⌨️ Riga di comando

```bash
python chaosdigits.py "EKL-XXXX" -n 50
python chaosdigits.py "EKL-XXXX" -n 50 --json
python chaosdigits.py "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python chaosdigits.py --memorable -n 10
python chaosdigits.py --verify EKL-7K3P-F
python chaosdigits.py "TICKET-XXXXX" -n 20 --qr qr
```

Un codice per riga, nient'altro, facile da usare in uno script. Altre opzioni: `--alphabet digits|letters|alnum`, `--start`, `--no-filter`, `--registry [FILE]`, `--words 2|3`, `--lang it`, `--help`. Codice di uscita `0` se tutto va bene, `1` in caso di errore. `--csv` scrive le colonne numero, codice, data e ora (UTF-8 con BOM quando scritto in un file, per Excel).

Installarlo come comando: `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` (o `pipx install …`), poi `chaosdigits "EKL-XXXX" -n 50`.

---

## 🐧 Linux e 🌐 `--web`

| Cosa hai | Cosa lanci |
|---|---|
| Un desktop (Ubuntu, Fedora, Mint…) | `sudo apt install python3-tk`, `pip install customtkinter`, poi `python3 main.py` |
| Un desktop, senza installare nulla | il binario **`ChaosDigits-linux`**: `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Una VM o un server senza schermo | `python3 chaosdigits.py --web` o la riga di comando |
| Solo il comando | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` |

`python chaosdigits.py --web` avvia un piccolo server **solo sul tuo computer** (`127.0.0.1`) e apre il browser: stessi modelli, stesse Opzioni, codici QR, CSV e .zip, in 10 lingue (l'arabo da destra a sinistra). Tutto è dentro `chaosdigits.py`: nessun CDN, nessun file esterno. `--host 0.0.0.0` rende la pagina visibile sulla tua rete **senza password** (viene mostrato un avviso).

Su Linux, ChaosDigits legge 16 sensori nativi da `/proc` e `/sys` (senza root, senza comandi esterni). Ciò che manca mostra «Errore» e il resto continua. `python chaosdigits.py --diagnostic` mostra lo stato di ogni fonte.

---

## 🤖 Facile da usare con un'IA o un'automazione

Nessuna interfaccia da indovinare: poche funzioni, un comando, un modello, un numero. [`AGENTS.md`](AGENTS.md) spiega tutto in poche righe. Di' semplicemente al tuo assistente: «usa chaosdigits.py con codes("MIO-PREFISSO-XXXX", n)».

---

## 🔬 Da dove viene la casualità?

ChaosDigits legge i sensori del tuo computer (mouse, orologi, jitter della CPU, rete, finestre…): **33 fonti** su Windows, **24** su Linux, **7** su macOS. Ogni misura viene convertita in **ASCII**, rimescolata da un **mulino di 27 formule matematiche** e sempre unita a `os.urandom`. I caratteri sono estratti **senza distorsioni**. Il pulsante **Dettagli** elenca le fonti con il loro stato OK / Errore. Niente esce dal tuo computer: il contenuto degli appunti, i titoli delle finestre e i tasti premuti non vengono mai letti.

---

## ✅ Avanzamento del progetto

- [x] 7 modelli: Cifre, Codice promo, Chiave di licenza, Codice PIN, Lettere + cifre, Facile da ricordare, Biglietto QR
- [x] Campi Prefisso, Separatore e Lunghezza con un Esempio grigio in diretta (mai prodotto)
- [x] 10 lingue (en, fr, de, ar, ja, zh, ko, it, es, hi), menu 🌐, lingua del sistema al primo avvio
- [x] Filtro delle parole imbarazzanti (en, fr, es, de, it, con le varianti 0/1/3/4/5)
- [x] Codici QR in Python puro, PNG per codice, tutti i QR in un .zip
- [x] Codici facili da ricordare (2 o 3 parole + 4 cifre, inglese e francese)
- [x] Carattere di controllo (algoritmo di Damm) e «Verifica un codice»
- [x] Non ripetere mai un codice (registro SQLite locale)
- [x] Numerazione con `#` e «Inizia da»
- [x] CSV per Excel (numero, codice, data e ora, UTF-8 con BOM)
- [x] Le stesse funzioni in `--web`, l'arabo da destra a sinistra
- [x] Finestra mostrata subito, sensori letti in sottofondo, mouse letto ogni 50 ms
- [x] Libreria, riga di comando, `--diagnostic`, `pip`/`pipx`, `AGENTS.md`
- [x] CI su Windows, Ubuntu, macOS e un container Python 3.8 senza tkinter, schermate automatiche
- [ ] Revisione delle traduzioni da parte di madrelingua (vedi [CONTRIBUTING.md](CONTRIBUTING.md))
- [ ] Impaginazione da destra a sinistra della finestra Tk per l'arabo (la pagina `--web` lo è già)
- [ ] Prova delle fonti su un vero PC Windows e un vero portatile Linux
- [ ] Release con `ChaosDigits.exe` e `ChaosDigits-linux` (+ SHA-256)

---

## 🛠️ Dal codice sorgente

Python 3.8+ e una sola dipendenza, solo per la finestra (il motore, la riga di comando e `--web` non ne hanno): `pip install customtkinter`, poi `python main.py`. Compilare: `build.bat` (Windows) o `./build.sh` (Linux). Test: `python tests/test_moulin.py`, `python tests/test_v3.py`, `python tests/test_v4.py`.

---

## 🙏 Crediti e licenza

Creato da VortexLabs Arts. L'acquario ASCII, il codificatore QR, la scrittura PNG e gli elenchi di parole sono stati scritti per ChaosDigits: nessun codice di terzi. Traduzioni: vedi [CONTRIBUTING.md](CONTRIBUTING.md).

Licenza MIT: fanne ciò che vuoi!
