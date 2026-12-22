# -*- coding: utf-8 -*-
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, RACINE)
import chaosdigits as cd  # noqa: E402
from chaosdigits import chaos, sensors_common, sensors_linux, sensors_windows  # noqa: E402

SCRIPT = os.path.join(RACINE, "chaosdigits.py")


def seuil_chi2(ddl, z=3.719):
    return ddl * (1 - 2 / (9 * ddl) + z * math.sqrt(2 / (9 * ddl))) ** 3


def chi2(texte, alphabet):
    attendu = len(texte) / len(alphabet)
    return sum((texte.count(c) - attendu) ** 2 / attendu for c in alphabet)


def cli(*args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, encoding="utf-8", env=env)


def test_formules_et_sources():
    assert len(chaos.FORMULES) == 27 and len(sensors_windows.SOURCES) == 33 and len(sensors_linux.SOURCES_LINUX) == 17
    assert len(chaos.sources_du_systeme("win32")) == 33
    assert len(chaos.sources_du_systeme("linux")) == 24 and len(chaos.sources_du_systeme("darwin")) == 7
    for plateforme in ("win32", "linux", "darwin"):
        cles = {s[0] for s in chaos.sources_du_systeme(plateforme)}
        assert set(chaos.profil_recommande(plateforme)) <= cles and set(chaos.profil_rapide(plateforme)) <= cles
    for nom, f in chaos.FORMULES:
        for x in (0, 1, chaos.M64, 0x8000000000000000, int.from_bytes(os.urandom(8), "little")):
            y = f(x)
            assert isinstance(y, int) and 0 <= y <= chaos.M64, (nom, x)


def test_ascii():
    for v in (123, -5, 3.14, "héllo ° é", b"\xff\x00", (1, "à"), None):
        assert all(b < 128 for b in chaos.vers_ascii(v)), v
    graine, resultats = chaos.recolter(chaos.profil_rapide())
    assert len(resultats) == len(chaos.profil_rapide())
    assert all(b < 128 for b in graine)


def test_echec_sans_plantage():
    graine, resultats = chaos.recolter([s[0] for s in chaos.sources_du_systeme() if s[0] != "micro"])
    assert len(resultats) == len(chaos.sources_du_systeme()) - (sys.platform == "win32")
    assert all(b < 128 for b in graine)
    ctx = sensors_common.Contexte(ps=sensors_windows.PowerShellCache())
    for source in sensors_windows.SOURCES + sensors_linux.SOURCES_LINUX:
        if source[0] != "micro":
            statut, _valeurs, resume, _duree = sensors_common.executer_source(source, ctx)
            assert statut in ("ok", "echec") and isinstance(resume, str), source[0]


def test_etat_jamais_fige():
    mo = chaos.MoulinMathematique(b"test")
    for _ in range(500):
        mo.tour()
    avant = list(mo.s)
    for _ in range(50):
        mo.tour()
    assert all(a != b for a, b in zip(avant, mo.s))


def chi2_confirme(tirer, alphabet):
    limite = seuil_chi2(len(alphabet) - 1)
    valeur = chi2(tirer(), alphabet)
    if valeur >= limite:
        print(f"  chi2 {valeur:.1f} >= {limite:.1f} : second tirage indépendant")
        valeur = chi2(tirer(), alphabet)
    return valeur, limite


def test_sans_biais():
    for mode in cd.MODES:
        for nom, alphabet in cd.ALPHABETS.items():
            def tous():
                return "".join(cd.codes("X" * 20, 5000, nom, safe=False, mode=mode))

            def premiers():
                return "".join(c[0] for c in cd.codes("X" * 6, 20000, nom, safe=False, mode=mode))

            assert set(tous()) == set(alphabet), (mode, nom)
            valeur, limite = chi2_confirme(tous, alphabet)
            print(f"  chi2 {mode:<6} {nom:<8} = {valeur:6.1f} (< {limite:.1f})")
            assert valeur < limite, (mode, nom, valeur)
            valeur, limite = chi2_confirme(premiers, alphabet)
            assert valeur < limite, (mode, nom, "premiers", valeur)

        def dense():
            return "".join(cd.codes("XXXX", 6000, "chiffres", safe=False, mode=mode))

        valeur, limite = chi2_confirme(dense, "0123456789")
        assert valeur < limite, (mode, "dense", valeur)


def test_autocorrelation_et_avalanche():
    chiffres = [int(c) for c in "".join(cd.codes("X" * 100, 1000, "chiffres"))]
    n, moy = len(chiffres), sum(chiffres) / len(chiffres)
    auto = (sum((chiffres[i] - moy) * (chiffres[i + 1] - moy) for i in range(n - 1))
            / sum((x - moy) ** 2 for x in chiffres))
    assert abs(auto) < 4 / math.sqrt(n)
    a, b = chaos.MoulinMathematique(b"graine-A"), chaos.MoulinMathematique(b"graine-B")
    bits = sum(bin(a.mot() ^ b.mot()).count("1") for _ in range(200))
    assert 0.45 < bits / (200 * 64) < 0.55


def test_alphabets_sans_confusion():
    assert cd.ALPHABETS["chiffres"] == "0123456789"
    for nom in ("lettres", "alnum"):
        assert not set("0O1I") & set(cd.ALPHABETS[nom])
    assert len(cd.ALPHABETS["lettres"]) == 24 and len(cd.ALPHABETS["alnum"]) == 32


