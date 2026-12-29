# -*- coding: utf-8 -*-
import contextlib
import os
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit

DOSSIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [DOSSIER, os.path.dirname(DOSSIER)]

from shintmikuji.ui.theme import PRESETS, THEMES as COULEURS  # noqa: E402
from test_v6 import cd, lire_xlsx, serveur_web  # noqa: E402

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
        contexte.add_init_script("try { localStorage.setItem('shintmikuji.effets', 'aucun'); } catch (e) { }")
        page = contexte.new_page()
        page.erreurs = []
        page.on("pageerror", lambda e: page.erreurs.append(str(e)))
        try:
            page.goto(url + "?lang=" + lang)
            yield page
            assert not page.erreurs, page.erreurs
        finally:
            contexte.close()


def dans_chaque_langue(page):
    for lang in cd.LANGUES:
        page.evaluate("l => choisirLangue(l)", lang)
        yield lang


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


def texte_focus(page):
    return page.evaluate("document.activeElement.id || document.activeElement.className")


def test_tab_ignore_les_panneaux_fermes():
    with page_ouverte() as page:
        for panneau in (None, "options", "details"):
            if panneau:
                ouvrir(page, panneau)
            page.evaluate("document.activeElement.blur()")
            for _ in range(60):
                page.keyboard.press("Tab")
                assert page.evaluate("""() => { const e = document.activeElement, r = e.getBoundingClientRect(),
                    c = e.closest(".repli"); return e === document.body || r.height > 0 && (!c || c.classList.contains("ouvert")); }"""), \
                    texte_focus(page)


def test_fenetre_qr():
    with page_ouverte(640, 360) as page:
        codes = generer(page, 3)
        bouton = page.locator("#codes button.qr").nth(1)
        bouton.focus()
        for fermer in ("Escape", "bouton", "dehors"):
            page.keyboard.press("Enter")
            fenetre = page.get_by_role("dialog", name=cd.texte("qr_title", "en"))
            expect(fenetre).to_be_visible()
            expect(page.locator("#qr-fermer")).to_be_in_viewport(ratio=1)
            expect(page.locator("#qr-img")).to_have_attribute("alt", f"{cd.texte('qr_title', 'en')} : {codes[1]}")
            for _ in range(6):
                page.keyboard.press("Tab")
                assert page.evaluate("""document.activeElement === document.body
                    || !!document.activeElement.closest("dialog")"""), texte_focus(page)
            if fermer == "Escape":
                page.keyboard.press("Escape")
            elif fermer == "bouton":
                page.click("#qr-fermer")
            else:
                page.mouse.click(3, 3)
            expect(fenetre).to_be_hidden()
            assert page.evaluate("document.activeElement === document.querySelectorAll('#codes button.qr')[1]"), fermer


def test_qr_trop_long_explique():
    with page_ouverte(375, 700, "fr") as page:
        preset(page, "ticket")
        ouvrir(page, "options")
        page.click("#lien-motif")
        page.fill("#motif", "é" * 180 + "XXXX")
        generer(page, 1)
        message = cd.texte("err_qr_long", "fr")
        expect(page.locator("#billet")).to_contain_text(message)
        expect(page.locator("#billet-img")).to_be_hidden()
        page.locator("#codes button.qr").first.click()
        expect(page.locator("#fenetre-qr")).to_contain_text(message)
        expect(page.locator("#qr-img")).to_be_hidden()
        expect(page.locator("#qr-png")).to_be_hidden()
        page.click("#qr-fermer")
        page.fill("#motif", "TICKET-XXXX")
        generer(page, 1)
        expect(page.locator("#billet-img")).to_be_visible()
        expect(page.locator("#billet")).not_to_contain_text(message)


DEBORDE = """() => { const l = document.documentElement.clientWidth, trop = [];
    if (document.documentElement.scrollWidth > l) trop.push("page " + document.documentElement.scrollWidth);
    for (const e of document.querySelectorAll("main *, dialog[open], dialog[open] *, #toast")) {
        const r = e.getBoundingClientRect();
        if (r.width && r.height && getComputedStyle(e).visibility !== "hidden" && (r.left < -1 || r.right > l + 1))
            trop.push(`${e.tagName}#${e.id}.${e.className} ${Math.round(r.left)}..${Math.round(r.right)}`);
    } return trop.slice(0, 5); }"""


