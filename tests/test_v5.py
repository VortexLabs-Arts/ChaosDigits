# -*- coding: utf-8 -*-
import io
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

import chaosdigits as cd  # noqa: E402
from chaosdigits import core, qr  # noqa: E402
from chaosdigits.core import HmacDrbg  # noqa: E402

NIST = (
    ("ca851911349384bffe89de1cbdc46e6831e44d34a4fb935ee285dd14b71a7488", "659ba96c601dc69fc902940805ec0ca8", "", "",
     "e528e9abf2dece54d47c7e75e5fe302149f817ea9fb4bee6f4199697d04d5b89d54fbb978a15b5c443c9ec21036d2460b6f73ebad0dc2"
     "aba6e624abf07745bc107694bb7547bb0995f70de25d6b29e2d3011bb19d27676c07162c8b5ccde0668961df86803482cb37ed6d5c0b"
     "b8d50cf1f50d476aa0458bdaba806f48be9dcb8"),
    ("79737479ba4e7642a221fcfd1b820b134e9e3540a35bb48ffae29c20f5418ea3", "3593259c092bef4129bc2c6c9e19f343", "", "",
     "cf5ad5984f9e43917aa9087380dac46e410ddc8a7731859c84e9d0f31bd43655b924159413e2293b17610f211e09f770f172b8fb693a"
     "35b85d3b9e5e63b1dc252ac0e115002e9bedfb4b5b6fd43f33b8e0eafb2d072e1a6fee1f159df9b51e6c8da737e60d5032dd30544ec5"
     "1558c6f080bdbdab1de8a939e961e06b5f1aca37"),
    ("d3cc4d1acf3dde0c4bd2290d262337042dc632948223d3a2eaab87da44295fbd", "0109b0e729f457328aa18569a9224921",
     "3c311848183c9a212a26f27f8c6647e40375e466a0857cc39c4e47575d53f1f6",
     "fcb9abd19ccfbccef88c9c39bfb3dd7b1c12266c9808992e305bc3cff566e4e4",
     "9c7b758b212cd0fcecd5daa489821712e3cdea4467b560ef5ddc24ab47749a1f1ffdbbb118f4e62fcfca3371b8fbfc5b0646b83e06bf"
     "bbab5fac30ea09ea2bc76f1ea568c9be0444b2cc90517b20ca825f2d0eccd88e7175538b85d90ab390183ca6395535d34473af6b5a5b"
     "88f5a59ee7561573337ea819da0dcc3573a22974"),
)


def python(code, *args):
    r = subprocess.run([sys.executable, "-c", code] + list(args), capture_output=True, text=True, encoding="utf-8",
                       cwd=RACINE, env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=120)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_import_leger():
    mesures = []
    for _ in range(7):
        sortie = json.loads(python(
            "import sys, time, json\n"
            "t = time.perf_counter()\n"
            "import chaosdigits\n"
            "d = time.perf_counter() - t\n"
            "from chaosdigits import code, codes, verify, qr_png, exemple, motif_simple\n"
            "print(json.dumps([d, sorted(m for m in sys.modules if m.split('.')[0] in ('ctypes', 'tkinter',"
            " '_tkinter', 'customtkinter', 'sqlite3', 'subprocess', 'http') or m.startswith("
            "('chaosdigits.chaos', 'chaosdigits.sensors', 'chaosdigits.ui', 'chaosdigits.web')))]))"))
        mesures.append(sortie[0])
        assert sortie[1] == [], sortie[1]
    print(f"  import chaosdigits : {min(mesures) * 1000:.1f} ms (meilleur de 7)")
    assert min(mesures) < 0.05, mesures


