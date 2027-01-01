# -*- coding: utf-8 -*-
import json
import os
import platform
import subprocess
import sys

MESURE = r"""
import json, sys, time
t = time.perf_counter()
cd = __import__(sys.argv[2])
importe = time.perf_counter() - t
lourds = sorted(m for m in sys.modules if m.split(".")[0] in ("ctypes", "tkinter", "customtkinter",
                "subprocess", "sqlite3") or m.startswith(sys.argv[2] + "."))
mode = sys.argv[1]
options = {"mode": "chaos"} if mode == "chaos" else {}
t = time.perf_counter()
cd.codes("PROMO-XXXX-XXXX", 1000, **options)
premier = time.perf_counter() - t
suivants = []
for _ in range(5):
    t = time.perf_counter()
    cd.codes("PROMO-XXXX-XXXX", 1000, **options)
    suivants.append(time.perf_counter() - t)
print(json.dumps({"import_ms": importe * 1000, "premier_ms": premier * 1000, "suivant_ms": min(suivants) * 1000,
                  "modules": lourds}))
"""


def paquet(dossier):
    return next(d for d in os.listdir(dossier) if os.path.isfile(os.path.join(dossier, d, "core.py")))


def mesurer(dossier, mode):
    essais, nom = [], paquet(dossier)
    for _ in range(5):
        r = subprocess.run([sys.executable, "-c", MESURE, mode, nom], cwd=dossier, capture_output=True, text=True)
        if r.returncode:
            return None
        essais.append(json.loads(r.stdout))
    return {"import_ms": min(e["import_ms"] for e in essais), "premier_ms": min(e["premier_ms"] for e in essais),
            "suivant_ms": min(e["suivant_ms"] for e in essais), "modules": essais[0]["modules"], "paquet": nom}


def fichiers(dossier):
    for racine, sous, noms in os.walk(dossier):
        sous[:] = [d for d in sous if d not in ("avant", ".git", "__pycache__", "build", "dist", ".venv")]
        for nom in noms:
            if nom.endswith(".py"):
                yield os.path.relpath(os.path.join(racine, nom), dossier)


def lignes(dossier):
    appli, appli_code, tests = 0, 0, 0
    for nom in fichiers(dossier):
        with open(os.path.join(dossier, nom), encoding="utf-8") as f:
            contenu = f.read().splitlines()
        if nom.startswith(("tests", ".github")):
            tests += len(contenu)
        else:
            appli += len(contenu)
            appli_code += sum(1 for l in contenu if l.strip() and not l.strip().startswith("#"))
    return appli, appli_code, tests


avant, apres = sys.argv[1], sys.argv[2]
print(f"## {platform.system()} {platform.release()}, Python {platform.python_version()}")
resultats = {"avant secure": mesurer(avant, "secure"), "après secure": mesurer(apres, "secure"),
             "après chaos": mesurer(apres, "chaos")}
print("| | import | 1000 codes (1er appel) | 1000 codes (appels suivants) | modules lourds importés |")
print("|---|---|---|---|---|")
for nom, m in resultats.items():
    if m:
        lourds = [x for x in m["modules"] if not x.startswith(m["paquet"] + ".") or x.split(".")[1] in (
            "chaos", "sensors_common", "sensors_windows", "sensors_linux", "ui", "web")]
        print(f"| {nom} | {m['import_ms']:.1f} ms | {m['premier_ms']:.1f} ms | {m['suivant_ms']:.1f} ms | "
              f"{', '.join(lourds) or 'aucun'} |")
print()
print("| | lignes appli | lignes de code appli (sans vides ni commentaires) | lignes tests + scripts CI |")
print("|---|---|---|---|")
for nom, dossier in (("avant (master)", avant), ("après (v5)", apres)):
    a, c, t = lignes(dossier)
    print(f"| {nom} | {a} | {c} | {t} |")
apres_m = resultats["après secure"]
assert apres_m["import_ms"] < 50, apres_m
assert not [x for x in apres_m["modules"] if x.split(".")[0] in ("ctypes", "tkinter", "customtkinter")], apres_m
