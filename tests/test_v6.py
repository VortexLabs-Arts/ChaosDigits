# -*- coding: utf-8 -*-
import contextlib
import csv
import io
import itertools
import json
import os
import re
import socket
import sqlite3
import stat
import string
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from unittest import mock

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

import shintmikuji as cd  # noqa: E402
from shintmikuji import core, words  # noqa: E402
from shintmikuji.cli import main  # noqa: E402
from shintmikuji.ui.theme import POISSONS, THEMES  # noqa: E402

CHIFFRES, LETTRES = string.digits, string.ascii_uppercase


def cli(*args, env=None, timeout=120):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {}))
    return subprocess.run([sys.executable, "-m", "shintmikuji"] + list(args), capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=timeout, cwd=RACINE)


@contextlib.contextmanager
def serveur_web(*args, env=None):
    p = subprocess.Popen([sys.executable, "-m", "shintmikuji", "--web", "--no-browser", "--port", "0", *args],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
                         env=dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {})), cwd=RACINE)
    try:
        yield p.stdout.readline().split(": ", 1)[1].strip()
    finally:
        p.terminate()
        p.communicate(timeout=20)


def dossier_isole():
    return tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) \
        else tempfile.TemporaryDirectory()


def maison(dossier):
    return {"XDG_DATA_HOME": dossier, "APPDATA": dossier, "HOME": dossier}


def registre_isole(dossier):
    sous = {"win32": "ShintMikuji", "darwin": "Library/Application Support/ShintMikuji"}.get(sys.platform, "shintmikuji")
    return os.path.join(dossier, sous, "registre.db")


