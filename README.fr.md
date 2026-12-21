🌐 [English](README.md) · **Français** · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *Cette traduction peut contenir des erreurs : le [README anglais](README.md) fait référence. Les corrections sont les bienvenues ([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **Des codes uniques en un clic** : codes promo, clés de licence, codes PIN, invitations, billets, identifiants…
> Tout reste sur ton ordinateur (Windows, Linux ou macOS) : pas de compte, pas de serveur distant, pas d'internet.

![La fenêtre ChaosDigits et son aquarium ASCII](docs/captures/fenetre-fr-linux.png)

ChaosDigits est fait pour les **codes promo, licences, invitations, billets et identifiants**. Pour les **mots de passe**, utilise un gestionnaire de mots de passe (Bitwarden, KeePass…).

| Menu des langues | Options | QR code |
|---|---|---|
| ![Menu des langues](docs/captures/menu-langue-linux.png) | ![Panneau Options](docs/captures/options-linux.png) | ![Un QR code](docs/captures/qr-linux.png) |

| Anglais | Japonais | `--web` en arabe |
|---|---|---|
| ![Fenêtre en anglais](docs/captures/fenetre-en-linux.png) | ![Fenêtre en japonais](docs/captures/fenetre-ja-linux.png) | ![La page --web en arabe](docs/captures/web-ar.png) |

---

## 🚀 Comment l'utiliser en 3 étapes

1. **Télécharger** : prends `ChaosDigits.exe` (Windows) ou `ChaosDigits-linux` dans l'onglet **Releases**, puis double-clique dessus.
2. **Choisir un preset** : *Chiffres*, *Code promo*, *Clé de licence*, *Code PIN*, *Lettres + chiffres*, *Mémorisable* ou *Billet QR*.
3. **Cliquer sur Générer** : les codes apparaissent tout de suite. Clique sur un code pour le copier, ou utilise **Tout copier** / **Enregistrer** (texte, CSV pour Excel, ou tous les QR codes dans un .zip).

Tu n'as rien d'autre à faire. ChaosDigits s'ouvre dans la langue de ton système (10 langues, bouton 🌐 en haut à gauche, le choix est mémorisé) et prépare son hasard en arrière-plan.

Derrière les cartes nagent quelques poissons en caractères ASCII (un aquarium dessiné par le code, sans image). Pour une fenêtre immobile : **Détails → Effets → Aucun** (mémorisé), `python main.py --no-effects`, ou `CHAOSDIGITS_EFFECTS=off`.

---

## 🧰 Les presets

| Preset | Préfixe | Séparateur | Longueur | Exemple |
|---|---|---|---|---|
| Chiffres | (aucun) | (aucun) | 16 | `4821937560482193` |
| Code promo | `PROMO` | `-` | 5 | `PROMO-7K3P9` |
| Clé de licence | (aucun) | `-` | 20 | `7K3P9-QM4C2-HXR6T-WNF8J` |
| Code PIN | (aucun) | (aucun) | 6 | `482193` |
| Lettres + chiffres | (aucun) | (aucun) | 12 | `7K3P9QM4C2HX` |
| Mémorisable | (aucun) | `-` | 2 mots | `bleu-tigre-4821` |
| Billet QR | `TICKET` | `-` | 10 | `TICKET-7K3P9-QM4C2` + son QR code |

---

## 🏷️ Préfixe, séparateur, longueur

L'écran principal a 3 champs simples : **Préfixe** (par exemple `PROMO`), **Séparateur** (`-`, aucun, espace, `_` ou `.`) et **Longueur**. Le motif est construit pour toi : `PROMO` + `-` + 5 caractères = `PROMO-XXXXX`. Remplace `PROMO` par `SOLDES` et tout suit.

À droite, un **Exemple** en gris italique montre à quoi ressemblera un code (`SOLDES-7K3P9`). Il garde les mêmes caractères de remplissage et le générateur ne le produit jamais.

Utilisateurs avancés : **Options → Motif personnalisé** permet de taper le motif directement. Chaque `X` devient un caractère aléatoire, chaque `#` un numéro, tout le reste est gardé tel quel.

| Motif | Exemple de résultat |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `INV-XXXXXX` | `INV-3PK7MQ` |

Les lettres sont en majuscules, sans `0`, `O`, `1` ni `I` pour éviter les confusions. Les codes d'une même génération sont toujours tous différents. Un **filtre de mots gênants** (activé par défaut, dans Options) écarte les codes qui formeraient un gros mot, même écrit avec des chiffres (`0`=O, `1`=I, `3`=E, `4`=A, `5`=S).

---

## 🔢 Numérotation

Chaque `#` devient un numéro qui se suit : `LOT-####-XXXX` donne `LOT-0001-7MMV`, `LOT-0002-CPB5`… Choisis le premier numéro dans **Options → Commencer à** (1 par défaut).

---

## 📱 QR codes

Chaque code a un bouton **QR** : il affiche un grand QR code et **Enregistrer en PNG**. **Enregistrer → Tous les QR dans un .zip** les enregistre tous d'un coup. Le preset *Billet QR* affiche le QR code juste à côté de la liste. L'encodeur QR et l'écriture PNG sont écrits en Python pur (aucune bibliothèque).

---

## 🧠 Codes mémorisables

Le preset *Mémorisable* donne des codes comme `bleu-tigre-4821` : 2 ou 3 mots simples et 4 chiffres, faciles à dicter au téléphone. Environ 600 mots anglais et 600 mots français, choisis simples et sans risque ; les mots français sont utilisés quand l'interface est en français.

---

## ✅ Vérifier un code

**Options → Ajouter un caractère de contrôle** ajoute un caractère à la fin de chaque code (`EKL-7K3P-F`). Il repère toute faute de frappe sur un caractère et toute inversion de deux voisins. **Options → Vérifier un code** répond ✅ valide ou ❌ invalide.

**Options → Ne jamais répéter un code déjà donné** tient un petit registre local (SQLite, dans ton dossier utilisateur) : les codes déjà donnés ne reviennent jamais, même après un redémarrage. **Vider le registre** demande d'abord une confirmation.

---

## 🧩 Dans ton projet (Python)

Copie `chaosdigits.py` dans ton projet : aucune installation, aucune dépendance.

```python
from chaosdigits import code, codes, verify, qr_png
code("EKL-XXXX")                          # "EKL-7K3P"
codes("EKL-XXXX", 50)                     # 50 codes tous différents
codes("XXXXXX", 10, alphabet="chiffres")  # 10 codes PIN
codes("LOT-####-XXXX", 3, start=1)        # LOT-0001-…, LOT-0002-…, LOT-0003-…
codes(n=10, memorable=True, lang="fr")    # bleu-tigre-4821, …
codes("EKL-XXXX", 5, check=True)          # EKL-7K3P-F, …
verify("EKL-7K3P-F")                      # True
qr_png("EKL-7K3P", "code.png")            # écrit code.png et renvoie ses octets
```

Autres options : `alphabet="chiffres"`, `"lettres"` ou `"alnum"` (défaut), `safe=False` (sans filtre de mots), `registry="codes.db"`, `words=3`, `lang="fr"`. En cas d'erreur, tu reçois une `ValueError` ou une `TypeError` avec un message clair en une phrase.

---

## ⌨️ Ligne de commande

```bash
python chaosdigits.py "EKL-XXXX" -n 50
python chaosdigits.py "EKL-XXXX" -n 50 --json
python chaosdigits.py "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python chaosdigits.py --memorable -n 10 --lang fr
python chaosdigits.py --verify EKL-7K3P-F
python chaosdigits.py "TICKET-XXXXX" -n 20 --qr qr
```

Un code par ligne, rien d'autre, facile à brancher dans un script. Autres options : `--alphabet chiffres|lettres|alnum`, `--start`, `--no-filter`, `--registry [FICHIER]`, `--words 2|3`, `--lang fr`, `--help`. Code de sortie `0` si tout va bien, `1` en cas d'erreur. `--csv` écrit les colonnes numéro, code, date et heure (UTF-8 avec BOM quand c'est écrit dans un fichier, pour Excel).

L'installer comme commande : `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` (ou `pipx install …`), puis `chaosdigits "EKL-XXXX" -n 50`.

---

## 🐧 Linux et 🌐 `--web`

| Ce que tu as | Ce que tu lances |
|---|---|
| Un bureau (Ubuntu, Fedora, Mint…) | `sudo apt install python3-tk`, `pip install customtkinter`, puis `python3 main.py` |
| Un bureau, sans rien installer | le binaire **`ChaosDigits-linux`** : `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Une VM ou un serveur sans écran | `python3 chaosdigits.py --web` ou la ligne de commande |
| Juste la commande | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` |

`python chaosdigits.py --web` lance un petit serveur **sur ton ordinateur seulement** (`127.0.0.1`) et ouvre ton navigateur : mêmes presets, mêmes Options, QR codes, CSV et .zip, en 10 langues (l'arabe de droite à gauche). Tout est dans `chaosdigits.py` : aucun CDN, aucun fichier externe. `--host 0.0.0.0` rend la page visible sur ton réseau **sans mot de passe** (un avertissement s'affiche).

Sur Linux, ChaosDigits lit 16 capteurs natifs dans `/proc` et `/sys` (sans root, sans commande externe). Ce qui manque affiche « Échec » et le reste continue. `python chaosdigits.py --diagnostic` montre l'état de chaque source.

---

## 🤖 Facile à utiliser avec une IA ou une automatisation

Pas d'interface à deviner : quelques fonctions, une commande, un motif, un nombre. [`AGENTS.md`](AGENTS.md) explique tout en quelques lignes. Dis simplement à ton assistant : « utilise chaosdigits.py avec codes("MON-PREFIXE-XXXX", n) ».

---

## 🔬 D'où vient le hasard ?

ChaosDigits lit les capteurs de ton ordinateur (souris, horloges, CPU jitter, réseau, fenêtres…) : **33 sources** sur Windows, **24** sur Linux, **7** sur macOS. Chaque mesure est convertie en **ASCII**, brassée par un **moulin de 27 formules mathématiques**, et toujours mélangée avec `os.urandom`. Les caractères sont tirés **sans biais**. Le bouton **Détails** liste les sources avec leur statut OK / Échec. Rien ne quitte ton ordinateur : le contenu du presse-papier, les titres des fenêtres et les touches tapées ne sont jamais lus.

---

## ✅ Avancement du projet

- [x] 7 presets : Chiffres, Code promo, Clé de licence, Code PIN, Lettres + chiffres, Mémorisable, Billet QR
- [x] Champs Préfixe, Séparateur et Longueur avec un Exemple gris en direct (jamais produit)
- [x] 10 langues (en, fr, de, ar, ja, zh, ko, it, es, hi), menu 🌐, langue du système au premier lancement
- [x] Filtre de mots gênants (en, fr, es, de, it, avec les variantes 0/1/3/4/5)
- [x] QR codes en Python pur, PNG par code, tous les QR dans un .zip
- [x] Codes mémorisables (2 ou 3 mots + 4 chiffres, anglais et français)
- [x] Caractère de contrôle (algorithme de Damm) et « Vérifier un code »
- [x] Ne jamais répéter un code (registre SQLite local)
- [x] Numérotation avec `#` et « Commencer à »
- [x] CSV pour Excel (numéro, code, date et heure, UTF-8 avec BOM)
- [x] Les mêmes fonctions dans `--web`, l'arabe de droite à gauche
- [x] Fenêtre affichée d'abord, capteurs lus en arrière-plan, souris lue toutes les 50 ms
- [x] Bibliothèque, ligne de commande, `--diagnostic`, `pip`/`pipx`, `AGENTS.md`
- [x] CI sur Windows, Ubuntu, macOS et un conteneur Python 3.8 sans tkinter, captures automatiques
- [ ] Relecture des traductions par des locuteurs natifs (voir [CONTRIBUTING.md](CONTRIBUTING.md))
- [ ] Mise en page de droite à gauche de la fenêtre Tk pour l'arabe (la page `--web` l'est déjà)
- [ ] Test des sources sur un vrai PC Windows et un vrai portable Linux
- [ ] Release avec `ChaosDigits.exe` et `ChaosDigits-linux` (+ SHA-256)

---

## 🛠️ Depuis le code source

Python 3.8+ et une seule dépendance, uniquement pour la fenêtre (le moteur, la ligne de commande et `--web` n'en ont aucune) : `pip install customtkinter`, puis `python main.py`. Construire : `build.bat` (Windows) ou `./build.sh` (Linux). Tests : `python tests/test_moulin.py`, `python tests/test_v3.py`, `python tests/test_v4.py`.

---

## 🙏 Crédits et licence

Créé par VortexLabs Arts. L'aquarium ASCII, l'encodeur QR, l'écriture PNG et les listes de mots ont été écrits pour ChaosDigits : aucun code tiers. Traductions : voir [CONTRIBUTING.md](CONTRIBUTING.md).

Licence MIT : fais-en ce que tu veux !
