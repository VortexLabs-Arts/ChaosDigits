# 🎲 ChaosDigits — Générateur de nombres par entropie matérielle

> **Un petit laboratoire open-source 100 % autonome qui transforme le "bruit" de ton PC en suites de chiffres imprévisibles, sans dépendances lourdes.**

---

## 💡 C'est quoi ce projet ?

Sur un ordinateur, le "vrai" hasard pur n'existe pas tout seul. **ChaosDigits** est une application de bureau Windows ludique et épurée qui s'inspire de la façon dont les vrais outils de sécurité récoltent de **l'entropie** (du chaos physique et matériel) avant de générer un code.

Au lieu d'utiliser des dizaines de bibliothèques externes ou d'appeler un serveur sur internet, tout est codé directement en **Python natif** via les capteurs internes de Windows. Le programme aspire ce qui fluctue en temps réel sur ta machine, convertit chaque mesure en **ASCII**, mélange le tout dans une cascade de **27 formules mathématiques** intégrées, et te génère une suite de **chiffres uniquement (`0` à `9`)** de **1 à 1 000 chiffres**.

**Tu n'as rien à faire** : pas de souris à agiter, pas de touches à taper. Tu cliques sur **Générer** et tu attends 2 à 5 secondes.

*(Note : C'est un projet expérimental et amusant pour explorer l'entropie matérielle en local. Pour tes vrais comptes sensibles, garde un gestionnaire reconnu comme KeePass ou Bitwarden, ou le module `secrets` de Python !)*

---

## 🔬 Les 33 sources lues sur ton PC (en pur natif)

Chaque source peut être cochée ou décochée, et **chaque ligne affiche son statut en direct** : ⏳ lecture, ✅ OK ou ❌ Échec. Une source qui échoue (pas de batterie Bluetooth, pas de micro, sonde thermique bloquée…) n'arrête jamais le programme. Un indicateur **Trop faible / Recommandée / Chaos Maximum** s'ajuste en direct.

### Processeur & Système
*   🌡️ Température du CPU · ⚡ Interruptions matérielles · ⏱️ Uptime Windows · 📜 Observateur d'événements (journal System)
*   🧮 CPU Jitter (micro-variations en nanosecondes) · 💾 Disque / RAM / Batterie

### Processus & Mémoire
*   Nombre exact de processus et de threads · Fautes de page · ID de session + adresses mémoire d'objets Python
*   Collisions de threads Python · Pile d'appels + ramasse-miettes (garbage collector)

### Horloges
*   Compteur haute fréquence de Windows (QueryPerformanceCounter, souvent adossé au HPET) · Dérive des horloges internes (Clock Drift)

### Fenêtres & Affichage
*   Position et taille des fenêtres ouvertes (jamais leur titre) · Jeu de couleurs système et fond d'écran
*   Pixels sous le curseur (ombre, transparence) · Pixels aléatoires de l'écran · Luminosité

### Clavier, Souris & Périphériques
*   Souris : historique des 5 dernières secondes (ou état passif) · Verr Maj / Verr Num + temps d'inactivité
*   Précision du curseur et molette · Périphériques USB · Batterie Bluetooth (souris, casque) · Bruit électrique du micro · Volume audio

