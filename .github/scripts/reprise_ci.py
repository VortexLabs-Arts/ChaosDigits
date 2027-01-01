# -*- coding: utf-8 -*-
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(os.path.dirname(ICI))
REGLAGES = {"langue": "fr", "theme": "sombre"}


def verifier(nom, ok, detail=""):
    print(f"{'OK   ' if ok else 'ÉCHEC'} {nom} {detail}", flush=True)
    if not ok:
        sys.exit(1)


def attendre(condition, duree=20):
    fin = time.time() + duree
    while not condition() and time.time() < fin:
        time.sleep(.1)
    return condition()


def chemins(dossier, nom):
    if sys.platform == "win32":
        return os.path.join(dossier, nom, "registre.db"), os.path.join(dossier, nom, "config.json")
    return os.path.join(dossier, nom.lower(), "registre.db"), os.path.join(dossier, nom.lower(), "config.json")


def codes_de(chemin):
    if not os.path.isfile(chemin):
        return set()
    base = sqlite3.connect(chemin, timeout=5)
    try:
        return {r[0] for r in base.execute("SELECT code FROM codes")}
    except sqlite3.OperationalError:
        return set()
    finally:
        base.close()


def lire_json(chemin):
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def verifier_reprise(dossier, donnes, config):
    (ancien, vieille_config), (nouveau, nouvelle_config) = chemins(dossier, "ChaosDigits"), chemins(dossier, "ShintMikuji")
    verifier("les codes de la 5.0.0 sont dans le nouveau registre",
             attendre(lambda: codes_de(nouveau) == donnes and not os.path.exists(ancien)), len(codes_de(nouveau)))
    verifier("anciens fichiers retirés", not os.path.exists(ancien) and not os.path.exists(vieille_config))
    verifier("réglages repris", lire_json(nouvelle_config) == config, config)


