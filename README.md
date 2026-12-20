# 🎲 ChaosDigits

> **Des codes uniques en un clic** : codes promo, clés de licence, codes PIN, invitations, identifiants…
> Tout reste sur ton PC : pas de compte, pas de serveur, pas d'internet.

ChaosDigits est idéal pour les **codes promo, licences, invitations et identifiants**. Pour les **mots de passe**, utilise un gestionnaire de mots de passe (Bitwarden, KeePass…).

---

## 🚀 Comment l'utiliser en 3 étapes

1. **Télécharger** : prends `ChaosDigits.exe` dans l'onglet **Releases** de cette page, puis double-clique dessus.
2. **Choisir un preset** : *Chiffres*, *Code promo*, *Clé de licence*, *Code PIN* ou *Lettres + chiffres* (ou écris ton propre motif, par exemple `EKL-XXXX`).
3. **Cliquer sur Générer** : les codes apparaissent tout de suite. Clique sur un code pour le copier, ou utilise **Tout copier** / **Enregistrer en .txt**.

Tu n'as rien d'autre à faire. Dès l'ouverture, ChaosDigits prépare son hasard en arrière-plan et affiche **Prêt ✅**.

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

Tu peux aussi l'installer comme commande : `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits`, puis `chaosdigits "EKL-XXXX" -n 50`.

---

## 🤖 Facile à utiliser avec une IA ou une automatisation

ChaosDigits n'a pas d'interface à deviner : deux fonctions, une commande, un motif, un nombre. Un assistant IA, un script ou un outil d'automatisation peut l'appeler directement, et le fichier [`AGENTS.md`](AGENTS.md) lui explique tout en 30 lignes. Dis-lui simplement : « utilise chaosdigits.py avec codes("MON-PREFIXE-XXXX", n) ».

---

## 🔬 D'où vient le hasard ?

À l'ouverture, ChaosDigits lit tout seul les capteurs de ton PC avec le **Profil Recommandé** (souris, horloges, CPU jitter, réseau, fenêtres…), parmi **33 sources** possibles. Chaque mesure est convertie en **ASCII**, puis brassée par un **moulin de 27 formules mathématiques**, toujours mélangée avec `os.urandom` (le hasard du système). Même si toutes les sources échouent, le résultat reste bon.

Les caractères sont tirés **sans biais** (échantillonnage par rejet adapté à chaque type de caractères). Après chaque génération, une nouvelle récolte discrète se fait en arrière-plan.

Le petit bouton **Détails** ouvre la liste des 33 sources avec leur statut ✅ / ❌ et des cases à cocher pour ceux qui veulent choisir. Une source qui échoue (pas de micro, pas de batterie…) affiche « Échec » et le programme continue.

**Vie privée** : tout reste en local. Le contenu du presse-papier, les titres des fenêtres et les touches tapées ne sont jamais lus (seulement des métadonnées et des temps de frappe).

### 🩺 Mode diagnostic
Teste les 33 sources une par une et affiche OK / ÉCHEC :
```bash
python main.py --diagnostic
```

---

## 🛠️ Depuis le code source

Python 3.9+ et une seule dépendance, uniquement pour la fenêtre :
```bash
pip install customtkinter
python main.py
```

Créer l'exécutable Windows (avec l'icône du dé) : lance `build.bat`. Le fichier `ChaosDigits.exe` apparaît dans `dist/`.

Tests (sans customtkinter) :
```bash
python tests/test_moulin.py
```

---

## ✅ Avancement du projet

### Fenêtre
- [x] 5 presets en un clic : Chiffres, Code promo, Clé de licence, Code PIN, Lettres + chiffres
- [x] 3 réglages : motif avec aperçu en direct, type de caractères, nombre de codes (1 à 1000)
- [x] Gros bouton « Générer », résultats instantanés, sans animation qui fait attendre
- [x] Clic sur un code = copié (« Copié ! »), « Tout copier », « Enregistrer en .txt »
- [x] Récolte en arrière-plan dès l'ouverture, « Prêt ✅ », nouvelle récolte après chaque génération
- [x] Panneau « Détails » repliable : 33 sources, statuts ✅ / ❌, cases à cocher
- [x] Défilement à la molette, icône du dé (fenêtre et exécutable)

### Moteur et intégration
- [x] `chaosdigits.py` sans dépendance : `code()` et `codes()`
- [x] Ligne de commande : texte, `--json`, `--csv`, `-o`, codes de sortie 0 / 1
- [x] `pyproject.toml` : `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` et commande `chaosdigits`
- [x] `AGENTS.md` pour les assistants IA
- [x] Aucun doublon dans une génération, message clair si le motif est trop court
- [x] Aucun biais : échantillonnage par rejet pour chiffres, lettres et lettres + chiffres
- [x] `os.urandom` toujours mélangé à la graine
- [x] Aucun plantage sur Linux ou macOS (les sources Windows passent en « Échec »)

### Sources et qualité
- [x] 33 sources lues automatiquement, aucune action demandée à l'utilisateur
- [x] Conversion de toutes les données en ASCII
- [x] Gestion des échecs : « Échec » affiché, le programme continue
- [x] 27 formules mathématiques dans le moulin
- [x] Mode diagnostic `python main.py --diagnostic`
- [x] Tests : chi-deux, motifs, doublons, vitesse, ligne de commande
- [x] `build.bat`, licence MIT, `.gitignore`
- [ ] Test des 33 sources sur un vrai PC Windows (`python main.py --diagnostic`)
- [ ] Publication de la Release avec `ChaosDigits.exe` (+ empreinte SHA-256)
- [ ] Captures d'écran dans le README
- [ ] Version Linux des sources (`/proc` et `/sys`)

---

## 📄 Licence

MIT : fais-en ce que tu veux !