MOTS_COUPES = """() => {
    const coupes = [];
    for (const e of document.querySelectorAll("h1, button")) {
        const noeuds = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
        while (noeuds.nextNode()) for (const mot of noeuds.currentNode.textContent.matchAll(/[\\p{L}\\p{N}]+/gu)) {
            if (/[\\u3040-\\u30ff\\u4e00-\\u9fff\\uac00-\\ud7af]/.test(mot[0]) || e.classList.contains("code")) continue;
            const zone = document.createRange();
            zone.setStart(noeuds.currentNode, mot.index); zone.setEnd(noeuds.currentNode, mot.index + mot[0].length);
            if (new Set([...zone.getClientRects()].map(r => Math.round(r.top))).size > 1) coupes.push(mot[0]);
        }
    } return coupes; }"""


def test_rien_ne_depasse_sur_telephone():
    for largeur in (320, 375):
        with page_ouverte(largeur, 640, args=("--chaos",)) as page:
            for lang in cd.LANGUES:
                page.evaluate("l => choisirLangue(l)", lang)
                for nom in ("licence", "memorable", "ticket"):
                    preset(page, nom)
                    generer(page, 2)
                    assert not page.evaluate(DEBORDE), (largeur, lang, nom, page.evaluate(DEBORDE))
                    assert not page.evaluate(MOTS_COUPES), (largeur, lang, nom, page.evaluate(MOTS_COUPES))
                page.click("#btn-enregistrer")
                assert not page.evaluate(DEBORDE), (largeur, lang, "menu", page.evaluate(DEBORDE))
                page.keyboard.press("Escape")
                page.click("#btn-langue")
                assert not page.evaluate(DEBORDE), (largeur, lang, "langues", page.evaluate(DEBORDE))
                page.keyboard.press("Escape")
                for panneau in ("options", "details"):
                    page.click("#btn-" + panneau)
                    if panneau == "details":
                        page.wait_for_selector("#sources td.ok")
                    assert not page.evaluate(DEBORDE), (largeur, lang, panneau, page.evaluate(DEBORDE))
                page.click("#btn-details")
                page.locator("#codes button.qr").first.click()
                assert not page.evaluate(DEBORDE), (largeur, lang, "qr", page.evaluate(DEBORDE))
                page.keyboard.press("Escape")


CHAMPS = """() => { const vus = [...document.querySelectorAll(".champs:not([hidden]) > :not([hidden])")].map(
        e => [...e.children].map(x => x.getBoundingClientRect()));
    return {etiquettes: vus.map(v => v[0].top), hauts: vus.map(v => v[1].top), hauteurs: vus.map(v => v[1].height)}; }"""


def test_champs_alignes():
    for theme in ("light", "dark"):
        with page_ouverte(color_scheme=theme) as page:
            for nom in ("promo", "memorable", "motif"):
                if nom == "motif":
                    page.locator("#lien-motif").evaluate("e => e.click()")
                else:
                    preset(page, nom)
                for lang in dans_chaque_langue(page):
                    mesures = page.evaluate(CHAMPS)
                    assert len(mesures["hauts"]) == (2 if nom == "motif" else 4), mesures
                    for valeurs in mesures.values():
                        assert max(valeurs) - min(valeurs) < .6, (theme, nom, lang, mesures)


MARGES = """() => [...document.querySelectorAll("#presets button")].flatMap(b => {
    const zone = document.createRange(), r = b.getBoundingClientRect();
    zone.selectNodeContents(b);
    return [...zone.getClientRects()].flatMap(t => [t.left - r.left, r.right - t.right, t.top - r.top, r.bottom - t.bottom]);
})"""


def test_presets_gardent_leurs_marges():
    for largeur, theme in ((1000, "light"), (1000, "dark"), (820, "light"), (701, "dark"), (375, "light"), (320, "dark")):
        with page_ouverte(largeur, color_scheme=theme) as page:
            for lang in dans_chaque_langue(page):
                assert min(page.evaluate(MARGES)) >= 10, (largeur, theme, lang, min(page.evaluate(MARGES)))
                assert not page.evaluate(DEBORDE), (largeur, lang, page.evaluate(DEBORDE))
                assert not page.evaluate(MOTS_COUPES), (largeur, lang, page.evaluate(MOTS_COUPES))


CACHES = """() => [...document.querySelectorAll("#codes button, output, .segments button, .bouton, .preset, .option label")]
    .filter(e => e.offsetParent && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== "inline")
    .map(e => e.textContent)"""


