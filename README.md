# 🎲 ChaosDigits

> **Des codes uniques en un clic** : codes promo, clés de licence, codes PIN, invitations, identifiants…
> Tout reste sur ton ordinateur (Windows, Linux ou macOS) : pas de compte, pas de serveur distant, pas d'internet.

![La fenêtre ChaosDigits et son aquarium ASCII](docs/captures/fenetre-linux.png)

ChaosDigits est idéal pour les **codes promo, licences, invitations et identifiants**. Pour les **mots de passe**, utilise un gestionnaire de mots de passe (Bitwarden, KeePass…).

---

## 🚀 Comment l'utiliser en 3 étapes

1. **Télécharger** : prends `ChaosDigits.exe` dans l'onglet **Releases** de cette page, puis double-clique dessus.
2. **Choisir un preset** : *Chiffres*, *Code promo*, *Clé de licence*, *Code PIN* ou *Lettres + chiffres* (ou écris ton propre motif, par exemple `EKL-XXXX`).
3. **Cliquer sur Générer** : les codes apparaissent tout de suite. Clique sur un code pour le copier, ou utilise **Tout copier** / **Enregistrer en .txt**.

Tu n'as rien d'autre à faire. Dès l'ouverture, ChaosDigits prépare son hasard en arrière-plan et affiche **Prêt**.

Derrière les cartes nagent quelques poissons en caractères ASCII (un aquarium dessiné par le code, sans image). Si tu préfères une fenêtre immobile : **Détails → Effets → Aucun** (le choix est mémorisé), ou lance `python main.py --no-effects`, ou mets la variable `CHAOSDIGITS_EFFECTS=off`.

---

## 🏷️ Préfixes et motifs

Chaque `X` du motif devient un caractère aléatoire, tout le reste reste tel quel.

| Motif | Exemple de résultat |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `INV-XXXXXX` | `INV-3PK7MQ` |

Tu choisis le préfixe, le nombre de X (donc la longueur) et le type de caractères : chiffres, lettres, ou lettres + chiffres.
Les lettres sont en majuscules, sans `0`, `O`, `1` ni `I` pour éviter les confusions. Les codes d'une même génération sont tous différents. Si le motif est trop court pour le nombre de codes demandé, ChaosDigits te le dit : « Motif trop court pour autant de codes : ajoute des X. »

---

## 🧩 Utilisation dans ton projet (2 lignes)

Copie `chaosdigits.py` dans ton projet : aucune installation, aucune dépendance.

```python
from chaosdigits import code, codes
code("EKL-XXXX")        # "EKL-7K3P"
codes("EKL-XXXX", 50)   # 50 codes tous différents
```

Option : `alphabet="chiffres"`, `"lettres"` ou `"alnum"` (par défaut). En cas d'erreur, tu reçois une `ValueError` avec un message clair en une phrase.

---

## ⌨️ Ligne de commande

```bash
python chaosdigits.py "EKL-XXXX" -n 50
python chaosdigits.py "EKL-XXXX" -n 50 --json
```

Un code par ligne, sans rien d'autre, donc facile à brancher dans un script ou un outil d'automatisation.
Autres options : `--alphabet chiffres|lettres|alnum`, `--csv`, `-o fichier.txt`, `--help`. Code de sortie `0` si tout va bien, `1` en cas d'erreur.

Tu peux aussi l'installer comme commande : `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` (ou `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits`), puis `chaosdigits "EKL-XXXX" -n 50`.

---

## 🌐 Mode web (sans fenêtre, sans installation)

```bash
python chaosdigits.py --web
```

ChaosDigits lance un petit serveur **sur ton ordinateur seulement** (`127.0.0.1`) et ouvre ton navigateur. S'il n'y a pas de navigateur (serveur, VM sans écran), l'adresse s'affiche : copie-la dans le navigateur de ton choix. La page contient les mêmes presets, les mêmes 3 réglages, le bouton Générer, le clic pour copier et « Tout copier ». Elle est entièrement dans `chaosdigits.py` : aucun CDN, aucun fichier externe, aucun accès à internet. Elle respecte le réglage « réduire les animations » de ton système.

Options : `--port 8080` (sinon 8765, ou un port libre), `--no-browser`, `--no-effects`. `--host 0.0.0.0` rend la page visible depuis les autres machines du réseau, **sans mot de passe** : ChaosDigits affiche alors un avertissement ; ne l'utilise que sur un réseau de confiance.

![La page --web](docs/captures/web.png)

---

## 🐧 Linux (avec ou sans écran)

