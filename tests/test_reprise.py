# -*- coding: utf-8 -*-
import contextlib
import json
import os
import re
import signal
import sqlite3
import subprocess
import sys
import time
from unittest import mock

DOSSIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [DOSSIER, os.path.dirname(DOSSIER)]

import test_page  # noqa: E402
from shintmikuji import registry  # noqa: E402
from shintmikuji.i18n import langue_systeme  # noqa: E402
from shintmikuji.ui.theme import effets_forces  # noqa: E402
from test_v6 import RACINE, cd, cli, dossier_isole, maison, registre_isole, requete, serveur_web  # noqa: E402

SCHEMA_5 = ("CREATE TABLE IF NOT EXISTS codes (code TEXT PRIMARY KEY, motif TEXT, date TEXT)",
            "CREATE INDEX IF NOT EXISTS codes_motif ON codes (motif)")
CENT = [f"{i:02d}" for i in range(100)]
SAUF_EXEMPLE = [c for c in CENT if c != cd.exemple("XX", "chiffres")]


@contextlib.contextmanager
def chez():
    """Isolated user folder: path of the old registry, path of the new one, environment."""
    with dossier_isole() as dossier, mock.patch.dict(os.environ, maison(dossier)):
        yield registry.ancien_registre(), registre_isole(dossier), maison(dossier)


def ecrire(chemin, codes, motif="chiffres:XX"):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    base = sqlite3.connect(chemin)
    with base:
        for ordre in SCHEMA_5:
            base.execute(ordre)
        base.executemany("INSERT INTO codes VALUES (?, ?, '2026-01-02 03:04:05')", [(c, motif) for c in codes])
    base.close()


def lire(chemin):
    base = sqlite3.connect(chemin)
    try:
        return sorted(base.execute("SELECT code, motif, date FROM codes"))
    finally:
        base.close()


def codes_de(chemin):
    return {ligne[0] for ligne in lire(chemin)}


def refuse(cle, chemin):
    """No code comes out with the registry, and the message is the expected one."""
    try:
        cd.codes("XX", 1, "chiffres", registry=True)
    except ValueError as e:
        assert str(e).startswith(cd.texte(cle, chemin=chemin, erreur="\0").split("\0")[0]), e
    else:
        raise AssertionError("code donné malgré " + cle)


def test_ancien_registre_seul():
    with chez() as (ancien, nouveau, env):
        assert "chaosdigits" in ancien.lower()
        ecrire(ancien, SAUF_EXEMPLE[:60])
        avant = lire(ancien)
        r = cli("XX", "-n", "39", "--alphabet", "digits", "--registry", env=env)
        assert r.returncode == 0 and set(r.stdout.split()) == set(SAUF_EXEMPLE[60:]), r
        assert not os.path.exists(os.path.dirname(ancien))
        assert [ligne for ligne in lire(nouveau) if ligne in avant] == avant and len(lire(nouveau)) == 99
        r = cli("XX", "--alphabet", "digits", "--registry", env=env)
        assert r.returncode == 1 and cd.texte("err_full", "en") in r.stderr, r


def test_les_deux_registres():
    with chez() as (ancien, nouveau, _env):
        ecrire(ancien, SAUF_EXEMPLE[:50])
        ecrire(nouveau, SAUF_EXEMPLE[30:70], "chiffres:XX")
        assert set(cd.codes("XX", 29, "chiffres", registry=True)) == set(SAUF_EXEMPLE[70:])
        assert [ligne[0] for ligne in lire(nouveau)] == SAUF_EXEMPLE and not os.path.exists(ancien)


def test_aucun_registre():
    with chez() as (ancien, nouveau, _env):
        registry.reprendre_ancien_registre()
        assert not os.path.exists(nouveau) and not os.path.exists(os.path.dirname(ancien))
        assert set(cd.codes("XX", 5, "chiffres", registry=True)) == codes_de(nouveau)