def requete(url, donnees=None, entetes=None):
    corps = donnees if donnees is None or isinstance(donnees, bytes) else json.dumps(donnees).encode()
    req = urllib.request.Request(url, data=corps, headers={"Content-Type": "application/json", **(entetes or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


def confusions(alphabet, signes):
    etats = [core._reste_controle(c, alphabet) for c in cd.ALPHABETS[alphabet]]
    assert sorted(etats) == list(range(len(cd.ALPHABETS[alphabet])))
    fautes = set()
    for debut in cd.ALPHABETS[alphabet]:
        restes = {c: core._reste_controle(debut + c, alphabet) for c in signes}
        fautes |= {a + b for a, b in itertools.combinations(signes, 2) if restes[a] == restes[b]}
    return fautes


def echanges_manques(alphabet, signes):
    return {a + b for debut in cd.ALPHABETS[alphabet] for a, b in itertools.combinations(signes, 2)
            if core._reste_controle(debut + a + b, alphabet) == core._reste_controle(debut + b + a, alphabet)}


def test_controle_ne_neglige_aucun_signe():
    for alphabet in cd.ALPHABETS:
        for debut in cd.ALPHABETS[alphabet]:
            suites = {core._reste_controle(debut + c, alphabet) for c in CHIFFRES + LETTRES}
            assert len(suites) == len(cd.ALPHABETS[alphabet]), (alphabet, debut)
        for c in LETTRES:
            assert core._reste_controle(c.lower(), alphabet) == core._reste_controle(c, alphabet), c
        assert len({core._reste_controle("7" + c, alphabet) for c in "éüñ日한ह"}) > 1, alphabet


def test_controle_toutes_les_fautes_par_alphabet():
    for alphabet in cd.ALPHABETS:
        assert not confusions(alphabet, CHIFFRES) and not echanges_manques(alphabet, CHIFFRES), alphabet
    assert not confusions("alnum", LETTRES) and not echanges_manques("alnum", LETTRES)
    assert confusions("alnum", CHIFFRES + LETTRES) == {"0K", "1M", "5I", "7O"}
    assert confusions("lettres", LETTRES) == echanges_manques("lettres", LETTRES) == {"KO", "IM"}
    assert len(confusions("chiffres", LETTRES)) == len(echanges_manques("chiffres", LETTRES)) == 22
    chiffre_pour_lettre = [f[0] for f in confusions("chiffres", CHIFFRES + LETTRES) if f[0] in CHIFFRES]
    assert {chiffre_pour_lettre.count(c) for c in CHIFFRES} == {2, 3}
    assert confusions("lettres", CHIFFRES + LETTRES) - {"KO", "IM"} == {a + b for a, b in zip(CHIFFRES, "HNPRTUVWXY")}


def test_controle_lot_du_readme():
    for c in cd.codes("LOT-####-XXXX", 40, check=True):
        assert cd.verify(c) and cd.verify(c.lower()), c
        for i, ch in enumerate(c):
            famille = CHIFFRES if ch in CHIFFRES else LETTRES if ch in LETTRES else ""
            for autre in famille.replace(ch, ""):
                assert not cd.verify(c[:i] + autre + c[i + 1:]), (c, i, autre)
            if c[i + 1:i + 2] and ch != c[i + 1] and {ch, c[i + 1]} <= set(famille):
                assert not cd.verify(c[:i] + c[i + 1] + ch + c[i + 2:]), (c, i)
    c = cd.codes("LOT-####-XXXX", 1, check=True)[0]
    assert not cd.verify(c.replace("0001", "0010"))


def test_controle_mot_inconnu_refuse():
    for lang, nb, sep, prefixe in itertools.product(("en", "fr"), (2, 3), ("-", "", " ", "_", "."), (None, "VIP")):
        for c in cd.codes(prefixe, 5, memorable=True, words=nb, sep=sep, lang=lang, check=True):
            assert cd.verify(c, memorable=True, prefix=prefixe), c
            assert cd.verify(c.upper(), memorable=True, prefix=prefixe) and cd.verify(c, "chiffres"), c
            assert not prefixe or not cd.verify(c, memorable=True), c
    fin = cd.caractere_controle
    for debut in ("blue-tigrr-4821", "zzz-tiger-4821", "blue-4821", "blue-tiger-river-moon-4821", "blue-tigre-4821",
                  "bluf-blue-tiger-4821", "blue-tiger-482", "bluée-tiger-4821", "blue-tiger-river"):
        assert not cd.verify(debut + "-" + fin(debut, "chiffres"), memorable=True), debut
    assert not cd.verify(None, memorable=True) and not cd.verify("", memorable=True)


def test_controle_toutes_les_fautes_des_mots():
    listes = [words.MOTS[lang].split() for lang in ("en", "fr")]
    connus = set(itertools.chain(*listes))
    valeur = {c: core._reste_controle("0" + c, "chiffres") for c in string.ascii_lowercase}
    voisins = 0
    for mot in connus:
        for i, ch in enumerate(mot):
            for autre in string.ascii_lowercase:
                if autre != ch and mot[:i] + autre + mot[i + 1:] in connus:
                    voisins += 1
                    assert valeur[ch] != valeur[autre], (mot, ch, autre)
            if mot[i + 1:i + 2] not in ("", ch) and mot[:i] + mot[i + 1] + ch + mot[i + 2:] in connus:
                assert core._reste_controle(ch + mot[i + 1], "chiffres") != core._reste_controle(mot[i + 1] + ch,
                                                                                                 "chiffres"), mot
    assert voisins > 300
    for c in cd.codes(n=6, memorable=True, check=True) + cd.codes(n=6, memorable=True, check=True, words=3, lang="fr"):
        for i, ch in enumerate(c):
            famille = CHIFFRES if ch.isdigit() else string.ascii_lowercase if ch.isalpha() else ""
            for autre in famille.replace(ch, ""):
                assert not cd.verify(c[:i] + autre + c[i + 1:], memorable=True), (c, i, autre)
            if c[i + 1:i + 2] and ch != c[i + 1] and {ch, c[i + 1]} <= set(famille):
                assert not cd.verify(c[:i] + c[i + 1] + ch + c[i + 2:], memorable=True), (c, i)


CODES_FRAGILES = ["019725", "9896134931746004", "9E4", "12E5", "=1+1", "+33", "-5", "@A", "TRUE", "1/2", " a  b ",
                  "<&\">'", "_x0041_", "a\x01\r\n\tb", "日本-é-🎲", "\ud800"]


def lire_xlsx(donnees):
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(donnees)) as z:
        assert z.testzip() is None
        for nom in z.namelist():
            ET.fromstring(z.read(nom))
        feuille = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        formats = [x.get("numFmtId") for x in ET.fromstring(z.read("xl/styles.xml")).findall("m:cellXfs/m:xf", ns)]
    assert feuille.find(".//m:f", ns) is None
    return [[(c.get("t"), formats[int(c.get("s", 0))], "".join(c.itertext())) for c in ligne]
            for ligne in feuille.findall("m:sheetData/m:row", ns)]


def test_xlsx_chaque_code_est_du_texte():
    lignes = lire_xlsx(cd.xlsx_octets(CODES_FRAGILES))
    assert [c[2] for c in lignes[0]] == ["number", "code", "date and time"]
    assert len(lignes) == len(CODES_FRAGILES) + 1
    assert all(ligne[1][:2] == ("inlineStr", "49") for ligne in lignes[1:])
    assert [ligne[1][2] for ligne in lignes[1:5]] == CODES_FRAGILES[:4]
    try:
        import openpyxl
        from openpyxl.utils.escape import unescape
    except ImportError:
        if os.environ.get("CI"):
            raise
        print("  (openpyxl absent : relecture vérifiée seulement dans la CI)")
        return
    feuille = openpyxl.load_workbook(io.BytesIO(cd.xlsx_octets(CODES_FRAGILES))).active
    lus = [c.value for c in feuille["B"][1:]]
    assert [unescape(c) for c in lus[:-1]] == CODES_FRAGILES[:-1]
    assert all(c.data_type == "s" and c.number_format == "@" for c in feuille["B"][1:])
    assert [c.value for c in feuille["A"][1:4]] == [1, 2, 3] and feuille["C2"].is_date


def test_xlsx_limites_d_excel():
    for liste in (["A" * 32768], ["A"] * 1048576):
        try:
            cd.xlsx_octets(liste)
        except ValueError as e:
            assert str(e) == cd.texte("err_xlsx_limit", "en")
        else:
            raise AssertionError(len(liste))


def test_xlsx_en_commande_et_csv_exact():
    with tempfile.TemporaryDirectory() as dossier:
        chemin = os.path.join(dossier, "codes.xlsx")
        r = cli("XXXXXX", "-n", "200", "--alphabet", "digits", "--xlsx", "-o", chemin)
        assert r.returncode == 0 and r.stdout == "", r.stderr
        with open(chemin, "rb") as f:
            lus = [ligne[1][2] for ligne in lire_xlsx(f.read())[1:]]
        assert len(set(lus)) == 200 and all(len(c) == 6 and c.isdigit() for c in lus)
        r = cli("XXXXXX", "--xlsx", "--lang", "fr")
        assert r.returncode == 1 and cd.texte("cli_xlsx_file", "fr") in r.stderr and r.stdout == ""
    lignes = list(csv.reader(io.StringIO(cd.csv_texte(["019725", "=1+1"]), newline="")))
    assert [ligne[1] for ligne in lignes[1:]] == ["019725", "=1+1"]
    for lang in cd.LANGUES:
        assert "Excel" not in cd.texte("save_csv", lang) and ".csv" in cd.texte("save_csv", lang)
        assert "Excel" in cd.texte("save_xlsx", lang) and ".xlsx" in cd.texte("save_xlsx", lang)


def test_xlsx_sur_la_page_web():
    with serveur_web() as url:
        statut, corps, entetes = requete(url + "api/xlsx", {"codes": ["019725", "9E4"]})
        assert statut == 200 and "spreadsheetml" in entetes["Content-Type"], corps
        assert "codes.xlsx" in entetes["Content-Disposition"]
        assert [ligne[1][2] for ligne in lire_xlsx(corps)[1:]] == ["019725", "9E4"]


def en_meme_temps(action, nombre):
    resultats, depart = [None] * nombre, threading.Barrier(nombre)

    def lancer(i):
        depart.wait()
        resultats[i] = action(i)
    fils = [threading.Thread(target=lancer, args=(i,)) for i in range(nombre)]
    for f in fils:
        f.start()
    for f in fils:
        f.join()
    return resultats


def test_registre_deux_programmes_en_meme_temps():
    with tempfile.TemporaryDirectory() as dossier:
        base = os.path.join(dossier, "codes.db")
        cd.vider_registre(base)
        sorties = en_meme_temps(lambda _i: cli("XXXX", "-n", "1500", "--alphabet", "digits", "--registry", base), 4)
        assert all(r.returncode == 0 for r in sorties), [r.stderr for r in sorties]
        listes = [r.stdout.split() for r in sorties]
        assert len(set(itertools.chain(*listes))) == sum(map(len, listes)) == 6000


def test_registre_deux_demandes_web_en_meme_temps():
    with dossier_isole() as dossier, serveur_web(env=maison(dossier)) as url:
        demande = {"motif": "XXXX", "n": 300, "alphabet": "digits", "unique": True}
        listes = []
        for _ in range(10):
            for statut, corps, _entetes in en_meme_temps(lambda _i: requete(url + "api/codes", demande), 2):
                assert statut == 200, corps
                listes += json.loads(corps)["codes"]
        assert len(set(listes)) == len(listes) == 6000


def test_web_refuse_les_faux_noms_locaux():
    with serveur_web() as url:
        port = url.rstrip("/").rsplit(":", 1)[1]
        codes = {"motif": "XXXX"}
        for hote in ("127.evil.example", "127.0.0.1.evil.example", "127.0.0.1.", "127.1.evil",
                     "localhost.evil.example"):
            for corps in (None, codes):
                assert requete(url + "api/codes", corps, {"Host": f"{hote}:{port}"})[0] == 421, hote
        for hote in ("127.0.0.1", "127.0.0.2", "localhost", "[::1]"):
            assert requete(url + "api/codes", codes, {"Host": f"{hote}:{port}"})[0] == 200, hote


def test_web_refuse_un_autre_site():
    with serveur_web() as url:
        origine = url.rstrip("/")
        port = origine.rsplit(":", 1)[1]
        codes = {"motif": "XXXX"}
        for autre in ("http://evil.example", "null", "http://127.0.0.1:1", f"http://localhost:{port}",
                      origine + ".evil"):
            statut, corps, _entetes = requete(url + "api/codes", codes, {"Origin": autre})
            assert statut == 403 and "erreur" in json.loads(corps), autre
        assert requete(url + "api/codes", codes, {"Origin": origine})[0] == 200


def test_registre_occupe_message_clair():
    with dossier_isole() as dossier, serveur_web(env=maison(dossier)) as url:
        chemin = registre_isole(dossier)
        assert cli("EKL-XXXX", "--registry", env=maison(dossier)).returncode == 0
        verrou = sqlite3.connect(chemin, isolation_level=None)
        verrou.execute("BEGIN EXCLUSIVE")
        attendu = cd.texte("err_registry_busy", "fr", chemin=chemin)
        r, codes_web, vider_web = en_meme_temps(lambda i: (
            lambda: cli("EKL-XXXX", "--registry", "--lang", "fr", env=maison(dossier)),
            lambda: requete(url + "api/codes", {"motif": "EKL-XXXX", "unique": True, "lang": "fr"}),
            lambda: requete(url + "api/vider", {"lang": "fr"}))[i](), 3)
        verrou.close()
        assert r.returncode == 1 and r.stdout == "" and r.stderr.splitlines()[0].endswith(attendu), r.stderr
        for statut, corps, _entetes in (codes_web, vider_web):
            assert statut == 400 and json.loads(corps) == {"erreur": attendu}, corps


def abimer(chemin, comment):
    with open(chemin, "r+b") as f:
        if comment == "entete":
            f.write(b"pas une base")
        else:
            f.seek(4096)
            f.write(b"\xff" * 8192)


def test_registre_abime_on_peut_repartir():
    for comment in ("entete", "pages"):
        with dossier_isole() as dossier, serveur_web(env=maison(dossier)) as url:
            chemin = registre_isole(dossier)
            assert cli("EKL-XXXX", "-n", "500", "--registry", env=maison(dossier)).returncode == 0
            abimer(chemin, comment)
            with open(chemin, "rb") as f:
                avant = f.read()
            r = cli("EKL-XXXX", "--registry", env=maison(dossier))
            attendu = cd.texte("err_registry_damaged", "en", chemin=chemin)
            assert r.returncode == 1 and r.stderr.splitlines()[0].endswith(attendu), r.stderr
            statut, corps, _entetes = requete(url + "api/codes", {"motif": "EKL-XXXX", "unique": True})
            assert statut == 400 and json.loads(corps) == {"erreur": attendu}, corps
            r = cli("EKL-XXXX", "--registry", chemin)
            assert r.returncode == 1 and cd.texte("err_registry_file", "en", chemin=chemin) in r.stderr, r.stderr
            assert requete(url + "api/vider", {})[0] == 200
            assert requete(url + "api/codes", {"motif": "EKL-XXXX", "unique": True})[0] == 200
            gardes = [n for n in os.listdir(os.path.dirname(chemin)) if ".damaged-" in n]
            assert len(gardes) == 1
            with open(os.path.join(os.path.dirname(chemin), gardes[0]), "rb") as f:
                assert f.read() == avant


def test_registre_prive():
    if os.name != "posix":
        return
    with dossier_isole() as dossier:
        os.chmod(dossier, 0o755)
        chemin = registre_isole(dossier)
        for _ in range(2):
            assert cli("EKL-XXXX", "--registry", env=maison(dossier)).returncode == 0
            assert stat.S_IMODE(os.stat(chemin).st_mode) == 0o600
            assert stat.S_IMODE(os.stat(os.path.dirname(chemin)).st_mode) == 0o700
            os.chmod(chemin, 0o644)
            os.chmod(os.path.dirname(chemin), 0o755)
        assert stat.S_IMODE(os.stat(dossier).st_mode) == 0o755
        choisi = os.path.join(dossier, "choisi")
        os.mkdir(choisi, 0o755)
        assert cli("EKL-XXXX", "--registry", os.path.join(choisi, "codes.db")).returncode == 0
        assert stat.S_IMODE(os.stat(choisi).st_mode) == 0o755


def test_sortie_jamais_sur_le_registre():
    with dossier_isole() as dossier:
        env = maison(dossier)
        defaut, choisi = registre_isole(dossier), os.path.join(dossier, "codes.db")
        cd.codes("EKL-XXXX", 5, registry=choisi)
        assert cli("EKL-XXXX", "-n", "5", "--registry", env=env).returncode == 0
        lien = os.path.join(dossier, "lien.db")
        os.link(choisi, lien)
        detour = os.path.join(dossier, "absent", os.pardir, "codes.db")
        nouveau = os.path.join(dossier, "nouveau.db")
        for registre, sortie in ((choisi, choisi), (choisi, detour), (choisi, lien), (choisi, defaut), (True, defaut),
                                 (None, defaut), (None, choisi), (nouveau, os.path.join(dossier, os.curdir, "nouveau.db"))):
            options = [] if registre is None else ["--registry"] if registre is True else ["--registry", registre]
            for lang in cd.LANGUES if sortie == choisi else ("en",):
                r = cli("EKL-XXXX", "-n", "3", *options, "-o", sortie, "--lang", lang, env=env)
                message = cd.texte("cli_error", lang, message=cd.texte("cli_output_registry", lang, file=sortie))
                assert (r.returncode, r.stdout, r.stderr) == (1, "", message + "\n"), (registre, sortie, r)
        assert not os.path.exists(nouveau)
        for base in (choisi, defaut):
            with contextlib.closing(sqlite3.connect(base)) as connexion:
                assert connexion.execute("SELECT COUNT(*) FROM codes").fetchone() == (5,)
        r = cli("EKL-XXXX", "--registry", choisi, "-o", os.path.join(dossier, "codes.txt"), env=env)
        assert r.returncode == 0, r.stderr


def test_sortie_dans_un_tube():
    if sys.platform == "win32":
        return
    with dossier_isole() as dossier:
        env, tube = maison(dossier), os.path.join(dossier, "tube")
        os.mkfifo(tube)
        lecteur = os.open(tube, os.O_RDONLY | os.O_NONBLOCK)
        try:
            for sortie in ("/dev/stdout", tube):
                r = cli("EKL-XXXX", "-n", "2", "-o", sortie, env=env, timeout=20)
                recu = os.read(lecteur, 4096).decode() if sortie == tube else r.stdout
                assert r.returncode == 0, (sortie, r)
                assert re.fullmatch(r"(EKL-[2-9A-Z]{4}\n){2}", recu), (sortie, recu)
        finally:
            os.close(lecteur)


def test_registre_garde_rien_si_l_ecriture_est_impossible():
    with dossier_isole() as dossier:
        chemin = os.path.join(dossier, "codes.db")
        absent = os.path.join(dossier, "absent", "codes.txt")
        fichier = os.path.join(dossier, "fichier")
        with open(fichier, "w") as f:
            f.write("garde")
        long = "A" * 210 + "XXXX"
        for args in ((*"EKL-XXXX -n 5 -o".split(), absent), (*"EKL-XXXX -n 5 -o".split(), dossier),
                     ("EKL-XXXX", "--qr", os.path.join(fichier, "qr")), (long, "--qr", os.path.join(dossier, "qr")),
                     ("--memorable", "A" * 195, "--words", "3", "--qr", os.path.join(dossier, "qr"))):
            r = cli(*args, "--registry", chemin)
            assert r.returncode == 1 and r.stdout == "" and "Traceback" not in r.stderr, (args[0][:9], r.stderr)
            assert len(r.stderr.splitlines()) == 1, r.stderr
        erreur = io.StringIO()
        with contextlib.redirect_stderr(erreur):
            assert main(["A" * 32764 + "XXXX", "--xlsx", "-o", os.path.join(dossier, "codes.xlsx"),
                         "--registry", chemin]) == 1
        assert len(erreur.getvalue().splitlines()) == 1, erreur.getvalue()
        r = cli("X", "-n", "500", "-o", os.path.join(dossier, "trop.txt"))
        assert r.returncode == 1 and not os.path.exists(os.path.join(dossier, "trop.txt"))
        r = cli("X", "-n", "500", "-o", fichier)
        with open(fichier) as f:
            assert r.returncode == 1 and f.read() == "garde"
        assert not os.path.exists(chemin) or sqlite3.connect(chemin).execute("SELECT COUNT(*) FROM codes").fetchone() == (0,)


def test_sortie_pleine_message_clair():
    if not os.path.exists("/dev/full"):
        return
    code = cd.codes("EKL-XXXX", check=True)[0]
    for args in (("EKL-XXXX", "-n", "5"), ("EKL-XXXX", "--json"), ("--verify", code)):
        with open("/dev/full", "w") as plein:
            r = subprocess.run([sys.executable, "-m", "shintmikuji", *args], stdout=plein, stderr=subprocess.PIPE,
                               text=True, cwd=RACINE, timeout=60)
        assert r.returncode == 1 and len(r.stderr.splitlines()) == 1 and "Traceback" not in r.stderr, r.stderr


def test_verifier_un_code_memorable_en_commande():
    c, = cd.codes("VIP", memorable=True, check=True, lang="fr")
    assert cli("--verify", c, "--memorable", "VIP").returncode == 0
    assert cli("--verify", c, "--memorable", "AUTRE").returncode == 1
    c, = cd.codes(memorable=True, check=True)
    assert cli("--verify", c, "--memorable").returncode == 0
    c = cli("--memorable", "--check").stdout.strip()
    assert cli("--memorable", "--verify", c).stdout.strip() == cd.texte("cli_valid", "en")


def test_erreurs_toujours_claires():
    phrases = {cd.texte(cle, "en") for cle in ("err_words", "err_start", "err_motif_type", "err_n_max", "err_qr_text",
                                               "err_length", "err_codes_type", "err_sep")}
    for appel in (lambda: cd.codes(memorable=True, words=2.0), lambda: cd.exemple("XXXX", start="a"),
                  lambda: cd.exemple("XXXX", start=-1), lambda: cd.exemple(memorable=True, words=5),
                  lambda: cd.exemple(memorable=True, sep=None), lambda: cd.motif_simple(None),
                  lambda: cd.motif_simple("A", None), lambda: cd.motif_simple("A", "-", "5"),
                  lambda: cd.motif_simple("A", "-", 5.0), lambda: cd.motif_simple("A", "-", 0),
                  lambda: cd.codes("X" * 16, 10 ** 9), lambda: cd.qr_png(None), lambda: cd.qr_matrice(5),
                  lambda: cd.qr_png("\ud800"), lambda: cd.qr_zip([None]), lambda: cd.codes("\ud800-XXXX"),
                  lambda: cd.exemple("\ud800-XXXX"), lambda: cd.motif_simple("\ud800"),
                  lambda: cd.codes("\ud800", memorable=True), lambda: cd.ecrire_xlsx([5], "jamais.xlsx"),
                  lambda: cd.ecrire_csv(["\ud800"], "jamais.csv"),
                  lambda: cd.codes(memorable=True, check=True, sep="x"),
                  lambda: cd.codes(memorable=True, check=True, sep="1")):
        try:
            appel()
        except (TypeError, ValueError) as e:
            assert str(e) in phrases, e
        else:
            raise AssertionError("erreur attendue")
    assert not os.path.exists("jamais.csv") and not os.path.exists("jamais.xlsx")
    try:
        cd.codes("EKL-XXXX", registry="a\0b")
    except ValueError as e:
        assert str(e).startswith(cd.texte("err_registry", "en", chemin="a\0b", erreur="")[:20]), e
    else:
        raise AssertionError("erreur attendue")


def test_web_demandes_abimees():
    with serveur_web() as url:
        profond = b'{"codes": ' + b"[" * 60000 + b"]" * 60000 + b"}"
        for chemin, corps in (("csv", profond), ("codes", b'{"lang": [], "motif": 5}'), ("codes", b'{"lang": {}}'),
                              ("csv", b'{"codes": ["\\ud800"]}'), ("codes", b'{"motif": "\\ud800XXXX"}'),
                              ("codes", b'{"prefixe": "A", "longueur": 5.0}'), ("exemple", b'{"motif": "XX", "start": "a"}'),
                              ("codes", b'{"memorable": true, "words": 2.0}')):
            statut, reponse, _entetes = requete(url + "api/" + chemin, corps)
            assert statut == 400 and "object" not in json.loads(reponse)["erreur"], (chemin, corps[:40], reponse)


def test_qr_trop_long_dans_la_langue():
    attendu = cd.texte("err_qr_long", "fr")
    r = cli("A" * 220 + "XXXX", "--qr", os.path.join(tempfile.gettempdir(), "jamais"), "--lang", "fr")
    assert r.returncode == 1 and attendu in r.stderr, r.stderr
    with serveur_web() as url:
        statut, corps, _entetes = requete(url + "api/qr?lang=fr&code=" + "A" * 260)
        assert statut == 400 and json.loads(corps) == {"erreur": attendu}, corps
        statut, corps, _entetes = requete(url + "api/zip", {"codes": ["A" * 260], "lang": "fr"})
        assert statut == 400 and json.loads(corps) == {"erreur": attendu}, corps


def test_web_invite_ne_vide_pas_le_registre():
    with dossier_isole() as dossier, serveur_web("--host", "0.0.0.0", "--allow-remote", env=maison(dossier)) as url:
        url = "http://127.0.0.1:" + url.rsplit(":", 1)[1]
        demande = {"motif": "EKL-XXXX", "n": 5, "unique": True, "lang": "fr"}
        assert requete(url + "api/codes", demande)[0] == 200
        statut, corps, _entetes = requete(url + "api/vider", {"lang": "fr"})
        assert statut == 403 and json.loads(corps) == {"erreur": cd.texte("web_remote_clear", "fr")}, corps
        assert sqlite3.connect(registre_isole(dossier)).execute("SELECT COUNT(*) FROM codes").fetchone() == (5,)


def test_web_resiste_aux_connexions_muettes():
    with serveur_web() as url:
        port = int(url.rstrip("/").rsplit(":", 1)[1])
        muettes = [socket.create_connection(("127.0.0.1", port), timeout=5) for _ in range(300)]
        try:
            for _ in range(5):
                debut = time.perf_counter()
                assert requete(url + "api/codes", {"motif": "XXXX"})[0] == 200
                assert time.perf_counter() - debut < 2
            derniere = muettes[-1]
            derniere.settimeout(15)
            assert derniere.recv(1) == b"", "une connexion muette doit finir par être fermée"
        finally:
            for s in muettes:
                s.close()


def test_web_avertit_que_l_adresse_n_est_pas_chiffree():
    for lang in cd.LANGUES:
        assert "HTTP" in cd.texte("web_warning", lang), lang


def test_web_capteurs_seulement_sur_demande_chaos():
    with serveur_web() as url:
        for appel in (lambda: requete(url + "api/etat?recolter=1"), lambda: requete(url + "api/recolter"),
                      lambda: requete(url + "api/recolter", {}), lambda: requete(url + "api/recolter", {"chaos": False}),
                      lambda: requete(url + "api/recolter", {"chaos": True}, {"Origin": "http://evil.example"}),
                      lambda: requete(url + "api/recolter", b"chaos", {"Content-Type": "text/plain"})):
            appel()
        time.sleep(1.5)
        assert json.loads(requete(url + "api/etat")[1]) == {"pret": False, "chaos_permis": True}
        assert requete(url + "api/recolter", {"chaos": True})[0] == 200
        fin = time.time() + 30
        while time.time() < fin and not json.loads(requete(url + "api/etat")[1])["pret"]:
            time.sleep(.1)
        assert json.loads(requete(url + "api/etat")[1])["sources"]


def test_web_lecture_des_capteurs_ratee():
    from shintmikuji import chaos, web
    etat, recolter = web.EtatWeb(), chaos.recolter
    try:
        chaos.recolter = lambda: 1 / 0
        etat._travail()
        assert etat.resume == {"pret": True, "echec": True}
    finally:
        chaos.recolter = recolter


def test_web_enregistre_mille_longs_codes():
    motif = "é日" * 90 + "X" * 20
    with serveur_web() as url:
        statut, corps, _entetes = requete(url + "api/codes", {"motif": motif, "n": 1000, "check": True})
        assert statut == 200, corps
        liste = json.loads(corps)["codes"]
        corps = json.dumps({"codes": liste}, ensure_ascii=False).encode()
        for genre in ("csv", "xlsx"):
            statut, donnees, _entetes = requete(url + "api/" + genre, corps)
            assert statut == 200, donnees[:200]
        assert [ligne[1][2] for ligne in lire_xlsx(donnees)[1:]] == liste


def test_powershell_lance_par_son_chemin_complet():
    from shintmikuji import sensors_windows
    lances = []

    def lancer(commande, **_options):
        lances.append(commande[0])
        return subprocess.CompletedProcess(commande, 0, "cle|valeur\n", "")

    with mock.patch.object(sensors_windows.sys, "platform", "win32"), \
            mock.patch.object(sensors_windows.subprocess, "run", lancer), \
            mock.patch.dict(os.environ, SystemRoot="W:/Systeme"):
        lecteur = sensors_windows.PowerShellCache()
        lecteur._executer()
    assert lances[0].replace("\\", "/") == "W:/Systeme/System32/WindowsPowerShell/v1.0/powershell.exe", lances
    assert lecteur.donnees == {"cle": "valeur"}


def test_sortie_dans_le_dossier_des_qr_ou_par_un_lien():
    with dossier_isole() as dossier:
        images = os.path.join(dossier, "qr")
        r = cli("EKL-XXXX", "-n", "3", "--qr", images, "-o", os.path.join(images, "codes.txt"))
        assert r.returncode == 0 and len(os.listdir(images)) == 4, r.stderr
        if os.name == "posix":
            cible, lien = os.path.join(dossier, "cible.txt"), os.path.join(dossier, "lien.txt")
            os.symlink(cible, lien)
            assert cli("EKL-XXXX", "-n", "3", "-o", lien).returncode == 0
            assert os.path.islink(lien) and os.path.getsize(cible) == 27


def test_registres_abimes_tous_gardes():
    with dossier_isole() as dossier:
        chemin = os.path.join(dossier, "codes.db")
        for i in range(5):
            with open(chemin, "w") as f:
                f.write(f"abimé {i} " * 200)
            cd.vider_registre(chemin)
        gardes = [n for n in os.listdir(dossier) if ".damaged-" in n]
        assert len(gardes) == 5, gardes


def test_registre_abime_referme_aussitot():
    ouvertes, connecter = [], sqlite3.connect

    def suivre(*args, **options):
        ouvertes.append(connecter(*args, **options))
        return ouvertes[-1]

    with dossier_isole() as dossier, mock.patch.object(sqlite3, "connect", suivre):
        chemin = os.path.join(dossier, "codes.db")
        with open(chemin, "w") as f:
            f.write("pas une base " * 100)
        try:
            cd.codes("EKL-XXXX", registry=chemin)
        except ValueError:
            pass
        cd.vider_registre(chemin)
        assert len(ouvertes) == 3
        for base in ouvertes:
            try:
                base.execute("SELECT 1")
            except sqlite3.ProgrammingError:
                continue
            raise AssertionError("le fichier reste ouvert : Windows refuse alors de le mettre de côté")


def contraste(a, b):
    def lumiere(couleur):
        r, v, b = (p / 12.92 if p <= .03928 else ((p + .055) / 1.055) ** 2.4
                   for p in (int(couleur[i:i + 2], 16) / 255 for i in (1, 3, 5)))
        return .2126 * r + .7152 * v + .0722 * b
    sombre, clair = sorted((lumiere(a), lumiere(b)))
    return (clair + .05) / (sombre + .05)


def test_contrastes_des_deux_themes():
    assert set(THEMES) == {"clair", "sombre"} and THEMES["clair"].keys() == THEMES["sombre"].keys()
    for theme, c in THEMES.items():
        paires = [(texte, fond, 4.5) for texte in ("texte", "texte_doux", "accent", "succes", "attention", "erreur")
                  for fond in ("fond", "carte")]
        paires += [(texte, "survol", 4.5) for texte in ("texte", "texte_doux", "accent", "succes")]
        paires += [("sur_principal", fond, 4.5) for fond in ("texte", "principal_survol")]
        paires += [(trait, fond, 3) for trait in ("bord", "accent") for fond in ("fond", "carte")]
        faibles = [(*p, round(contraste(c[p[0]], c[p[1]]), 2)) for p in paires if contraste(c[p[0]], c[p[1]]) < p[2]]
        assert not faibles, (theme, faibles)
        for fonds, devants in POISSONS[theme].values():
            assert max(contraste(d, f) for d, f in zip(devants, fonds)) < contraste(c["texte_doux"], c["fond"]), theme


def test_couleurs_seulement_dans_le_theme():
    dossier = os.path.join(RACINE, "shintmikuji")
    for nom in ("web.py", os.path.join("ui", "fenetre.py"), os.path.join("ui", "aquarium.py")):
        with open(os.path.join(dossier, nom), encoding="utf-8") as f:
            couleurs = re.findall(r"#(?:[0-9A-Fa-f]{3,4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})\b(?=[\"';,} )])|(?:rgb|hsl)a?\(", f.read())
        assert set(couleurs) <= {"#fff", "#FFFFFF", "#000000"}, (nom, couleurs)


if __name__ == "__main__":
    for nom, test in list(globals().items()):
        if nom.startswith("test_") and callable(test):
            test()
            print(f"OK  {nom}")
    print("TOUS LES TESTS SONT PASSÉS")