def test_motifs():
    for motif, alphabet, regex in (
            ("EKL-XXXX", "alnum", r"EKL-[2-9A-HJ-NP-Z]{4}"),
            ("PROMO-XXXX-XXXX", "alnum", r"PROMO-[2-9A-HJ-NP-Z]{4}-[2-9A-HJ-NP-Z]{4}"),
            ("XXXXX-XXXXX-XXXXX", "alnum", r"([2-9A-HJ-NP-Z]{5}-){2}[2-9A-HJ-NP-Z]{5}"),
            ("INV-XXXXXX", "alnum", r"INV-[2-9A-HJ-NP-Z]{6}"),
            ("XXXXXX", "chiffres", r"[0-9]{6}"),
            ("{x}-XX", "lettres", r"\{x\}-[A-HJ-NP-Z]{2}")):
        assert re.fullmatch(regex, cd.code(motif, alphabet)), motif
        assert all(re.fullmatch(regex, c) for c in cd.codes(motif, 200, alphabet)), motif
    assert len({cd.code("X" * 12) for _ in range(200)}) == 200
    assert len({cd.code("X" * 12, mode="chaos") for _ in range(200)}) == 200


def test_aucun_doublon():
    for motif, n, alphabet in (("EKL-XXXX", 1000, "alnum"), ("XX", 99, "chiffres"), ("XXX", 999, "chiffres"),
                               ("XX", 60, "chiffres"), ("X", 23, "lettres"), ("XXXX", 6000, "chiffres")):
        liste = cd.codes(motif, n, alphabet)
        assert len(liste) == n and len(set(liste)) == n, (motif, n)
    exemple = cd.exemple("XX", "chiffres")
    assert sorted(cd.codes("XX", 99, "chiffres")) == [f"{i:02d}" for i in range(100) if f"{i:02d}" != exemple]


def test_erreurs_claires():
    for args, message in ((("XX", 100, "chiffres"), "Pattern too short for that many codes: add more X."),
                          (("EKL-", 5), "Pattern without X: add at least one X."),
                          (("EKL-XXXX", 0), "The number of codes must be at least 1."),
                          (("EKL-XXXX", 5, "emoji"), 'Unknown alphabet: choose "chiffres" (digits), "lettres" (letters) or "alnum".'),
                          (("EKL-XXXX", "5"), "The number of codes must be a whole number, for example 50."),
                          ((None, 5), 'The pattern must be text, for example "EKL-XXXX".')):
        try:
            cd.codes(*args)
        except (TypeError, ValueError) as e:
            assert str(e) == message, (args, str(e))
        else:
            raise AssertionError(f"aucune erreur pour {args}")


def test_vitesse():
    cd.code("EKL-XXXX", mode="chaos")
    for mode in cd.MODES:
        for motif in ("XXXXX-XXXXX-XXXXX-XXXXX", "PROMO-XXXX", "X" * 16):
            t0 = time.perf_counter()
            cd.codes(motif, 1000, mode=mode)
            duree = time.perf_counter() - t0
            print(f"  1000 × {motif} ({mode}) : {duree * 1000:.0f} ms")
            assert duree < 0.5, (mode, motif)


def test_cli():
    r = cli("EKL-XXXX", "-n", "50")
    lignes = r.stdout.splitlines()
    assert r.returncode == 0 and r.stderr == ""
    assert len(lignes) == 50 and len(set(lignes)) == 50
    assert all(re.fullmatch(r"EKL-[2-9A-HJ-NP-Z]{4}", c) for c in lignes)

    r = cli("EKL-XXXX", "-n", "50", "--json")
    donnees = json.loads(r.stdout)
    assert r.returncode == 0 and isinstance(donnees, list) and len(set(donnees)) == 50

    r = cli("XXXXXX", "-n", "5", "--alphabet", "chiffres", "--csv")
    lignes = r.stdout.splitlines()
    assert r.returncode == 0 and lignes[0] == "number,code,date and time" and all(re.fullmatch(r"\d+,\d{6},[0-9: -]{19}", c) for c in lignes[1:]) 
    assert len(lignes) == 6

    with tempfile.TemporaryDirectory() as dossier:
        chemin = os.path.join(dossier, "codes.txt")
        r = cli("INV-XXXXXX", "-n", "20", "-o", chemin)
        assert r.returncode == 0 and r.stdout == ""
        with open(chemin, encoding="utf-8") as f:
            assert len(set(f.read().split())) == 20

    for args in (["XX", "-n", "1000", "--alphabet", "chiffres"], ["EKL-"], [], ["EKL-XXXX", "-n", "abc"],
                 ["EKL-XXXX", "--alphabet", "grec"], ["EKL-XXXX", "--json", "--csv"]):
        r = cli(*args)
        assert r.returncode == 1 and r.stdout == "" and r.stderr.startswith("Error: "), (args, r)
    assert "add more X" in cli("XX", "-n", "1000", "--alphabet", "chiffres").stderr

    r = cli("--help")
    assert r.returncode == 0 and r.stdout.count("chaosdigits \"") >= 3
    assert "Erreur : " in cli("EKL-", "--lang", "fr").stderr


if __name__ == "__main__":
    for nom, test in list(globals().items()):
        if nom.startswith("test_") and callable(test):
            test()
            print(f"OK  {nom}")
    print("TOUS LES TESTS SONT PASSÉS")
