# -*- coding: utf-8 -*-
import csv
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
import zlib

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

import chaosdigits as cd  # noqa: E402
from chaosdigits import core, i18n, registry, words  # noqa: E402
from chaosdigits.sensors_common import CATEGORIES  # noqa: E402
from chaosdigits.sensors_linux import SOURCES_LINUX  # noqa: E402
from chaosdigits.ui.theme import PRESETS  # noqa: E402

PAQUET = os.path.join(RACINE, "chaosdigits")


def sources_windows():
    try:
        from chaosdigits.sensors_windows import SOURCES
    except (ImportError, ValueError):
        return []
    return SOURCES


def fichiers_python():
    for dossier, _sous, fichiers in os.walk(PAQUET):
        for f in sorted(fichiers):
            if f.endswith(".py"):
                yield os.path.join(dossier, f)
    yield os.path.join(RACINE, "main.py")
    yield os.path.join(RACINE, "chaosdigits.py")


def cli(*args, env=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {}))
    return subprocess.run([sys.executable, "-m", "chaosdigits"] + list(args), capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=120, cwd=RACINE)


def test_langues_completes():
    assert cd.LANGUES == ("en", "fr", "de", "ar", "ja", "zh", "ko", "it", "es", "hi")
    assert set(i18n.TEXTES) == set(cd.LANGUES) == set(cd.NOMS_LANGUES)
    reference = i18n.TEXTES["en"]
    for lang, table in i18n.TEXTES.items():
        assert set(table) == set(reference), (lang, sorted(set(reference) ^ set(table)))
        for cle, valeur in table.items():
            assert isinstance(valeur, str) and valeur.strip(), (lang, cle)
            attendus = set(re.findall(r"\{(\w+)\}", reference[cle]))
            assert set(re.findall(r"\{(\w+)\}", valeur)) == attendus, (lang, cle)
    for s in sources_windows() + SOURCES_LINUX:
        assert s[2] in reference, s[0]
    for cat in CATEGORIES:
        assert "cat_" + cat in reference
    for p in PRESETS:
        assert "preset_" + p[0] in reference


def test_aucun_texte_en_dur_hors_dictionnaire():
    for nom in fichiers_python():
        if nom.endswith("i18n.py"):
            continue
        with open(nom, encoding="utf-8") as f:
            source = f.read()
        for interdit in ("Clique sur Générer", "Tout copier", "Copié !", "Rien à copier", "Enregistré :",
                         "Copy all", "Nothing to copy", "Click Generate"):
            assert interdit not in source, (nom, interdit)


def test_langue_systeme_et_repli():
    ancien = {k: os.environ.get(k) for k in ("CHAOSDIGITS_LANG", "LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")}
    try:
        for k in ancien:
            os.environ.pop(k, None)
        os.environ["CHAOSDIGITS_LANG"] = "ja"
        assert cd.langue_systeme() == "ja"
        os.environ["CHAOSDIGITS_LANG"] = "klingon"
        assert cd.langue_systeme() in cd.LANGUES
    finally:
        for k, v in ancien.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    assert cd.texte("copied", "fr", code="A") == "Copié ! A"
    assert cd.texte("copied", "xx", code="A") == "Copied! A"
    for lang in cd.LANGUES:
        assert cd.texte("ready_many", lang, n=7).count("7") == 1, lang


def test_filtre_cent_mille_codes():
    mots = core.mots_genants()
    assert len(mots) >= 80 and all(re.fullmatch(r"[A-Z]+", m) for m in mots)
    source = "".join(open(nom, encoding="utf-8").read() for nom in fichiers_python())
    for mot in ("FUCK", "MERDE", "PUTA", "SCHEISSE", "CAZZO", "CONNARD"):
        assert mot in mots and mot not in source and mot.lower() not in source, mot
    assert cd.contient_mot_genant("AB-FUCK") and cd.contient_mot_genant("PUT4") and cd.contient_mot_genant("5H1T")
    assert cd.contient_mot_genant("c4zz0") and not cd.contient_mot_genant("4821-9375")
    exemple_mot = re.compile("|".join(mots))
    debut = time.perf_counter()
    for motif, alphabet in (("XXXX", "lettres"), ("XXXXXXXX", "alnum")):
        liste = cd.codes(motif, 50000, alphabet)
        normal = [c.translate(str.maketrans("01345", "OIEAS")) for c in liste]
        assert not any(exemple_mot.search(c) for c in normal), motif
        brut = cd.codes(motif, 50000, alphabet, safe=False)
        assert any(exemple_mot.search(c.translate(str.maketrans("01345", "OIEAS"))) for c in brut), motif
    print(f"  100 000 codes filtrés en {time.perf_counter() - debut:.1f} s")
    assert all(not cd.contient_mot_genant(c, core._masque(core._analyser("SEXY-XXXX")[3]))
               for c in cd.codes("SEXY-XXXX", 300))


