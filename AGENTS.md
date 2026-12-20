# ChaosDigits : guide pour assistants IA

ChaosDigits génère des **codes uniques** à partir d'un **motif** : chaque `X` majuscule devient un caractère aléatoire, le reste est recopié tel quel. Un seul fichier, `chaosdigits.py` (Python 3.8+, Windows, Linux, macOS) : aucune dépendance, aucune fenêtre, aucune question, pas d'internet.

## Python (2 fonctions)
```python
from chaosdigits import code, codes
code("EKL-XXXX")                          # "EKL-7K3P"
codes("EKL-XXXX", 50)                     # liste de 50 codes tous différents
codes("XXXXXX", 10, alphabet="chiffres")  # 10 codes PIN
```
`alphabet` : `"chiffres"` (0-9), `"lettres"` (A-Z sans O ni I) ou `"alnum"` (défaut : 2-9 et A-Z sans O ni I).

## Ligne de commande
```bash
python chaosdigits.py "EKL-XXXX" -n 50          # un code par ligne, rien d'autre
python chaosdigits.py "EKL-XXXX" -n 50 --json   # liste JSON (--csv aussi possible)
python chaosdigits.py "XXXXXX" -n 10 --alphabet chiffres -o codes.txt
```
Installé avec `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits` (ou `pipx install ...`), la commande s'appelle `chaosdigits`.
`python chaosdigits.py --web` ouvre la même interface dans le navigateur (serveur local sur 127.0.0.1, s'arrête avec Ctrl+C) ; `--diagnostic` affiche l'état des sources de hasard.
Code de sortie 0 = succès, 1 = erreur (message d'une phrase sur la sortie d'erreur). Jamais d'invite interactive.

## Exemples de motifs
`EKL-XXXX` → `EKL-7K3P` · `PROMO-XXXX-XXXX` → `PROMO-9QM4-C2HX` · `XXXXX-XXXXX-XXXXX` → `4F7TK-9QMC2-HXP6R` · `INV-XXXXXX` → `INV-3PK7MQ`

## Règles
- Tous les `X` majuscules sont remplacés, même dans le préfixe ; le `x` minuscule reste tel quel.
- Les codes d'un même appel sont toujours tous différents.
- Motif trop court pour `n` codes : `ValueError("Motif trop court pour autant de codes : ajoute des X.")`.
- Toute erreur est une `ValueError` ou une `TypeError` avec un message clair en une phrase.

## À ne pas faire
- Ne pas l'utiliser pour des mots de passe, des clés de chiffrement ou des secrets : utiliser le module `secrets` ou un gestionnaire de mots de passe.
- Ne pas lancer `main.py` depuis un script : c'est l'interface graphique pour les humains.