def test_aucun_texte_cache():
    for largeur, theme in ((1000, "light"), (720, "dark"), (320, "light"), (320, "dark")):
        with page_ouverte(largeur, color_scheme=theme) as page:
            for nom in ("licence", "ticket", "memorable"):
                preset(page, nom)
                page.fill("#prefixe", "PROMOTION-2026")
                generer(page, 5)
                for panneau in ("options", "details"):
                    ouvrir(page, panneau)
                    for lang in ("de", "ar", "ja", "en"):
                        page.evaluate("l => choisirLangue(l)", lang)
                        page.wait_for_timeout(150)
                        assert not page.evaluate(CACHES), (largeur, theme, nom, lang, page.evaluate(CACHES))
                        assert not page.evaluate(DEBORDE), (largeur, theme, nom, lang, page.evaluate(DEBORDE))
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (largeur, nom, lang)


def test_poissons_hors_du_titre():
    with page_ouverte(1000, 420, color_scheme="dark") as page:
        page.evaluate("document.hasFocus = () => true")
        zone = """() => { const e = document.querySelector("#aquarium"), d = devicePixelRatio;
            const bas = document.querySelector(".tete").getBoundingClientRect().bottom;
            return [...e.getContext("2d").getImageData(0, 0, e.width, Math.floor(bas * d)).data].join(); }"""
        vide = page.evaluate(zone)
        page.evaluate("Aquarium.appliquer('complets')")
        for _ in range(12):
            page.wait_for_timeout(250)
            assert page.evaluate(zone) == vide


def test_panneau_entier_apres_redimensionnement():
    with page_ouverte(1000, 700, "de", args=("--chaos",)) as page:
        for panneau in ("options", "details"):
            page.set_viewport_size({"width": 1000, "height": 700})
            ouvrir(page, panneau)
            if panneau == "details":
                page.wait_for_selector("#sources td.ok")
            page.set_viewport_size({"width": 340, "height": 700})
            page.wait_for_timeout(250)
            assert page.evaluate("""p => { const e = document.querySelector("#" + p);
                const bas = Math.max(...[...e.querySelectorAll("*")].map(x => x.getBoundingClientRect().bottom));
                return bas <= e.getBoundingClientRect().bottom + 1; }""", panneau), panneau


def test_double_clic_une_seule_demande():
    with page_ouverte() as page:
        demandes = []
        page.route("**/api/codes", lambda route: demandes.append(route))
        bouton = page.locator("#generer")
        bouton.dblclick()
        page.locator("#prefixe").press("Enter")
        page.wait_for_timeout(200)
        assert len(demandes) == 1 and bouton.get_attribute("aria-disabled") == "true"
        demandes.pop().fulfill(json={"codes": ["UN"]})
        expect(page.locator("#codes button.code")).to_have_text(["UN"])
        expect(bouton).not_to_have_attribute("aria-disabled", "true")
        bouton.click()
        page.wait_for_timeout(100)
        demandes.pop().abort()
        expect(page.locator("#toast")).to_have_text(cd.texte("server_stopped", "en"))
        expect(bouton).not_to_have_attribute("aria-disabled", "true")


def test_zip_montre_l_attente():
    with page_ouverte(lang="fr") as page:
        generer(page, 2)
        demandes = []
        page.route("**/api/zip", lambda route: demandes.append(route))
        for _ in range(2):
            page.evaluate("void enregistrer('zip')")
        page.wait_for_timeout(1800)
        toast, bouton = page.locator("#toast"), page.locator("#btn-enregistrer")
        assert len(demandes) == 1 and bouton.get_attribute("aria-disabled") == "true"
        expect(toast).to_have_text(cd.texte("saving", "fr"))
        assert "visible" in toast.get_attribute("class")
        with page.expect_download() as fichier:
            demandes.pop().continue_()
        assert fichier.value.suggested_filename == "qr-codes.zip"
        expect(toast).to_have_text(cd.texte("saved", "fr", file="qr-codes.zip"))
        expect(bouton).not_to_have_attribute("aria-disabled", "true")


def test_fichier_excel_depuis_la_page():
    with page_ouverte() as page:
        codes = generer(page, 4)
        page.click("#btn-enregistrer")
        with page.expect_download() as fichier:
            page.click("#menu-enregistrer [data-format=xlsx]")
        assert fichier.value.suggested_filename == "codes.xlsx"
        with open(fichier.value.path(), "rb") as f:
            assert [ligne[1][2] for ligne in lire_xlsx(f.read())[1:]] == codes