def test_exemple_jamais_produit():
    for motif, alphabet in (("X", "alnum"), ("X", "chiffres"), ("XX", "chiffres"), ("X", "lettres")):
        ex = cd.exemple(motif, alphabet)
        total = len(cd.ALPHABETS[alphabet]) ** motif.count("X")
        for _ in range(3):
            liste = cd.codes(motif, total - 1, alphabet, safe=False)
            assert ex not in liste and len(set(liste)) == total - 1, motif
    assert cd.exemple(cd.motif_simple("SOLDES", "-", 5)) == "SOLDES-7K3P9"
    assert cd.exemple(cd.motif_simple("PROMO", "-", 5)) == "PROMO-7K3P9"
    assert cd.exemple(cd.motif_simple("PROMO", "-", 6)) == "PROMO-7K3P9Q"
    assert cd.exemple("LOT-####-XX", start=42) == "LOT-0042-7K"
    assert cd.exemple("XXXXXX", "chiffres") == "482193"
    assert cd.exemple(memorable=True) == "blue-tiger-4821"
    assert cd.exemple(memorable=True, lang="fr", words=3) == "bleu-tigre-riviere-4821"
    assert cd.exemple(memorable=True) not in cd.codes(n=2000, memorable=True)


def test_motif_simple():
    assert cd.motif_simple("PROMO", "-", 5) == "PROMO-XXXXX"
    assert cd.motif_simple("SOLDES", "-", 5) == "SOLDES-XXXXX"
    assert cd.motif_simple("", "-", 20) == "XXXXX-XXXXX-XXXXX-XXXXX"
    assert cd.motif_simple("", "", 16) == "X" * 16
    assert cd.motif_simple("PROMO", "", 5) == "PROMOXXXXX"
    assert cd.motif_simple("PROMO", " ", 5) == "PROMO XXXXX"
    assert cd.motif_simple("A", ".", 8) == "A.XXXX.XXXX"
    assert cd.motif_simple("A", "_", 12) == "A_XXXX_XXXX_XXXX"
    for prefixe in ("XMAS", "N#1", "a\\b"):
        motif = cd.motif_simple(prefixe, "-", 4)
        assert all(c.startswith(prefixe + "-") for c in cd.codes(motif, 50)), prefixe
    for longueur in core.LONGUEURS:
        assert cd.motif_simple("P", "-", longueur).count("X") == longueur


def test_controle_tables():
    for alphabet, symboles in cd.ALPHABETS.items():
        table, n = core._table_controle(alphabet), len(symboles)
        for x in range(n):
            assert sorted(table[x]) == list(range(n)) and sorted(r[x] for r in table) == list(range(n))
            assert table[x][x] == 0
        for c in range(n):
            for x in range(n):
                for y in range(n):
                    if x != y:
                        assert table[table[c][x]][y] != table[table[c][y]][x], (alphabet, c, x, y)


def test_controle_detecte_erreurs():
    for alphabet in cd.ALPHABETS:
        symboles = cd.ALPHABETS[alphabet]
        for motif in ("EKL-XXXX", "XXXXX-XXXXX", "XXXXXX"):
            for c in cd.codes(motif, 25, alphabet, check=True):
                assert cd.verify(c, alphabet), c
                for i, ch in enumerate(c):
                    if ch not in symboles:
                        continue
                    for autre in symboles:
                        if autre != ch:
                            assert not cd.verify(c[:i] + autre + c[i + 1:], alphabet), (c, i, autre)
                    if i + 1 < len(c) and c[i + 1] in symboles and c[i + 1] != ch:
                        assert not cd.verify(c[:i] + c[i + 1] + ch + c[i + 2:], alphabet), (c, i)
    assert cd.verify("482193" + cd.caractere_controle("482193", "chiffres"), "chiffres")
    assert not cd.verify("") and not cd.verify(None) and not cd.verify("A")
    assert re.fullmatch(r"EKL-[2-9A-HJ-NP-Z]{4}-[2-9A-HJ-NP-Z]", cd.code("EKL-XXXX", check=True))
    assert re.fullmatch(r"\d{6}-\d", cd.code("XXXXXX", "chiffres", check=True))
    assert re.fullmatch(r"A_[2-9A-HJ-NP-Z]{4}_[2-9A-HJ-NP-Z]", cd.code("A_XXXX", check=True))
    for c in cd.codes(n=50, memorable=True, check=True):
        assert cd.verify(c, "chiffres"), c