| Ce que tu as | Ce que tu lances |
|---|---|
| Un bureau (Ubuntu, Fedora, Mint…) | `sudo apt install python3-tk`, `pip install customtkinter`, puis `python3 main.py` |
| Un bureau, sans rien installer | le binaire **`ChaosDigits-linux`** (onglet Releases ou artefact de la CI) : `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Une VM ou un serveur sans écran | `python3 chaosdigits.py --web` ou la ligne de commande |
| Juste la commande | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits`, puis `chaosdigits "EKL-XXXX" -n 10` |

S'il manque tkinter, customtkinter ou un écran, `python3 main.py` ne plante pas : il explique en deux lignes quoi installer et propose `--web` ou la ligne de commande.

Sur Linux, ChaosDigits lit **16 capteurs natifs**, uniquement des fichiers de `/proc` et `/sys` (aucune commande externe, aucun droit root) :
`/proc/stat` (interruptions, changements de contexte), `/proc/interrupts`, `/proc/meminfo`, `/proc/vmstat` (fautes de page), `/proc/loadavg`, `/proc/uptime`, `/proc/diskstats`, `/proc/net/dev` (octets, paquets perdus, erreurs), `/proc/net/arp`, `/proc/sys/kernel/random/entropy_avail`, `/proc/schedstat`, `/proc/pressure/*`, `/sys/class/thermal`, `/sys/class/power_supply`, `/sys/bus/usb/devices`, `/sys/class/dmi/id` et `/proc/cpuinfo`.
S'y ajoutent les **7 sources communes à tous les systèmes** (jitter, dérive des horloges, collisions de threads, ramasse-miettes, latence du disque, dossier temporaire, environnement) et, dans la fenêtre, les mouvements de la souris. Dans un conteneur ou une VM, ce qui manque affiche « Échec » et le reste continue.

---

## 🤖 Facile à utiliser avec une IA ou une automatisation

ChaosDigits n'a pas d'interface à deviner : deux fonctions, une commande, un motif, un nombre. Un assistant IA, un script ou un outil d'automatisation peut l'appeler directement, et le fichier [`AGENTS.md`](AGENTS.md) lui explique tout en 30 lignes. Dis-lui simplement : « utilise chaosdigits.py avec codes("MON-PREFIXE-XXXX", n) ».

---

## 🔬 D'où vient le hasard ?

À l'ouverture, ChaosDigits lit tout seul les capteurs de ton ordinateur avec le **Profil Recommandé** (souris, horloges, CPU jitter, réseau, fenêtres…), parmi **33 sources** sur Windows, **24** sur Linux et **7** sur macOS. Chaque mesure est convertie en **ASCII**, puis brassée par un **moulin de 27 formules mathématiques**, toujours mélangée avec `os.urandom` (le hasard du système). Même si toutes les sources échouent, le résultat reste bon.

Les caractères sont tirés **sans biais** (échantillonnage par rejet adapté à chaque type de caractères). Après chaque génération, une nouvelle récolte discrète se fait en arrière-plan.

Le petit bouton **Détails** ouvre la liste des sources avec leur statut OK / Échec et des cases à cocher pour ceux qui veulent choisir. Une source qui échoue (pas de micro, pas de batterie…) affiche « Échec » et le programme continue.

**Vie privée** : tout reste en local. Le contenu du presse-papier, les titres des fenêtres et les touches tapées ne sont jamais lus (seulement des métadonnées et des temps de frappe).

![Le panneau Détails](docs/captures/details-linux.png)

### 🩺 Mode diagnostic
Teste les sources de ton système une par une et affiche OK / ÉCHEC (fonctionne même sans customtkinter) :
```bash
python chaosdigits.py --diagnostic
python main.py --diagnostic
```

---

## 🛠️ Depuis le code source

Python 3.8+ et une seule dépendance, uniquement pour la fenêtre (le moteur, la ligne de commande et `--web` n'en ont aucune) :
```bash
pip install customtkinter
python main.py
```

Créer l'exécutable : `build.bat` sous Windows (`dist/ChaosDigits.exe`, avec l'icône du dé), `./build.sh` sous Linux (`dist/ChaosDigits-linux`).

Tests (sans customtkinter) :
```bash
python tests/test_moulin.py
python tests/test_v3.py
```

La CI (GitHub Actions) teste Windows, Ubuntu et macOS, un conteneur Python 3.8 sans tkinter, prend les captures de cette page (fenêtre sous xvfb, page `--web` dans Chrome sans écran, fenêtre Windows) et construit `ChaosDigits.exe` et `ChaosDigits-linux` avec leur empreinte SHA-256.