### Fichiers & Environnement
*   Presse-papier (**métadonnées uniquement**, le contenu n'est jamais lu) · Nombre de fichiers du dossier Temp
*   Variables d'environnement (valeurs jamais affichées) · Latence d'écriture du disque

### Réseau & Matériel
*   Octets envoyés/reçus · Micro-météo de la carte réseau (paquets perdus, erreurs) · IP locale + table ARP · Marques et modèles des composants

### 🔒 Vie privée
*   Tout reste **en local** : aucune donnée n'est envoyée sur internet, aucun fichier n'est conservé.
*   **Micro** : ~0,2 s d'enregistrement ; seuls le bruit (bits de poids faible) et quelques statistiques sont gardés, le son est jeté. Windows peut afficher son indicateur « micro utilisé ».
*   **Clavier** : seuls les temps de frappe dans la fenêtre sont mesurés, jamais les touches elles-mêmes.

---

## 🚀 Installation et lancement (Ultra simple)

### Option 1 : Sans rien installer (Version exécutable)
1. Va dans l'onglet **Releases** à droite de cette page GitHub.
2. Télécharge **`ChaosDigits.exe`**.
3. Double-clique dessus pour lancer l'interface directement !

### Option 2 : Depuis le code source (1 seule dépendance)
Si tu veux modifier le code ou le lancer avec Python (3.10+) :

1. **Installe l'unique bibliothèque d'interface graphique :**
   ```bash
   pip install customtkinter
   ```
   *(Tout le reste : capteurs, ASCII et formules mathématiques est 100 % intégré dans le code source sans rien d'autre à installer).*

2. **Lance le programme :**
   ```bash
   python main.py
   ```

### 🩺 Mode diagnostic (sans interface)
Teste les 33 sources une par une et affiche OK / ÉCHEC dans le terminal :
```bash
python main.py --diagnostic
```

---

## 🛠️ Créer toi-même l'exécutable

```bash
pip install pyinstaller
pyinstaller --noconsole --onefile --collect-data customtkinter --name ChaosDigits main.py
```

Le fichier `ChaosDigits.exe` apparaît dans le dossier `dist/` (ou lance simplement `build.bat`).

---

## 🧠 Comment ça marche ?

1. **Récolte** : les sources cochées sont lues automatiquement (un seul appel PowerShell groupé pour les données WMI).
2. **ASCII** : chaque donnée est convertie en octets ASCII (tous < 128) avant d'entrer dans le moulin.
3. **Moulin mathématique** : 27 formules (Splitmix64, Xorshift, Murmur3, carte logistique, Collatz, chat d'Arnold, exponentiation modulaire…) se sélectionnent d'après l'état interne et le brassent.
4. **Extraction sans biais** : les octets sont convertis en chiffres par échantillonnage par rejet (chaque chiffre a exactement la même probabilité).

---

## ✅ Avancement du projet

### Fonctionnalités
- [x] Interface `customtkinter` en mode sombre
- [x] Curseur + case numérique synchronisés (1 à 1 000)
- [x] Cases à cocher par source, « Tout cocher », « Tout décocher », « Profil Recommandé »
- [x] Jauge dynamique « Trop faible / Recommandée / Chaos Maximum »
- [x] Statut en direct de chaque source (⏳ / ✅ OK / ❌ Échec)
- [x] Aucune action demandée à l'utilisateur (historique souris des 5 dernières secondes)
- [x] Conversion de toutes les données en ASCII
- [x] Gestion des échecs : « Échec » affiché, le programme continue (même si 100 % des sources échouent)
- [x] Animation du moulin proportionnelle à la longueur (~0,5 s → ~1,5 s)
- [x] Affichage des chiffres 0-9, bouton « Copier », bilan des valeurs capturées
- [x] Mode diagnostic `--diagnostic`

### Sources : Processeur & Système
- [x] Température du CPU
- [x] Interruptions matérielles du processeur
- [x] Uptime Windows
- [x] Historique de l'Observateur d'événements
- [x] CPU Jitter
- [x] Disque / RAM / Batterie

### Sources : Processus & Mémoire
- [x] Nombre exact de processus et de threads
- [x] Fautes de page
- [x] ID de session et adresses mémoire des variables Python
- [x] Collisions de threads Python
- [x] État de la pile d'appels et du ramasse-miettes

### Sources : Horloges
- [x] Compteur haute fréquence (HPET / QueryPerformanceCounter)
- [x] Dérive des horloges (Clock Drift)

### Sources : Fenêtres & Affichage
- [x] Position et taille de toutes les fenêtres
- [x] Jeu de couleurs et fond d'écran actif
- [x] Ombre et transparence des pixels sous le curseur
- [x] Pixels aléatoires de l'écran
- [x] Luminosité

### Sources : Clavier, Souris & Périphériques
- [x] Verr Maj, Verr Num et temps d'inactivité
- [x] Précision du curseur et vitesse de la molette
- [x] Périphériques USB branchés
- [x] Niveau de batterie Bluetooth (souris / casque)
- [x] Écho électrique du micro (bruit analogique)
- [x] Souris (historique 5 s) et volume audio

### Sources : Fichiers & Environnement
- [x] Presse-papier (métadonnées uniquement)
- [x] Nombre de fichiers du dossier Temp
- [x] Bruit des variables d'environnement
- [x] Latence d'écriture du disque

### Sources : Réseau & Matériel
- [x] Adresse IP locale et table ARP
- [x] Micro-météo de la carte réseau (paquets perdus, erreurs)
- [x] Octets envoyés / reçus
- [x] Marques et modèles des composants

### Qualité et publication
- [x] 27 formules mathématiques + extraction sans biais (testée : chi-deux, corrélation, avalanche)
- [x] Tests automatiques du moulin (`python tests/test_moulin.py`)
- [x] Tailles des structures Windows vérifiées, interface testée en conditions réelles (Linux)
- [x] `requirements.txt`, `build.bat`, licence MIT, `.gitignore`
- [ ] Test des 33 sources sur un vrai PC Windows (`python main.py --diagnostic`)
- [ ] Création du dépôt GitHub public `ChaosDigits`
- [ ] Publication de la Release avec `ChaosDigits.exe` (+ empreinte SHA-256)
- [ ] Captures d'écran dans le README
- [ ] Version Linux (sources `/proc` et `/sys`)

---

## 📄 Licence

MIT — fais-en ce que tu veux, et amuse-toi !