def test_memorables():
    for lang in ("en", "fr"):
        mots = words.MOTS[lang].split()
        assert 450 <= len(mots) <= 700 and len(set(mots)) == len(mots), lang
        assert all(re.fullmatch(r"[a-z]{2,12}", m) for m in mots), lang
        assert not set(m.upper() for m in mots) & set(core.mots_genants()), lang
        ensemble = set(mots)
        for nb in (2, 3):
            liste = cd.codes(n=500, memorable=True, words=nb, lang=lang)
            assert len(set(liste)) == 500
            for c in liste:
                morceaux = c.split("-")
                assert len(morceaux) == nb + 1 and re.fullmatch(r"\d{4}", morceaux[-1]), c
                assert all(m in ensemble for m in morceaux[:-1]), c
    assert all(c.startswith("VIP_") and c.count("_") == 3 for c in cd.codes("VIP", 20, memorable=True, sep="_"))
    assert cd.codes(n=3, memorable=True, lang="ja")[0].split("-")[0] in words.MOTS["en"].split()
    for erreur in (lambda: cd.codes(n=3, memorable=True, words=4), lambda: cd.codes(n=0, memorable=True)):
        try:
            erreur()
        except ValueError:
            pass
        else:
            raise AssertionError


def test_registre_entre_deux_lancements():
    with tempfile.TemporaryDirectory() as dossier:
        base = os.path.join(dossier, "codes.db")
        r1 = cli("XX", "-n", "60", "--alphabet", "chiffres", "--registry", base)
        r2 = cli("XX", "-n", "39", "--alphabet", "chiffres", "--registry", base)
        a, b = r1.stdout.split(), r2.stdout.split()
        assert r1.returncode == r2.returncode == 0 and len(a) == 60 and len(b) == 39
        assert not set(a) & set(b) and len(set(a) | set(b)) == 99
        r3 = cli("XX", "-n", "1", "--alphabet", "chiffres", "--registry", base)
        assert r3.returncode == 1 and "Not enough free combinations" in r3.stderr, r3.stderr
        registre = registry.Registre(base)
        assert registre.compter() == 99
        registre.fermer()
        cd.vider_registre(base)
        assert len(cd.codes("XX", 99, "chiffres", registry=base)) == 99
        premiers = set(cd.codes("EKL-XXXX", 300, registry=base))
        seconds = set(cd.codes("EKL-XXXX", 300, registry=base))
        assert not premiers & seconds
        numerotes = cd.codes("N-##-X", 9, "chiffres", registry=base)
        assert not set(numerotes) & set(cd.codes("N-##-X", 1, "chiffres", registry=base))
        try:
            cd.codes("EKL-XXXX", 5, registry=os.path.join(base, "impossible", "x.db"))
        except ValueError as e:
            assert "registry" in str(e)
        else:
            raise AssertionError("registre impossible accepté")
    os.environ["XDG_DATA_HOME"] = os.path.join(tempfile.gettempdir(), "cd-test-donnees")
    if sys.platform.startswith("linux"):
        assert cd.registre_par_defaut().startswith(os.environ["XDG_DATA_HOME"])


def test_numerotation():
    liste = cd.codes("LOT-####-XXXX", 12)
    assert [c[:8] for c in liste] == [f"LOT-{i:04d}" for i in range(1, 13)]
    assert all(re.fullmatch(r"LOT-\d{4}-[2-9A-HJ-NP-Z]{4}", c) for c in liste)
    assert cd.codes("A#-X", 3, start=8, safe=False)[2].startswith("A10-")
    assert [c[:3] for c in cd.codes("##-X", 3, start=0)] == ["00-", "01-", "02-"]
    assert len(cd.codes("N-###-X", 200, "chiffres")) == 200
    tous = cd.codes("LOT-####-XXXX", 9999)
    assert len(set(tous)) == 9999 and tous[454].startswith("LOT-0455-")
    assert not any(cd.contient_mot_genant(c[9:]) for c in tous)
    r = cli("INV-###-XX", "-n", "3", "--start", "41")
    assert r.returncode == 0 and [c[:7] for c in r.stdout.split()] == ["INV-041", "INV-042", "INV-043"]
    assert cli("####", "-n", "3").returncode == 1