| Linux (xvfb) | Windows |
|---|---|
| ![Après « Code promo » puis « Générer », Linux](docs/captures/code-promo-linux.png) | ![Après « Code promo » puis « Générer », Windows](docs/captures/code-promo-windows.png) |

---

## ✅ Avancement du projet

### Fenêtre
- [x] 5 presets en un clic : Chiffres, Code promo, Clé de licence, Code PIN, Lettres + chiffres
- [x] 3 réglages : motif avec aperçu en direct, type de caractères, nombre de codes (1 à 1000)
- [x] Gros bouton « Générer », résultats instantanés : l'animation ne passe jamais devant la génération
- [x] Clic sur un code = copié (« Copié ! »), « Tout copier », « Enregistrer en .txt »
- [x] Récolte en arrière-plan dès l'ouverture, « Prêt », nouvelle récolte après chaque génération
- [x] Panneau « Détails » repliable : sources du système, statuts OK / Échec, cases à cocher
- [x] Défilement à la molette, icône du dé (fenêtre et exécutable)

### Design (v3)
- [x] Un seul thème sombre (fond `#070B14`, cartes `#0F1626`, cyan `#22D3EE`, violet `#8B5CF6`)
- [x] Aquarium ASCII original en fond : 8 poissons bleus et orange qui nagent, tournent et ondulent, bulles · ° o
- [x] Petites animations : bouton qui pulse, codes en cascade (< 150 ms), « Copié ! » qui glisse, presets réactifs, Détails animé (150 ms)
- [x] 15 images/s au maximum, seules les cases qui changent sont redessinées, pause hors focus ou fenêtre réduite
- [x] Réglage Effets : Complets / Légers / Aucun (mémorisé), passage auto en Légers si la machine rame
- [x] `--no-effects`, `CHAOSDIGITS_EFFECTS=off`, `prefers-reduced-motion` pour la page web
- [x] Aucune image, police ni dépendance ajoutée

### Linux et web (v3)
- [x] 16 capteurs Linux natifs (`/proc`, `/sys`), sans commande externe ni root
- [x] « Échec » propre dans les conteneurs et les VM, jamais de trace d'erreur Python
- [x] `main.py` explique quoi installer s'il manque tkinter, customtkinter ou un écran
- [x] Mode `--web` local (127.0.0.1), page autonome, `--port`, `--host` avec avertissement
- [x] `pipx install`, binaire `ChaosDigits-linux`
- [x] CI Windows / Ubuntu / macOS + conteneur Python 3.8 sans tkinter, captures automatiques

### Moteur et intégration
- [x] `chaosdigits.py` sans dépendance : `code()` et `codes()`
- [x] Ligne de commande : texte, `--json`, `--csv`, `-o`, codes de sortie 0 / 1
- [x] `pyproject.toml` : `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` et commande `chaosdigits`
- [x] `AGENTS.md` pour les assistants IA
- [x] Aucun doublon dans une génération, message clair si le motif est trop court
- [x] Aucun biais : échantillonnage par rejet pour chiffres, lettres et lettres + chiffres
- [x] `os.urandom` toujours mélangé à la graine
- [x] Compatible Python 3.8 à 3.13, sur Windows, Linux et macOS

### Sources et qualité
- [x] 33 sources lues automatiquement, aucune action demandée à l'utilisateur
- [x] Conversion de toutes les données en ASCII
- [x] Gestion des échecs : « Échec » affiché, le programme continue
- [x] 27 formules mathématiques dans le moulin
- [x] Mode diagnostic `python chaosdigits.py --diagnostic` (et `python main.py --diagnostic`)
- [x] Tests : chi-deux, motifs, doublons, vitesse, ligne de commande, faux `/proc` et `/sys`, `--web`
- [x] `build.bat`, `build.sh`, licence MIT, `.gitignore`
- [x] Captures d'écran dans le README (prises par la CI)
- [x] Diagnostic Windows sur la machine de la CI (27 OK / 6 échecs : pas de micro, de batterie ni de Bluetooth)
- [ ] Test des sources sur un vrai PC Windows et un vrai portable Linux (batterie, capteurs de température, USB)
- [ ] Publication de la Release avec `ChaosDigits.exe` et `ChaosDigits-linux` (+ empreintes SHA-256)

---

## 📄 Licence

MIT : fais-en ce que tu veux !

L'aquarium ASCII est une création originale écrite pour ChaosDigits : aucun code tiers n'a été repris.