def test_deuxieme_lancement_et_retour_de_l_ancien_programme():
    with chez() as (ancien, nouveau, _env):
        ecrire(ancien, CENT[:10])
        registry.reprendre_ancien_registre()
        registry.reprendre_ancien_registre()
        assert codes_de(nouveau) == set(CENT[:10])
        ecrire(ancien, CENT[5:20])
        registry.reprendre_ancien_registre()
        assert codes_de(nouveau) == set(CENT[:20]) and not os.path.exists(ancien)


def test_registre_designe_par_son_chemin():
    for choix in (registry.ancien_registre, cd.registre_par_defaut):
        with chez() as (ancien, nouveau, _env):
            ecrire(ancien, SAUF_EXEMPLE[:60])
            assert set(cd.codes("XX", 39, "chiffres", registry=choix())) == set(SAUF_EXEMPLE[60:])
            assert len(lire(nouveau)) == 99 and not os.path.exists(ancien)


def test_nom_de_dossier_difficile():
    with dossier_isole() as dossier:
        base = os.path.join(dossier, "Zoé #1 100% été")
        with mock.patch.dict(os.environ, maison(base)):
            ecrire(registry.ancien_registre(), CENT[:10])
            registry.reprendre_ancien_registre()
            assert codes_de(registre_isole(base)) == set(CENT[:10])


def test_ancien_registre_occupe():
    with chez() as (ancien, nouveau, _env), mock.patch.object(registry, "ATTENTE", .3):
        ecrire(ancien, CENT[:10])
        autre = sqlite3.connect(ancien, isolation_level=None)
        autre.execute("BEGIN IMMEDIATE")
        refuse("err_registry_busy", ancien)
        try:
            cd.vider_registre()
        except ValueError as e:
            assert str(e) == cd.texte("err_registry_busy", chemin=ancien)
        else:
            raise AssertionError("historique vidé sans l'ancien registre")
        autre.execute("INSERT INTO codes VALUES ('99', 'chiffres:XX', '')")
        autre.execute("COMMIT")
        autre.close()
        registry.reprendre_ancien_registre()
        assert codes_de(nouveau) == set(CENT[:10] + ["99"]) and not os.path.exists(ancien)


def test_ancien_registre_ouvert_ailleurs_sous_windows():
    if sys.platform != "win32":
        print("  (vérifié sous Windows seulement)")
        return
    with chez() as (ancien, nouveau, _env), mock.patch.object(registry, "ATTENTE", .3):
        ecrire(ancien, CENT[:10])
        autre = sqlite3.connect(ancien)
        autre.execute("SELECT COUNT(*) FROM codes").fetchone()
        refuse("err_registry_busy", ancien)
        assert codes_de(ancien) == set(CENT[:10])
        autre.close()
        registry.reprendre_ancien_registre()
        assert codes_de(nouveau) == set(CENT[:10]) and not os.path.exists(ancien)


def test_ancien_registre_abime():
    def remplacer(contenu):
        def abimer(chemin):
            with open(chemin, "wb") as f:
                f.write(contenu)
        return abimer

    def trouer(chemin):
        with open(chemin, "r+b") as f:
            f.seek(8192)
            f.write(b"\xff" * 8192)

    def autre_table(chemin):
        base = sqlite3.connect(chemin)
        with base:
            base.execute("DROP TABLE codes")
        base.close()

    for abimer in (remplacer(b""), remplacer(b"pas une base" * 500), trouer, autre_table):
        with chez() as (ancien, nouveau, env):
            ecrire(ancien, [f"PROMO-{i:05d}" for i in range(3000)])
            abimer(ancien)
            with open(ancien, "rb") as f:
                contenu = f.read()
            for _ in range(2):
                refuse("err_registry_damaged", ancien)
            assert not lire(nouveau)
            with open(ancien, "rb") as f:
                assert f.read() == contenu
            with serveur_web(env=env) as url:
                statut, corps, _ = requete(url + "api/codes", {"motif": "EKL-XXXX", "unique": True, "lang": "fr"})
                assert statut == 400 and json.loads(corps)["erreur"] == cd.texte("err_registry_damaged", "fr", chemin=ancien)
            cd.vider_registre()
            gardes = [f for f in os.listdir(os.path.dirname(ancien)) if f.startswith("registre.db.damaged-")]
            assert len(gardes) == 1 and not os.path.exists(ancien)
            with open(os.path.join(os.path.dirname(ancien), gardes[0]), "rb") as f:
                assert f.read() == contenu
            assert len(cd.codes("XX", 5, "chiffres", registry=True)) == 5