def test_numero_de_depart():
    with page_ouverte() as page:
        ouvrir(page, "options")
        page.click("#lien-motif")
        page.fill("#motif", "N#-XXXX")
        for saisie, attendu in (("7", 7), ("0", 0), ("", 1), ("-3", 1), ("1e3", 1), ("2.5", 1)):
            page.locator("#debut").focus()
            page.keyboard.press("Control+A")
            page.keyboard.press("Delete")
            page.keyboard.type(saisie)
            page.keyboard.press("Tab")
            expect(page.locator("#debut")).to_have_value(str(attendu))
            assert generer(page, 1)[0].startswith(f"N{attendu}-"), saisie


def test_noms_et_etats_pour_lecteur_d_ecran():
    with page_ouverte(lang="fr") as page:
        def t(cle):
            return cd.texte(cle, "fr")
        assert page.locator("#info").get_attribute("role") == "status"
        assert page.get_by_role("button", name=t("preset_promo"), pressed=True).count() == 1
        preset(page, "pin")
        assert page.locator("#presets [aria-pressed=true]").all_inner_texts() == [t("preset_pin")]
        assert page.locator("#types [aria-pressed=true]").all_inner_texts() == [t("type_digits")]
        ouvrir(page, "options")
        assert page.get_by_role("textbox", name=t("verify")).count() == 1
        for role in ("spinbutton", "slider"):
            assert page.get_by_role(role, name=t("how_many"), exact=True).count() == 1, role
        preset(page, "ticket")
        code = generer(page, 1)[0]
        nom = f"{t('qr_title')} : {code}"
        assert page.get_by_role("img", name=nom).count() == 1 and page.get_by_role("button", name=nom).count() == 1
        sans_nom = page.evaluate("""() => [...document.querySelectorAll("button, input, select, a")].filter(e =>
            e.offsetParent && !(e.textContent.trim() || e.title || e.ariaLabel || [...(e.labels || [])].some(l => l.textContent.trim()))
        ).map(e => e.id)""")
        assert not sans_nom, sans_nom


def test_menus_au_clavier():
    with page_ouverte(lang="fr") as page:
        generer(page, 2)
        for bouton, menu, nombre in (("#btn-langue", "#menu-langue", 10), ("#btn-enregistrer", "#menu-enregistrer", 4)):
            entrees = page.locator(menu + " button")
            assert entrees.count() == nombre
            for fermer in ("Escape", "dehors", "Tab"):
                page.focus(bouton)
                page.keyboard.press("Enter")
                expect(page.locator(menu)).to_be_visible()
                assert page.locator(bouton).get_attribute("aria-expanded") == "true"
                page.keyboard.press("End")
                expect(entrees.nth(nombre - 1)).to_be_focused()
                page.keyboard.press("ArrowDown")
                expect(entrees.first).to_be_focused()
                page.keyboard.press("ArrowUp")
                page.keyboard.press("Home")
                expect(entrees.first).to_be_focused()
                if fermer == "dehors":
                    page.mouse.click(5, 5)
                else:
                    page.keyboard.press(fermer)
                expect(page.locator(menu)).to_be_hidden()
                assert page.locator(bouton).get_attribute("aria-expanded") == "false", fermer
                if fermer == "Escape":
                    expect(page.locator(bouton)).to_be_focused()
        page.focus("#btn-langue")
        page.keyboard.press("Enter")
        expect(page.locator("#menu-langue [aria-checked=true]")).to_be_focused()
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        expect(page.locator("#generer")).to_have_text(cd.texte("generate", "de"))
        expect(page.locator("#btn-langue")).to_be_focused()


CONTRASTES = """() => {
    const lire = c => { const m = c.match(/[\\d.]+/g).map(Number); return m.length < 4 ? [...m, 1] : m; };
    const lum = c => { const v = c.map(x => (x /= 255) <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4);
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
    const faibles = [];
    for (const e of document.querySelectorAll("body *")) {
        const texte = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join("");
        if (!texte && !(e.tagName === "INPUT" && e.value) || !e.getClientRects().length || e.disabled
            || getComputedStyle(e).visibility === "hidden" || e.closest("script, style, option")) continue;
        let fond = e; while (fond && lire(getComputedStyle(fond).backgroundColor)[3] < 1) fond = fond.parentElement;
        const a = lum(lire(getComputedStyle(e).color).slice(0, 3));
        const b = lum(lire(getComputedStyle(fond || document.body).backgroundColor).slice(0, 3));
        const r = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
        if (r < 4.5) faibles.push(`${e.tagName}#${e.id}.${e.className} « ${texte} » ${r.toFixed(2)}`);
    } return faibles; }"""