def test_csv_bom_et_colonnes():
    with tempfile.TemporaryDirectory() as dossier:
        chemin = os.path.join(dossier, "codes.csv")
        r = cli("EKL-XXXX", "-n", "20", "--csv", "-o", chemin)
        assert r.returncode == 0
        with open(chemin, "rb") as f:
            assert f.read(3) == b"\xef\xbb\xbf"
        with open(chemin, encoding="utf-8-sig", newline="") as f:
            lignes = list(csv.reader(f))
        assert lignes[0] == ["number", "code", "date and time"] and len(lignes) == 21
        assert [l[0] for l in lignes[1:]] == [str(i) for i in range(1, 21)]
        assert all(re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", l[2]) for l in lignes[1:])
        chemin = os.path.join(dossier, "fr.csv")
        cd.ecrire_csv(["A-1", "B-2"], chemin, "fr")
        with open(chemin, encoding="utf-8-sig", newline="") as f:
            lignes = list(csv.reader(f, delimiter=";"))
        assert lignes[0] == ["numéro", "code", "date et heure"] and lignes[2][:2] == ["2", "B-2"]
    assert not cli("EKL-XXXX", "-n", "2", "--csv").stdout.startswith("\ufeff")


def test_qr_png():
    for longueur, version in ((1, 1), (14, 1), (15, 2), (26, 2), (42, 3), (62, 4), (84, 5), (106, 6), (122, 7),
                              (152, 8), (180, 9), (213, 10)):
        m = cd.qr_matrice("A" * longueur)
        assert len(m) == 17 + 4 * version, (longueur, len(m))
    try:
        cd.qr_matrice("A" * 214)
    except ValueError:
        pass
    else:
        raise AssertionError
    donnees = cd.qr_png("EKL-7K3P")
    assert donnees.startswith(b"\x89PNG\r\n\x1a\n") and donnees[12:16] == b"IHDR"
    largeur = int.from_bytes(donnees[16:20], "big")
    assert largeur == (21 + 8) * 8
    debut = donnees.index(b"IDAT") + 4
    brut = zlib.decompress(donnees[debut:donnees.index(b"IEND") - 8])
    assert len(brut) == largeur * (1 + (largeur + 7) // 8)
    with tempfile.TemporaryDirectory() as dossier:
        chemin = os.path.join(dossier, "q.png")
        assert cd.qr_png("EKL-7K3P", chemin) == open(chemin, "rb").read()
        archive = zipfile.ZipFile(io.BytesIO(cd.qr_zip(["A/B", "A_B", "X"])))
        assert archive.namelist() == ["A_B.png", "A_B-2.png", "X.png"]
        r = cli("TICKET-XXXXX", "-n", "4", "--qr", os.path.join(dossier, "qr"))
        assert r.returncode == 0 and len(r.stdout.split()) == 4
        assert sorted(os.listdir(os.path.join(dossier, "qr"))) == sorted(c + ".png" for c in r.stdout.split())


def test_qr_decodable():
    try:
        import zxingcpp
        from PIL import Image
    except ImportError:
        if os.environ.get("CI"):
            raise
        print("  (zxing-cpp absent : décodage vérifié seulement dans la CI)")
        return
    textes = []
    for motif in ("X" * 4, "EKL-XXXX", "PROMO-XXXXX", "XXXXX-XXXXX-XXXXX-XXXXX", "TICKET-" + "X" * 30,
                  "X" * 60, "LONG-" + "X" * 100, "X" * 150, "X" * 200):
        textes += cd.codes(motif, 6)
    textes += cd.codes(n=4, memorable=True) + ["Café-é", "日本語-XXXX"]
    for t in textes:
        image = Image.open(io.BytesIO(cd.qr_png(t, echelle=4)))
        lus = zxingcpp.read_barcodes(image, formats=zxingcpp.BarcodeFormat.QRCode)
        assert [r.text for r in lus] == [t], (t, [r.text for r in lus])
    print(f"  {len(textes)} QR codes décodés par zxing-cpp")
    assert len(textes) >= 50


def test_vitesse_options():
    cd.code("X")
    for options in ({}, {"check": True}, {"memorable": True}, {"check": True, "memorable": True}):
        debut = time.perf_counter()
        liste = cd.codes(None if options.get("memorable") else "PROMO-XXXX-XXXX", 1000, **options)
        duree = time.perf_counter() - debut
        print(f"  1000 codes {options or 'défaut'} : {duree * 1000:.0f} ms")
        assert duree < 0.5 and len(set(liste)) == 1000
    debut = time.perf_counter()
    cd.qr_zip(cd.codes("TICKET-XXXXX-XXXXX", 100))
    print(f"  100 QR en zip : {(time.perf_counter() - debut) * 1000:.0f} ms")


def test_cli_v4():
    r = cli("--verify", cd.code("EKL-XXXX", check=True))
    assert r.returncode == 0 and r.stdout.strip() == "valid"
    r = cli("--verify", "EKL-AAAA-A", "--lang", "fr")
    assert r.returncode == 1 and r.stdout.strip() == "invalide"
    r = cli("--memorable", "-n", "5", "--words", "3")
    assert r.returncode == 0 and all(len(c.split("-")) == 4 for c in r.stdout.split())
    r = cli("EKL-XXXX", "-n", "3", "--no-filter", "--check")
    assert r.returncode == 0 and all(cd.verify(c) for c in r.stdout.split())
    r = cli("EKL-XXXX", "--lang", "xx")
    assert r.returncode == 1 and r.stderr.startswith("Error: ")
    r = cli("EKL-", "--lang", "de")
    assert r.returncode == 1 and r.stderr.startswith(cd.texte("cli_error", "de", message=""))
    for lang in cd.LANGUES:
        r = cli("--help", "--lang", lang)
        assert r.returncode == 0 and cd.texte("cli_h_check", lang)[:12] in r.stdout, lang


def test_web_v4():
    p = subprocess.Popen([sys.executable, "-m", "chaosdigits", "--web", "--no-browser", "--port", "0"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"), cwd=RACINE)
    try:
        url = p.stdout.readline().split(": ", 1)[1].strip()

        def poster(chemin, donnees):
            req = urllib.request.Request(url + chemin, method="POST", data=json.dumps(donnees).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.headers.get("Content-Type"), r.read()

        page = urllib.request.urlopen(url, timeout=10).read().decode("utf-8")
        for lang in cd.LANGUES:
            assert cd.NOMS_LANGUES[lang] in page
        _type, corps = poster("api/exemple", {"motif": "SOLDES-XXXXX"})
        assert json.loads(corps)["exemple"] == "SOLDES-7K3P9"
        _type, corps = poster("api/codes", {"motif": "LOT-##-XXXX", "n": 5, "check": True, "start": 7})
        liste = json.loads(corps)["codes"]
        assert liste[0].startswith("LOT-07-") and all(cd.verify(c) for c in liste)
        _type, corps = poster("api/codes", {"memorable": True, "motif": "", "n": 3, "words": 3, "lang": "fr"})
        assert all(len(c.split("-")) == 4 for c in json.loads(corps)["codes"])
        _type, corps = poster("api/verifier", {"code": liste[0]})
        assert json.loads(corps) == {"valide": True}
        type_contenu, corps = poster("api/zip", {"codes": liste})
        assert type_contenu == "application/zip" and len(zipfile.ZipFile(io.BytesIO(corps)).namelist()) == 5
        type_contenu, corps = poster("api/csv", {"codes": liste, "lang": "de"})
        assert corps.startswith(b"\xef\xbb\xbf") and "Datum" in corps.decode("utf-8-sig")
        with urllib.request.urlopen(url + "api/qr?code=EKL-7K3P", timeout=10) as r:
            assert r.headers.get("Content-Type") == "image/png" and r.read().startswith(b"\x89PNG")
        try:
            poster("api/codes", {"motif": "EKL", "n": 1, "lang": "ja"})
        except urllib.error.HTTPError as e:
            assert json.loads(e.read())["erreur"] == cd.texte("err_no_x", "ja")
        else:
            raise AssertionError
    finally:
        p.terminate()
        p.wait(10)


if __name__ == "__main__":
    for nom, test in list(globals().items()):
        if nom.startswith("test_") and callable(test):
            test()
            print(f"OK  {nom}")
    print("TOUS LES TESTS SONT PASSÉS")