def test_ancien_registre_illisible():
    with chez() as (ancien, _nouveau, _env):
        os.makedirs(ancien)
        refuse("err_registry", ancien)
        assert os.path.isdir(ancien)
    if os.name == "nt" or os.geteuid() == 0:
        print("  (droits refusés : vérifiés sous Linux et macOS sans le compte root)")
        return
    for cible in (lambda a: a, os.path.dirname):
        with chez() as (ancien, nouveau, _env):
            ecrire(ancien, CENT[:10])
            os.chmod(cible(ancien), 0)
            try:
                refuse("err_registry", ancien)
            finally:
                os.chmod(cible(ancien), 0o700)
            registry.reprendre_ancien_registre()
            assert codes_de(nouveau) == set(CENT[:10])


def test_nouveau_registre_abime_l_ancien_reste():
    with chez() as (ancien, nouveau, _env):
        ecrire(ancien, CENT[:10])
        os.makedirs(os.path.dirname(nouveau), exist_ok=True)
        with open(nouveau, "wb") as f:
            f.write(b"pas une base" * 500)
        refuse("err_registry_damaged", nouveau)
        assert codes_de(ancien) == set(CENT[:10])


COUPURES = {
    "pendant la copie": "r.Registre.__init__ = piege_init",
    "avant l'enregistrement": "r._lots = piege_lots",
    "avant la relecture": "r.Registre.deja_donnes = lambda *_a: mourir()",
    "avant le retrait": "r.retirer = lambda *_a: mourir()",
    "après le retrait": "vrai = r.retirer; r.retirer = lambda c: (vrai(c), mourir())",
}
PIEGE = """
import os, sys
from shintmikuji import registry as r
mourir = lambda: os._exit(9)
vrais_lots, vraie_init = r._lots, r.Registre.__init__

def piege_lots(base):
    yield from vrais_lots(base)
    mourir()

class Base:
    def __init__(self, base): self.base = base
    def __getattr__(self, nom): return getattr(self.base, nom)
    def __enter__(self): return self.base.__enter__()
    def __exit__(self, *a): return self.base.__exit__(*a)
    def executemany(self, ordre, lot):
        self.base.executemany(ordre, lot[:len(lot) // 2])
        mourir()

def piege_init(self, *a):
    vraie_init(self, *a)
    self.base = Base(self.base)
"""


def test_coupure_a_chaque_etape():
    codes = [f"PROMO-{i:05d}" for i in range(12000)]
    for nom, piege in COUPURES.items():
        with chez() as (ancien, nouveau, env):
            ecrire(ancien, codes[:8000])
            ecrire(nouveau, codes[7000:])
            r = subprocess.run([sys.executable, "-c", PIEGE + piege + "\nr.reprendre_ancien_registre()"], cwd=RACINE,
                               env=dict(os.environ, **env), capture_output=True, text=True, timeout=60)
            assert r.returncode == 9, (nom, r)
            assert os.path.exists(ancien) == (nom != "après le retrait"), nom
            restants = codes_de(nouveau) | (codes_de(ancien) if os.path.exists(ancien) else set())
            assert restants == set(codes), nom
            registry.reprendre_ancien_registre()
            assert [ligne[0] for ligne in lire(nouveau)] == codes and not os.path.exists(ancien), nom
            print(f"  coupure {nom} : 12000 codes retrouvés")