def test_mode_defaut_sans_capteur():
    with tempfile.TemporaryDirectory() as dossier:
        sortie = python(
            "import sys, chaosdigits as cd\n"
            "from chaosdigits import core\n"
            "lus = []\n"
            "vrai = core.TIRAGE_SUR.octets\n"
            "core.TIRAGE_SUR.octets = lambda n: lus.append(n) or vrai(n)\n"
            "cd.codes('EKL-XXXX', 50); cd.codes('XXXXXX', 10, alphabet='digits'); cd.codes('LOT-####-XXXX', 3)\n"
            "cd.codes(n=5, memorable=True, lang='fr'); c = cd.code('EKL-XXXX', check=True); cd.verify(c)\n"
            "cd.codes('EKL-XXXX', 5, registry=sys.argv[1]); cd.qr_png(c); cd.csv_texte([c])\n"
            "print(len(lus) > 0)\n"
            "print(sorted(m for m in sys.modules if m.startswith(('chaosdigits.chaos', 'chaosdigits.sensors',"
            " 'chaosdigits.ui', 'chaosdigits.web')) or m.split('.')[0] in ('ctypes', 'tkinter')))",
            os.path.join(dossier, "r.db"))
    assert sortie.split("\n")[:2] == ["True", "[]"], sortie


def test_mode_inconnu_refuse():
    for mode in ("fast", "", None, "CHAOS"):
        try:
            cd.codes("EKL-XXXX", 2, mode=mode)
        except (ValueError, TypeError) as e:
            assert str(e) == cd.texte("err_mode", "en"), e
        else:
            raise AssertionError(mode)
    try:
        cd.codes("EKL-XXXX", 2, mode="x", lang="fr")
    except ValueError as e:
        assert str(e) == cd.texte("err_mode", "fr")


def test_mode_chaos():
    from chaosdigits import chaos
    debut = time.perf_counter()
    liste = cd.codes("PROMO-XXXX-XXXX", 1000, mode="chaos")
    print(f"  1000 codes Mode Chaos (récolte comprise) : {(time.perf_counter() - debut) * 1000:.0f} ms")
    assert len(set(liste)) == 1000 and all(re.fullmatch(r"PROMO-[2-9A-HJ-NP-Z]{4}-[2-9A-HJ-NP-Z]{4}", c)
                                           for c in liste)
    assert all(cd.verify(c) for c in cd.codes("EKL-XXXX", 20, check=True, mode="chaos"))
    assert len(cd.codes(n=5, memorable=True, mode="chaos")) == 5
    assert cd.codes("LOT-####-XX", 3, mode="chaos")[2].startswith("LOT-0003-")
    assert cd.code("XXXXXX", "digits", mode="chaos").isdigit()
    assert chaos.melange(b"graine") != chaos.melange(b"graine")
    vrai = chaos.secrets.token_bytes
    try:
        chaos.secrets.token_bytes = lambda n: b"\x00" * n
        assert chaos.melange(b"graine") == chaos.melange(b"graine")
    finally:
        chaos.secrets.token_bytes = vrai
    assert len(chaos.melange(b"x")) == 64


