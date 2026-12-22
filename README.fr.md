🌐 [English](README.md) · **Français** · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *Cette traduction peut contenir des erreurs : le [README anglais](README.md) fait référence. Les corrections sont les bienvenues ([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **Des codes uniques en un clic** : codes promo, clés de licence, codes PIN, invitations, billets, identifiants…
> **Sûr par défaut** (`os.urandom`), instantané, et tout reste sur ton ordinateur : pas de compte, pas de serveur, pas d'internet.

ChaosDigits transforme un motif comme `PROMO-XXXXX` en autant de codes différents que tu veux. C'est une fenêtre (Windows, Linux, macOS), une commande, une page dans ton navigateur et une petite bibliothèque Python. Un **Mode Chaos** facultatif et pédagogique montre l'entropie des capteurs de ton ordinateur.

![La fenêtre ChaosDigits et son aquarium ASCII](docs/captures/fenetre-fr-linux.png)

| Options | QR code | Mode Chaos (Détails) |
|---|---|---|
| ![Panneau Options](docs/captures/options-linux.png) | ![Un QR code](docs/captures/qr-linux.png) | ![Le Mode Chaos dans le panneau Détails](docs/captures/mode-chaos-linux.png) |

| Anglais | Japonais | `--web` en arabe |
|---|---|---|
| ![Fenêtre en anglais](docs/captures/fenetre-en-linux.png) | ![Fenêtre en japonais](docs/captures/fenetre-ja-linux.png) | ![La page --web en arabe](docs/captures/web-ar.png) |

---

## 📦 Installation

> ⚠️ **Pré-version** : les téléchargements de l'onglet **Releases** sont marqués *Pre-release*. Ils passent les tests automatiques, mais peuvent encore contenir des bugs. Chaque version donne les empreintes SHA-256 de ses fichiers.

| Tu as | Fais ceci |
|---|---|
| Windows | télécharge `ChaosDigits.exe` dans l'onglet **Releases** et double-clique dessus |
| Linux avec un bureau | télécharge `ChaosDigits-linux`, puis `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Python 3.8+ (tout système) | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` (ou `pip install …`), puis `chaosdigits "EKL-XXXX" -n 10` |
| Le code source | `pip install customtkinter`, puis `python main.py` (fenêtre) ou `python -m chaosdigits` (commande) |

Sous Linux, la fenêtre lancée depuis le code source demande aussi `sudo apt install python3-tk`. Le moteur, la commande et `--web` n'ont besoin que de Python.

---

## 🚀 3 étapes

1. **Ouvre ChaosDigits** : il démarre dans la langue de ton système (10 langues, bouton 🌐, choix mémorisé).
2. **Choisis un preset** : *Chiffres*, *Code promo*, *Clé de licence*, *Code PIN*, *Lettres + chiffres*, *Mémorisable* ou *Billet QR*.
3. **Clique sur Générer** : les codes apparaissent tout de suite. Clique sur un code pour le copier, ou utilise **Tout copier** / **Enregistrer** (texte, CSV pour Excel, tous les QR codes dans un .zip).

---

## 🏷️ Préfixe, séparateur, longueur

Trois champs construisent le motif pour toi : **Préfixe** `PROMO` + **Séparateur** `-` + **Longueur** 5 = `PROMO-XXXXX`. L'**Exemple** gris à droite (`PROMO-7K3P9`) montre la forme d'un code et n'est jamais généré.

Dans un motif personnalisé (**Options**), chaque `X` devient un caractère au hasard, chaque `#` un numéro qui se suit, tout le reste est recopié tel quel :

| Motif | Exemple |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `LOT-####-XXXX` | `LOT-0001-7MMV` |

---

## ✨ Fonctionnalités

- **7 presets** et un motif personnalisé, lettres sans `0`, `O`, `1` ni `I` pour éviter les confusions.
- **Tous différents** : les codes d'une même génération ne se répètent jamais ; le **registre** facultatif (SQLite local) ne redonne jamais un code, même après un redémarrage.
- **Filtre des mots gênants** (en, fr, es, de, it, aussi écrits avec `0`/`1`/`3`/`4`/`5`), actif par défaut.
- **Caractère de contrôle** (algorithme de Damm) : il repère toute faute de frappe sur un caractère et toute inversion de deux voisins ; **Vérifier un code** répond ✅ ou ❌.
- **Numérotation** avec `#` et *Commencer à*.
- **Codes mémorisables** comme `bleu-tigre-4821` (mots français ou anglais).
- **QR codes** en Python pur : un PNG par code, ou tous dans un .zip.
- **CSV pour Excel** (numéro, code, date et heure, UTF-8 avec BOM).
- **10 langues** : anglais, français, allemand, arabe (de droite à gauche sur la page web), japonais, chinois, coréen, italien, espagnol, hindi.
- **Aquarium ASCII** derrière les cartes ; **Détails → Effets → Aucun** pour une fenêtre immobile (ou `--no-effects`), la molette fait défiler les listes.

---

## 🧩 Bibliothèque

```python
from chaosdigits import code, codes, verify, qr_png
codes("EKL-XXXX", 50)   # 50 codes, tous différents
```

Options : `alphabet="digits"|"letters"|"alnum"`, `check=True`, `start=1`, `memorable=True`, `words=3`, `registry="codes.db"`, `safe=False`, `lang="fr"`, `mode="chaos"`. Les erreurs sont un `ValueError` ou un `TypeError` avec un message d'une phrase.

---

## ⌨️ Ligne de commande

```bash
python -m chaosdigits "EKL-XXXX" -n 50
python -m chaosdigits "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python -m chaosdigits --memorable -n 10 --lang fr
python -m chaosdigits --verify EKL-7K3P-F
python -m chaosdigits "TICKET-XXXXX" -n 20 --qr qr
```

Un code par ligne, rien d'autre. Autres options : `--json`, `--alphabet digits|letters|alnum`, `--start N`, `--no-filter`, `--registry [FICHIER]`, `--words 2|3`, `--lang fr`, `--chaos`, `--help`. Code de sortie `0` si tout va bien, `1` en cas d'erreur. Installée avec pip/pipx, la commande s'appelle simplement `chaosdigits`.

---

## 🌐 Mode web

`python -m chaosdigits --web` ouvre la même interface dans ton navigateur, servie par ton propre ordinateur sur `127.0.0.1` seulement (arrêt avec Ctrl+C) : presets, Options, QR codes, CSV, .zip, 10 langues. Tout est dans le paquet : pas de CDN, pas de fichier externe.

Tout autre `--host` est refusé. Pour l'ouvrir volontairement à ton réseau : `--host 0.0.0.0 --allow-remote`. Un jeton aléatoire est alors exigé dans l'adresse, un avertissement s'affiche, et le Mode Chaos est désactivé pour les visiteurs distants.

---

## 🌀 Mode Chaos

Coche **Mode Chaos** dans **Détails** (fenêtre ou page web), ou utilise `--chaos` ou `mode="chaos"`. ChaosDigits lit alors les capteurs de ton ordinateur (souris, horloges, gigue du processeur, réseau, disques… : 33 sources sous Windows, 24 sous Linux, 7 sous macOS), transforme chaque mesure en ASCII, la brasse dans un moulin de 27 formules mathématiques et liste les sources avec leur état OK / Échec. `python -m chaosdigits --diagnostic` montre la même chose dans le terminal.

**Le Mode Chaos est pédagogique : il montre l'entropie de ton PC, mais la sécurité vient de `os.urandom`.** Le résultat des capteurs et du moulin est toujours mélangé avec `os.urandom(32)` dans BLAKE2b, puis les caractères sont tirés par un HMAC-DRBG (SHA-256) amorcé avec ce mélange et rafraîchi avec `os.urandom` à chaque génération. Sans Mode Chaos, aucun capteur n'est lu.

---

## 🤖 Utilisation avec une IA

Aucune interface à deviner : un motif, un nombre, une fonction ou une commande. [`AGENTS.md`](AGENTS.md) explique tout en quelques lignes. Dis à ton assistant : « utilise `codes("MON-PREFIXE-XXXX", n)` de chaosdigits ».

---

## 🔒 Sécurité

- Chaque code vient de `os.urandom` (module `secrets`), tiré **sans biais** (échantillonnage par rejet).
- Rien ne quitte ton ordinateur. Le mode web n'écoute que sur `127.0.0.1`, sauf si tu ajoutes `--allow-remote` (et alors avec un jeton).
- Le Mode Chaos ne lit jamais le presse-papiers, les titres de fenêtres ni les touches tapées.
- ChaosDigits sert aux codes, **pas aux mots de passe ni aux clés de chiffrement** : utilise un gestionnaire de mots de passe (Bitwarden, KeePass…) ou le module `secrets`.

---

## 📄 Licence et crédits

Licence MIT : fais-en ce que tu veux. Fait par VortexLabs Arts. L'aquarium ASCII, l'encodeur QR, l'écriture PNG et les listes de mots ont été écrits pour ChaosDigits : aucun code tiers. Traductions et contributions : [CONTRIBUTING.md](CONTRIBUTING.md). Tests : `python tests/test_v5.py` (et `test_moulin.py`, `test_v3.py`, `test_v4.py`) ; construction : `build.bat` (Windows) ou `./build.sh` (Linux).