def test_coupure_au_hasard():
    codes = [f"PROMO-{i:06d}" for i in range(60000)]
    with chez() as (ancien, nouveau, env):
        ecrire(ancien, codes)
        for essai in range(8):
            p = subprocess.Popen([sys.executable, "-c", "from shintmikuji import registry as r; print(1, flush=True)\n"
                                  "r.reprendre_ancien_registre()"], cwd=RACINE, env=dict(os.environ, **env),
                                 stdout=subprocess.PIPE)
            p.stdout.readline()
            time.sleep(.04 * essai)
            p.send_signal(signal.SIGTERM if os.name == "nt" else signal.SIGKILL)
            p.communicate()
            if not os.path.exists(ancien):
                assert codes_de(nouveau) == set(codes)
                ecrire(ancien, codes)
        registry.reprendre_ancien_registre()
        assert [ligne[0] for ligne in lire(nouveau)] == codes and not os.path.exists(ancien)


def test_gros_registre():
    codes = [f"{i:06d}" for i in range(300000)]
    with chez() as (ancien, nouveau, _env):
        ecrire(ancien, codes, "chiffres:XXXXXX")
        debut = time.perf_counter()
        registry.reprendre_ancien_registre()
        print(f"  300000 codes repris en {time.perf_counter() - debut:.1f} s")
        assert [ligne[0] for ligne in lire(nouveau)] == codes and not os.path.exists(ancien)
        assert not set(cd.codes("XXXXXX", 5000, "chiffres", registry=True)) & set(codes)


def test_historique_vide_ne_revient_pas():
    with chez() as (ancien, nouveau, _env):
        ecrire(ancien, CENT[:50])
        cd.vider_registre()
        assert not os.path.exists(ancien) and not lire(nouveau)
        registry.reprendre_ancien_registre()
        assert not lire(nouveau)
        assert set(cd.codes("XX", 99, "chiffres", registry=True)) == set(SAUF_EXEMPLE)


def test_autre_lancement_qui_finit_juste_avant():
    ouvrir = registry._ouvrir_ancien
    with chez() as (ancien, nouveau, _env):
        ecrire(ancien, SAUF_EXEMPLE[:60])
        ecrire(nouveau, SAUF_EXEMPLE[:60])
        with mock.patch.object(registry, "_ouvrir_ancien", lambda chemin: (os.remove(chemin), ouvrir(chemin))[1]):
            assert set(cd.codes("XX", 39, "chiffres", registry=True)) == set(SAUF_EXEMPLE[60:])


def test_plusieurs_programmes_en_meme_temps():
    with chez() as (ancien, nouveau, env):
        ecrire(ancien, SAUF_EXEMPLE[:59])
        lots = [subprocess.Popen([sys.executable, "-m", "shintmikuji", "XX", "-n", "10", "--alphabet", "digits",
                                  "--registry"], cwd=RACINE, env=dict(os.environ, **env), stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True) for _ in range(4)]
        sorties = [p.communicate(timeout=60) for p in lots]
        assert not any(erreur for _codes, erreur in sorties), sorties
        donnes = [c for codes, _erreur in sorties for c in codes.split()]
        assert sorted(donnes) == SAUF_EXEMPLE[59:] and not os.path.exists(ancien), donnes
        assert [ligne[0] for ligne in lire(nouveau)] == SAUF_EXEMPLE


ANCIEN_PROGRAMME = """
import os, sqlite3, sys
print("pret", flush=True)
for i in range(int(sys.argv[2]), int(sys.argv[3])):
    os.makedirs(os.path.dirname(sys.argv[1]), exist_ok=True)
    try:
        base = sqlite3.connect(sys.argv[1], timeout=10)
    except sqlite3.Error:
        continue
    try:
        for ordre in %r:
            base.execute(ordre)
        with base:
            base.execute("INSERT INTO codes VALUES (?, 'ancien', '')", (f"VIEUX-{i:05d}",))
        print(f"VIEUX-{i:05d}")
    except sqlite3.Error:
        pass
    finally:
        base.close()
""" % (SCHEMA_5,)