def test_mode_chaos_cli():
    r = subprocess.run([sys.executable, "-m", "chaosdigits", "EKL-XXXX", "-n", "5", "--chaos", "--check"],
                       capture_output=True, text=True, cwd=RACINE, timeout=120)
    assert r.returncode == 0 and len(set(r.stdout.split())) == 5 and all(cd.verify(c) for c in r.stdout.split())
    r = subprocess.run([sys.executable, os.path.join(RACINE, "chaosdigits.py"), "EKL-XXXX", "-n", "3"],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and len(r.stdout.split()) == 3, r.stderr


def test_drbg_nist():
    for entropie, nonce, add1, add2, attendu in NIST:
        g = HmacDrbg(bytes.fromhex(entropie), bytes.fromhex(nonce))
        n = len(attendu) // 2
        g.generer(n, bytes.fromhex(add1))
        assert g.generer(n, bytes.fromhex(add2)).hex() == attendu
    g = HmacDrbg(b"\x01" * 32)
    assert len(g.octets(200000)) == 200000 and g.octets(0) == b""
    a, b = HmacDrbg(b"\x02" * 32), HmacDrbg(b"\x02" * 32)
    assert a.octets(64) == b.octets(64)
    a.reensemencer(b"\x03" * 32)
    assert a.octets(64) != b.octets(64)
    for erreur in (lambda: HmacDrbg(b"court"), lambda: g.generer(HmacDrbg.MAX_DEMANDE + 1)):
        try:
            erreur()
        except ValueError:
            pass
        else:
            raise AssertionError
    g._compteur = HmacDrbg.MAX_REENSEMENCEMENT + 1
    try:
        g.generer(1)
    except RuntimeError:
        pass
    else:
        raise AssertionError
    g.reensemencer(b"\x04" * 32)
    assert len(g.generer(1)) == 1


def test_chaos_sans_openssl():
    sortie = python("import sys\nsys.modules['_hashlib'] = None\nimport chaosdigits as cd\n"
                    "print(len(set(cd.codes('EKL-XXXX', 100, mode='chaos'))))")
    assert sortie.strip() == "100", sortie


def test_tirage_sans_biais():
    compte = {}
    for c in "".join(cd.codes("X" * 20, 2000, "letters", safe=False)):
        compte[c] = compte.get(c, 0) + 1
    attendu = 40000 / 24
    chi2 = sum((v - attendu) ** 2 / attendu for v in compte.values())
    assert len(compte) == 24 and chi2 < 60, chi2
    assert all(0 <= core.TIRAGE_SUR.entier_sous(b) < b for b in (1, 2, 3, 255, 257, 10 ** 30) for _ in range(20))


CARACTERES = ["ABCDEFGHJKLMNPQRSTUVWXYZ23456789-", "abcdefghijklmnopqrstuvwxyz0123456789 .,;:!?/+*%$#@&()[]{}'\"=_~|\\<>^`",
              "éèêàçùôîÉÀÇœæßüöäñ¿¡€£¥°", "日本語中文한국어漢字かなカナ", "العربيةمرحبا", "हिन्दीनमस्ते", "😀🎟️✅🚀"]


def _texte_aleatoire(rng, octets_max):
    while True:
        jeu = rng.choice(CARACTERES + ["".join(CARACTERES)])
        cible = rng.randint(1, octets_max)
        s = ""
        while len(s.encode()) < cible:
            s += rng.choice(jeu)
        while len(s.encode()) > octets_max:
            s = s[:-1]
        if s:
            return s


def test_qr_2000_decodes():
    try:
        import zxingcpp
        from PIL import Image
    except ImportError:
        if os.environ.get("CI"):
            raise
        print("  (zxing-cpp absent : 2000 QR décodés seulement dans la CI)")
        return
    capacite = {v: sum(nb * d for nb, d in blocs) - (3 if v >= 10 else 2) for v, (_ec, blocs) in qr._QR_M.items()}
    rng = random.Random(20261221)
    cas = []
    for v in sorted(capacite):
        bas = capacite[v - 1] + 1 if v > 1 else 1
        for i in range(200):
            while True:
                s = _texte_aleatoire(rng, capacite[v])
                if len(s.encode()) >= bas or i % 4 == 0:
                    break
            cas.append(s)
    cas += cd.codes("EKL-XXXX", 20) + cd.codes(n=10, memorable=True, lang="fr") + ["Café-é", "日本語-7K3P"]
    versions, echecs = {}, []
    debut = time.perf_counter()
    for s in cas:
        taille = len(qr.qr_matrice(s))
        versions[(taille - 17) // 4] = versions.get((taille - 17) // 4, 0) + 1
        image = Image.open(io.BytesIO(qr.qr_png(s, echelle=4)))
        lus = zxingcpp.read_barcodes(image, formats=zxingcpp.BarcodeFormat.QRCode)
        if len(lus) != 1 or lus[0].bytes != s.encode("utf-8") or lus[0].text != s:
            echecs.append(s)
    print(f"  {len(cas)} QR décodés en {time.perf_counter() - debut:.0f} s, versions {dict(sorted(versions.items()))}")
    assert not echecs, echecs[:5]
    assert len(cas) >= 2000 and sorted(versions) == list(range(1, 11)) and min(versions.values()) >= 100


def test_vitesse_1000_codes():
    from chaosdigits import chaos
    cd.codes("X", 1, mode="chaos")
    for mode in ("secure", "chaos"):
        durees = []
        for _ in range(5):
            debut = time.perf_counter()
            cd.codes("PROMO-XXXX-XXXX", 1000, mode=mode)
            durees.append(time.perf_counter() - debut)
        print(f"  1000 codes mode {mode} : {min(durees) * 1000:.1f} ms")
        assert min(durees) < 0.5
    assert chaos._ETAT.drbg is not None



def test_details_traduits():
    from chaosdigits import details, sensors_common, sensors_linux, sensors_windows
    francais = details.MODELES["fr"]
    assert set(details.MODELES) == set(cd.LANGUES) and len(set(francais)) == len(francais)
    for lang, modeles in details.MODELES.items():
        assert len(modeles) == len(francais), lang
        for modele, fr in zip(modeles, francais):
            assert sorted(re.findall(r"\{\d\}", modele)) == sorted(re.findall(r"\{\d\}", fr)), (lang, fr)
            assert details.traduire_detail(fr.format(*range(11, 19)), lang) == modele.format(*range(11, 19)), (lang, fr)
    t = details.traduire_detail
    assert t("OSError: aucun micro", "en") == "OSError: no microphone"
    assert t("RAM libre 5 Mo (7 % utilisée) ; batterie 80 %", "en") == "5 MB of RAM free (7% used) ; battery 80%"
    assert t("CPU: X, Y ; Carte mère: B 1", "en") == "CPU: X, Y ; Motherboard: B 1"
    assert t("batterie 80 % (Full), secteur branché", "en") == "battery 80% (Full), mains plugged in"
    assert t("OSError: [Errno 2] introuvable", "ja") == "OSError: [Errno 2] introuvable" and t("", "de") == ""
    for module in (sensors_common, sensors_linux, sensors_windows):
        with open(module.__file__, encoding="utf-8") as f:
            source = f.read()
        for message in re.findall(r'raise \w+Error\("([^"]+)"\)', source):
            assert t(message, "en") != message, message


def test_langue_du_lanceur():
    from chaosdigits.ui.lanceur import _langue
    assert _langue(["--diagnostic", "--lang", "ja"]) == _langue(["--lang=JA"]) == "ja"
    for argv in ([], ["--lang"], ["--lang", "xx"], ["--diagnostic"]):
        assert _langue(argv) == cd.langue_systeme(), argv


def test_diagnostic_traduit():
    r = subprocess.run([sys.executable, "-m", "chaosdigits", "--diagnostic", "--lang", "en"], capture_output=True,
                       text=True, encoding="utf-8", cwd=RACINE, timeout=120)
    assert r.returncode == 0, r.stderr
    details = [ligne.split(" ms  ", 1)[1] for ligne in r.stdout.splitlines() if re.search(r"\d ms  ", ligne)]
    francais = re.compile(r"mesures|adresses|libre|inactif|éléments|caractères|dérive|aucun|donnée|écritures|allumé"
                          r"|reçu|envoyé|perdus|fréquence |fenêtres|\blus\b|détectée|Carte mère|Modèle|précision|séquence")
    assert details and not [d for d in details if francais.search(d)], details


if __name__ == "__main__":
    for nom, test in list(globals().items()):
        if nom.startswith("test_") and callable(test):
            test()
            print(f"OK  {nom}")
    print("TOUS LES TESTS SONT PASSÉS")