def outil(chemin, exe, captures, appdata):
    sys.argv = [chemin, exe, captures]
    spec = importlib.util.spec_from_file_location("exe_ci", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.APPDATA = appdata
    return module


def ecrire_champ(p, champ, valeur):
    p.clic(champ)
    p.ecrire(valeur)
    champ.delete(0, "end")
    champ.insert(0, valeur)


def preparer(o, p, n):
    """Two-digit codes (99 possible ones), registry ticked."""
    m = p.miroir
    p.preset(3)
    p.panneau("options")
    p.clic(o.widget_de(p, "opt_unique"), 12)
    m.var_unique.set(True)
    p.clic(m.lien_motif)
    m._basculer_motif()
    p.vivre(.3)
    p.panneau("options")
    ecrire_champ(p, m.motif, "XX")
    m._reglage_change()
    ecrire_champ(p, m.nombre, str(n))


def phase_ancien(sources, exe, captures, appdata):
    o = outil(os.path.join(sources, ".github", "scripts", "exe_ci.py"), exe, captures, appdata)
    p = o.Pilote()
    p.lancer()
    verifier("ChaosDigits.exe 5.0.0 s'ouvre", p.h)
    p.langue("fr")
    preparer(o, p, 50)
    p.generer()
    donnes = p.tout_copier()
    p.capture("reprise-1-version-5.0.0")
    verifier("50 codes créés avec le vrai .exe 5.0.0", codes_de(chemins(appdata, "ChaosDigits")[0]) == set(donnes)
             and len(set(donnes)) == 50, donnes[:5])
    p.fermer()
    with open(os.path.join(appdata, "donnes.json"), "w", encoding="utf-8") as f:
        json.dump(donnes, f)


def phase_nouveau(exe, captures, appdata):
    o = outil(os.path.join(ICI, "exe_ci.py"), exe, captures, appdata)
    donnes = set(lire_json(os.path.join(appdata, "donnes.json")))
    config = dict(lire_json(chemins(appdata, "ChaosDigits")[1]), **REGLAGES)
    with open(chemins(appdata, "ChaosDigits")[1], "w", encoding="utf-8") as f:
        json.dump(config, f)
    p = o.Pilote()
    p.miroir._choisir_langue("fr")
    p.vivre(.8)
    p.lancer()
    verifier("ShintMikuji.exe s'ouvre", p.h)
    verifier_reprise(appdata, donnes, config)
    fond = tuple(int(o.fenetre.THEMES["sombre"]["fond"][i:i + 2], 16) for i in (1, 3, 5))
    verifier("thème sombre gardé à l'écran", p.image().convert("RGB").getpixel((4, p.taille()[1] - 4)) == fond, fond)
    p.capture("reprise-2-premier-lancement")
    preparer(o, p, 49)
    p.generer()
    nouveaux = p.tout_copier()
    p.capture("reprise-3-les-49-codes-restants")
    tous = {f"{i:02d}" for i in range(100)} - {o.cd.exemple("XX", "chiffres")}
    verifier("les 49 codes restants, aucun des 50 anciens", len(nouveaux) == 49 and set(nouveaux) == tous - donnes,
             nouveaux[:5])
    xlsx = os.path.join(appdata, "codes.xlsx")
    p.clic(p.miroir.btn_enregistrer)
    o.touche("bas")
    o.touche("bas")
    o.touche("entree")
    verifier("fichier Excel enregistré", p.fichier(xlsx))
    with o.zipfile.ZipFile(xlsx) as z:
        feuille, classeur = (z.read("xl/" + f).decode("utf-8") for f in ("worksheets/sheet1.xml", "workbook.xml"))
    zeros = [c for c in nouveaux if c.startswith("0")]
    verifier("Excel : zéros du début gardés, feuille ShintMikuji", 'name="ShintMikuji"' in classeur and zeros
             and all(f">{c}</t>" in feuille for c in nouveaux), zeros)
    p.vivre(2)
    ecrire_champ(p, p.miroir.nombre, "1")
    p.clic(p.miroir.bouton)
    p.vivre(.5)
    p.capture("reprise-4-plus-aucun-code")
    verifier("un code de plus est refusé", p.tout_copier() == nouveaux
             and codes_de(chemins(appdata, "ShintMikuji")[0]) == tous, len(tous))
    p.fermer()
    p.lancer()
    verifier("deuxième lancement : tout est encore là", p.h and codes_de(chemins(appdata, "ShintMikuji")[0]) == tous
             and lire_json(chemins(appdata, "ShintMikuji")[1]) == config)
    p.fermer()


def linux(sources, programme, captures):
    os.makedirs(captures, exist_ok=True)
    with tempfile.TemporaryDirectory() as dossier:
        env = dict(os.environ, XDG_DATA_HOME=dossier, XDG_CONFIG_HOME=dossier)

        def commande(paquet, n, cwd):
            return subprocess.run([sys.executable, "-m", paquet, "XX", "-n", str(n), "--alphabet", "digits", "--registry"],
                                  cwd=cwd, env=env, capture_output=True, text=True)

        donnes = set(commande("chaosdigits", 50, sources).stdout.split())
        verifier("50 codes créés avec la commande 5.0.0",
                 codes_de(chemins(dossier, "ChaosDigits")[0]) == donnes and len(donnes) == 50)
        with open(chemins(dossier, "ChaosDigits")[1], "w", encoding="utf-8") as f:
            json.dump(REGLAGES, f)
        p = subprocess.Popen([programme], env=env)
        try:
            verifier_reprise(dossier, donnes, REGLAGES)
            time.sleep(4)
            verifier("la fenêtre Linux reste ouverte", p.poll() is None)
            subprocess.run(["import", "-window", "root", os.path.join(captures, "reprise-linux.png")], check=True)
        finally:
            p.terminate()
            p.wait(20)
        nouveaux = set(commande("shintmikuji", 49, RACINE).stdout.split())
        verifier("les 49 codes restants, aucun des 50 anciens", len(nouveaux) == 49 and not nouveaux & donnes)
        verifier("un code de plus est refusé", commande("shintmikuji", 1, RACINE).returncode == 1)


def windows(sources, ancien_exe, nouvel_exe, captures):
    os.makedirs(captures, exist_ok=True)
    appdata = tempfile.mkdtemp(prefix="reprise-")
    for phase in (["ancien", sources, ancien_exe], ["nouveau", nouvel_exe]):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), *phase, captures, appdata])
        if r.returncode:
            sys.exit(r.returncode)


if __name__ == "__main__":
    {"windows": windows, "linux": linux, "ancien": phase_ancien, "nouveau": phase_nouveau}[sys.argv[1]](
        *map(os.path.abspath, sys.argv[2:]))