def test_ancien_programme_encore_ouvert():
    with chez() as (ancien, nouveau, env):
        ecrire(ancien, CENT)
        vieux = [subprocess.Popen([sys.executable, "-c", ANCIEN_PROGRAMME, ancien, str(1000 * i), str(1000 * i + 60)],
                                  env=dict(os.environ, **env), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  bufsize=0) for i in range(2)]
        for p in vieux:
            p.stdout.readline()
        while any(p.poll() is None for p in vieux):
            with contextlib.suppress(ValueError):
                registry.reprendre_ancien_registre()
            time.sleep(.05)
        donnes = {c for p in vieux for c in p.communicate()[0].decode().split()}
        registry.reprendre_ancien_registre()
        connus = codes_de(nouveau)
        assert donnes and donnes | set(CENT) <= connus, (len(donnes), (donnes | set(CENT)) - connus)
        # A code saved while SQLite reported an error to the old program was not shown: it only counts as given.
        assert all(re.fullmatch(r"VIEUX-0[01]0[0-5]\d", c) for c in connus - set(CENT)), connus


def test_sortie_jamais_sur_l_ancien_registre():
    with chez() as (ancien, _nouveau, env):
        os.makedirs(os.path.dirname(ancien))
        with open(ancien, "wb") as f:
            f.write(b"pas une base")
        r = cli("EKL-XXXX", "-o", ancien, env=env)
        assert r.returncode == 1 and cd.texte("cli_output_registry", "en", file=ancien) in r.stderr, r
        with open(ancien, "rb") as f:
            assert f.read() == b"pas une base"


def test_page_web_au_lancement():
    with chez() as (ancien, nouveau, env):
        ecrire(ancien, CENT[:10])
        with serveur_web(env=env) as url:
            assert codes_de(nouveau) == set(CENT[:10]) and not os.path.exists(ancien)
            assert requete(url + "api/vider", {})[0] == 200
        with serveur_web(env=env):
            assert not lire(nouveau)


def test_reglages_de_la_page_web(navigateur):
    with chez() as (_ancien, _nouveau, env), serveur_web(env=env) as url:
        contexte = navigateur.new_context(color_scheme="light", locale="en-US")
        page = contexte.new_page()
        page.goto(url)
        page.evaluate("""() => {
            for (const [c, v] of [["theme", "sombre"], ["langue", "ja"], ["effets", "aucun"], ["chaos", "0"]])
                localStorage.setItem("chaosdigits." + c, v);
            localStorage.setItem("shintmikuji.langue", "fr");
        }""")
        for _ in range(2):
            page.reload()
            assert page.evaluate("document.documentElement.dataset.theme") == "sombre"
            assert page.evaluate("document.documentElement.lang") == "fr"
            assert page.evaluate("({...localStorage})") == {
                "shintmikuji.theme": "sombre", "shintmikuji.langue": "fr", "shintmikuji.effets": "aucun",
                "shintmikuji.chaos": "0"}
        contexte.close()


def test_reglages_de_la_fenetre(fenetre):
    def ranger(nom, contenu):
        os.makedirs(os.path.dirname(fenetre.fichier_config(nom)), exist_ok=True)
        with open(fenetre.fichier_config(nom), "w", encoding="utf-8") as f:
            f.write(contenu)

    anciens = {"langue": "fr", "theme": "sombre", "effets": "legers", "chaos": False}
    with chez() as (_ancien, _nouveau, env), mock.patch.dict(os.environ, XDG_CONFIG_HOME=env["HOME"]):
        vieux = fenetre.fichier_config("ChaosDigits")
        assert fenetre.lire_config() == {}
        ranger("ChaosDigits", json.dumps(anciens))
        with mock.patch.object(fenetre.os, "replace", side_effect=OSError):
            assert fenetre.lire_config() == anciens and os.path.exists(vieux)
        assert fenetre.lire_config() == anciens and not os.path.exists(vieux)
        assert fenetre.lire_config() == anciens
        ranger("ChaosDigits", json.dumps({"langue": "de", "ancien": 1}))
        assert fenetre.lire_config() == dict(anciens, ancien=1) and not os.path.exists(vieux)
        ranger("ChaosDigits", "{abîmé")
        assert fenetre.lire_config() == dict(anciens, ancien=1) and os.path.exists(vieux)


