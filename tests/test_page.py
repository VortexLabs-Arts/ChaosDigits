# -*- coding: utf-8 -*-
import contextlib
import os
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit

DOSSIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [DOSSIER, os.path.dirname(DOSSIER)]

from chaosdigits.ui.theme import PRESETS  # noqa: E402
from test_v6 import cd, serveur_web  # noqa: E402

try:
    from playwright.sync_api import Error, expect, sync_playwright
except ImportError:
    sync_playwright = None

NAVIGATEUR = None
PRESETS = [p[0] for p in PRESETS]


@contextlib.contextmanager
def page_ouverte(largeur=1000, hauteur=800, lang="en", args=(), **options):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as dossier, \
            serveur_web(*args, env={"XDG_DATA_HOME": dossier, "APPDATA": dossier, "HOME": dossier}) as url:
        contexte = NAVIGATEUR.new_context(viewport={"width": largeur, "height": hauteur}, **options)
        contexte.add_init_script("try { localStorage.setItem('chaosdigits.effets', 'aucun'); } catch (e) { }")
        page = contexte.new_page()
        page.erreurs = []
        page.on("pageerror", lambda e: page.erreurs.append(str(e)))
        try:
            page.goto(url + "?lang=" + lang)
            yield page
            assert not page.erreurs, page.erreurs
        finally:
            contexte.close()


def preset(page, nom):
    page.locator("#presets button").nth(PRESETS.index(nom)).click()


def generer(page, n=None):
    if n is not None:
        page.fill("#nombre", str(n))
    with page.expect_response("**/api/codes") as reponse:
        page.click("#generer")
    codes = reponse.value.json()["codes"]
    expect(page.locator("#codes button.code")).to_have_text(codes)
    return codes


def ouvrir(page, panneau):
    page.click("#btn-" + panneau)
    page.wait_for_timeout(200)


def test_verification_suit_les_reglages():
    with page_ouverte() as page:
        ouvrir(page, "options")
        resultat, champ = page.locator("#resultat-verif"), page.locator("#verifier")
        valide, invalide = (cd.texte(cle, "en") for cle in ("valid", "invalid"))
        champ.fill(cd.codes("PROMO-XXXXX", 1, check=True)[0])
        expect(resultat).to_have_text(valide)
        champ.fill(next(c for c in cd.codes("XXXXXX", 50, "digits", check=True) if not cd.verify(c)))
        expect(resultat).to_have_text(invalide)
        preset(page, "pin")
        expect(resultat).to_have_text(valide)
        page.locator("#types button").nth(2).click()
        expect(resultat).to_have_text(invalide)
        champ.fill(cd.codes(n=1, memorable=True, check=True)[0])
        preset(page, "memorable")
        expect(resultat).to_have_text(valide)
        champ.fill("")
        expect(resultat).to_have_text("")


def test_verification_ignore_une_reponse_en_retard():
    with page_ouverte() as page:
        ouvrir(page, "options")
        lents = []

        def ralentir(route):
            if "LENT" in route.request.post_data:
                lents.append(route)
            else:
                route.continue_()
        page.route("**/api/verifier", ralentir)
        champ, resultat = page.locator("#verifier"), page.locator("#resultat-verif")
        for suite, attendu in ((cd.codes("PROMO-XXXXX", 1, check=True)[0], cd.texte("valid", "en")), ("", "")):
            champ.fill("LENT-XXXX")
            page.wait_for_timeout(300)
            champ.fill(suite)
            expect(resultat).to_have_text(attendu)
            lents.pop().fulfill(json={"valide": False})
            page.wait_for_timeout(200)
            expect(resultat).to_have_text(attendu)


def billet(page, code):
    expect(page.locator("#billet-code")).to_have_text(code)
    assert page.locator("#billet").is_visible()
    lien = page.locator("#billet-png")
    adresses = page.locator("#billet-img").get_attribute("src"), lien.get_attribute("href")
    assert all(parse_qs(urlsplit(a).query)["code"] == [code] for a in adresses), (code, adresses)


def test_billet_correspond_a_la_liste():
    with page_ouverte() as page:
        codes = generer(page, 3)
        preset(page, "ticket")
        billet(page, codes[0])
        page.locator("#codes button.code").nth(2).click()
        billet(page, codes[2])
        preset(page, "promo")
        assert page.locator("#billet").is_hidden()
        nouveaux = generer(page, 2)
        preset(page, "ticket")
        billet(page, nouveaux[0])


def test_motif_personnalise_garde_le_prefixe():
    with page_ouverte() as page:
        for prefixe, sep, longueur in (("EXTRA", "-", "5"), ("A#1", "-", "10"), ("A\\X", "_", "6"), ("", "-", "20")):
            page.fill("#prefixe", prefixe)
            page.select_option("#separateur", sep)
            page.select_option("#longueur", longueur)
            page.locator("#lien-motif").evaluate("e => e.click()")
            attendu = cd.motif_simple(prefixe, sep, int(longueur))
            expect(page.locator("#motif")).to_have_value(attendu)
            assert generer(page, 1)[0].startswith(prefixe)
            page.locator("#lien-motif").evaluate("e => e.click()")


def principal():
    global NAVIGATEUR
    if sync_playwright is None:
        if os.environ.get("CI"):
            sys.exit("playwright manque")
        print("  (playwright absent : page vérifiée seulement dans la CI)")
        return
    choix = sys.argv[1:]
    with sync_playwright() as p:
        try:
            NAVIGATEUR = p.chromium.launch()
        except Error:
            NAVIGATEUR = p.chromium.launch(channel="chrome")
        for nom, test in list(globals().items()):
            if nom.startswith("test_") and callable(test) and (not choix or any(c in nom for c in choix)):
                test()
                print(f"OK  {nom}", flush=True)
        NAVIGATEUR.close()


if __name__ == "__main__":
    principal()
    print("TOUS LES TESTS SONT PASSÉS")