def controler_contrastes(page):
    assert not page.evaluate(CONTRASTES), page.evaluate(CONTRASTES)


def test_contrastes():
    for theme in ("light", "dark"):
        with page_ouverte(args=("--chaos",), color_scheme=theme) as page:
            for nom in ("ticket", "memorable", "pin"):
                preset(page, nom)
                code = generer(page, 1)[0]
                controler_contrastes(page)
            page.locator("#codes button.code").click()
            expect(page.locator("#toast")).to_have_text(cd.texte("copied", "en", code=code))
            page.wait_for_timeout(300)
            assert page.evaluate("document.querySelector('.copie').matches(':hover')")
            controler_contrastes(page)
            for bouton in page.locator("#presets button, .segments button, .resultats-tete .bouton, #generer").all():
                if bouton.is_visible():
                    bouton.hover()
                    page.wait_for_timeout(130)
                    controler_contrastes(page)
            ouvrir(page, "options")
            for essai in ("ABC", code + cd.codes("X", check=True)[0]):
                page.fill("#verifier", essai)
                page.wait_for_timeout(400)
                controler_contrastes(page)
            ouvrir(page, "details")
            page.wait_for_selector("#sources td.ok")
            page.click("#btn-langue")
            controler_contrastes(page)
            page.keyboard.press("Escape")
            page.fill("#nombre", "0")
            page.click("#generer")
            expect(page.locator("#toast")).to_have_text(cd.texte("count_error", "en", max=1000))
            controler_contrastes(page)


def fond(page):
    return page.evaluate("""() => { const p = document.querySelector("#aquarium").getContext("2d").getImageData(12, 40, 1, 1).data;
        return [getComputedStyle(document.body).backgroundColor, `rgb(${p[0]}, ${p[1]}, ${p[2]})`]; }""")


def rgb(theme, cle="fond"):
    return "rgb(%d, %d, %d)" % tuple(int(COULEURS[theme][cle][i:i + 2], 16) for i in (1, 3, 5))


def test_choix_du_theme():
    with page_ouverte(color_scheme="light") as page:
        assert fond(page) == [rgb("clair")] * 2
        page.emulate_media(color_scheme="dark")
        page.wait_for_timeout(100)
        assert fond(page) == [rgb("sombre")] * 2
        ouvrir(page, "details")
        choix = page.locator("#themes button")
        for i, theme in ((1, "clair"), (2, "sombre"), (1, "clair")):
            choix.nth(i).click()
            assert fond(page) == [rgb(theme)] * 2 and page.locator("#themes [aria-pressed=true]").count() == 1
            page.reload()
            assert fond(page) == [rgb(theme)] * 2
            expect(choix.nth(i)).to_have_attribute("aria-pressed", "true")
            ouvrir(page, "details")
        choix.nth(0).click()
        assert fond(page) == [rgb("sombre")] * 2
        for lang in dans_chaque_langue(page):
            assert choix.all_inner_texts() == [cd.texte("theme_" + c, lang) for c in ("system", "light", "dark")]


def test_nom_affiche():
    with page_ouverte() as page:
        assert page.title() == page.inner_text("h1") == "ShintMikuji"


def test_capteurs_rates_expliques():
    with page_ouverte(args=("--chaos",)) as page:
        page.route("**/api/etat*", lambda route: route.fulfill(json={"pret": True, "echec": True, "chaos_permis": True}))
        ouvrir(page, "details")
        expect(page.locator("#bilan")).to_have_text(cd.texte("harvest_failed", "en"))


def lancer_navigateur(playwright):
    try:
        return playwright.chromium.launch()
    except Error:
        return playwright.chromium.launch(channel="chrome")


def principal():
    global NAVIGATEUR
    if sync_playwright is None:
        if os.environ.get("CI"):
            sys.exit("playwright manque")
        print("  (playwright absent : page vérifiée seulement dans la CI)")
        return
    choix = sys.argv[1:]
    with sync_playwright() as p:
        NAVIGATEUR = lancer_navigateur(p)
        for nom, test in list(globals().items()):
            if nom.startswith("test_") and callable(test) and (not choix or any(c in nom for c in choix)):
                test()
                print(f"OK  {nom}", flush=True)
        NAVIGATEUR.close()


if __name__ == "__main__":
    principal()
    print("TOUS LES TESTS SONT PASSÉS")