def test_variables_d_environnement():
    with mock.patch.dict(os.environ):
        for nom in ("SHINTMIKUJI_LANG", "SHINTMIKUJI_EFFECTS", "CHAOSDIGITS_LANG", "CHAOSDIGITS_EFFECTS"):
            os.environ.pop(nom, None)
        assert effets_forces() is None
        os.environ.update(CHAOSDIGITS_LANG="ja", CHAOSDIGITS_EFFECTS="off")
        assert (langue_systeme(), effets_forces()) == ("ja", "aucun")
        os.environ.update(SHINTMIKUJI_LANG="ko", SHINTMIKUJI_EFFECTS="on")
        assert (langue_systeme(), effets_forces()) == ("ko", None)


RESTES = {
    "README.md": ["Formerly ChaosDigits"],
    "docs/releases/6.0.0.md": ["ChaosDigits becomes ShintMikuji", "does not delete `ChaosDigits.exe`",
                               "run `pipx uninstall chaosdigits`", "ChaosDigits devient ShintMikuji",
                               "ne supprime pas `ChaosDigits.exe`", "lance `pipx uninstall chaosdigits`"],
    "shintmikuji/chaos.py": ['PERSONNALISATION = b"ChaosDigits Chaos mode"', 'person=b"ChaosDigits v5"'],
    "shintmikuji/registry.py": ['NOM, ANCIEN_NOM = "ShintMikuji", "ChaosDigits"'],
    "shintmikuji/i18n.py": ['os.environ.get("CHAOSDIGITS_" + nom, "")'],
    "shintmikuji/web.py": ['localStorage.getItem("chaosdigits." + cle)', 'localStorage.removeItem("chaosdigits." + cle)'],
}
TESTS_DE_REPRISE = {"tests/test_reprise.py", ".github/scripts/reprise_ci.py"}


def test_ancien_nom_nulle_part_ailleurs():
    ancien = re.compile(rb"(?i:chaos(<[^>]*>|[ _-])?digits)|[\"'>]Chaos[\"'<]|text=[\"']Digits")
    vus = set()
    for racine, dossiers, noms in os.walk(RACINE):
        dossiers[:] = [d for d in dossiers if d not in (".git", ".venv", "__pycache__", "avant", "ancien", "build", "dist")
                       and not d.endswith(".egg-info")]
        for nom in noms:
            chemin = os.path.relpath(os.path.join(racine, nom), RACINE).replace(os.sep, "/")
            if chemin in TESTS_DE_REPRISE or nom.endswith((".pyc", ".spec")) or chemin == ".git":
                continue
            assert not ancien.search(chemin.encode("utf-8")), chemin
            with open(os.path.join(racine, nom), "rb") as f:
                contenu = f.read()
            for permis in RESTES.get(chemin, ()):
                assert contenu.count(permis.encode()) == 1, (chemin, permis)
                contenu = contenu.replace(permis.encode(), b"")
                vus.add(permis)
            lignes = [ligne[:200] for ligne in contenu.splitlines() if ancien.search(ligne)]
            assert not lignes, (chemin, lignes)
    assert vus == {permis for liste in RESTES.values() for permis in liste}


def principal():
    choix = sys.argv[1:]
    for nom, test in list(globals().items()):
        if not nom.startswith("test_") or not callable(test) or (choix and not any(c in nom for c in choix)):
            continue
        if nom == "test_reglages_de_la_page_web":
            if not test_page.sync_playwright:
                print("  (playwright absent : réglages de la page non vérifiés ici)")
                continue
            with test_page.sync_playwright() as playwright:
                test(test_page.lancer_navigateur(playwright))
        elif nom == "test_reglages_de_la_fenetre":
            try:
                from shintmikuji.ui import fenetre
            except ImportError:
                print("  (customtkinter absent : réglages de la fenêtre non vérifiés ici)")
                continue
            test(fenetre)
        else:
            test()
        print(f"OK  {nom}", flush=True)


if __name__ == "__main__":
    principal()
    print("TOUS LES TESTS SONT PASSÉS")
