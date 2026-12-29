# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import time
from types import SimpleNamespace

DOSSIER = tempfile.mkdtemp()
os.environ.update(XDG_CONFIG_HOME=DOSSIER, XDG_DATA_HOME=DOSSIER, APPDATA=DOSSIER)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import tkinter as tk

    import customtkinter as ctk
except ImportError:
    ctk = None
import shintmikuji as cd  # noqa: E402
from shintmikuji import registry  # noqa: E402

APP = fenetre = None


def vivre(duree=.15):
    fin = time.time() + duree
    while time.time() < fin:
        APP.update()
        time.sleep(.005)


def touche(nom):
    focus().event_generate(f"<{nom}>")
    vivre(.05)


def focus():
    return APP.nametowidget(APP.tk.eval("focus"))


def viser(widget):
    tk.Misc.focus_force(widget)
    vivre(.05)
    assert focus() is widget, widget


def descendants(widget):
    for enfant in widget.winfo_children():
        yield enfant
        if not isinstance(enfant, ctk.CTkSegmentedButton):
            yield from descendants(enfant)


def anneau_autour(widget):
    vivre(.05)
    traits = [t for t in APP.anneau if t.winfo_ismapped()]
    return len(traits) == 4 and all(
        widget.winfo_rootx() - 8 <= t.winfo_rootx() <= widget.winfo_rootx() + widget.winfo_width() + 8
        and widget.winfo_rooty() - 8 <= t.winfo_rooty() <= widget.winfo_rooty() + widget.winfo_height() + 8
        for t in traits)


def parcourir():
    vus = []
    APP.focus_force()
    vivre(.05)
    for _ in range(200):
        touche("Tab")
        if focus() in vus:
            return vus
        vus.append(focus())
    raise AssertionError("Tab ne boucle pas")


def test_tab_atteint_chaque_commande():
    for panneau in (None, "options", "details"):
        if panneau:
            APP._basculer(panneau)
            vivre(.4)
        vus = parcourir()
        commandes = [w for w in descendants(APP) if w.winfo_viewable() and isinstance(
            w, (ctk.CTkButton, ctk.CTkCheckBox, ctk.CTkOptionMenu, ctk.CTkSegmentedButton, tk.Listbox, tk.Entry))]
        assert APP.btn_langue in vus and APP.bouton in commandes
        assert not set(commandes) - set(vus), [(w, w.winfo_class()) for w in set(commandes) - set(vus)]
        for w in vus:
            viser(w)
            assert anneau_autour(w.master if isinstance(w, tk.Entry) else w), w
    APP._basculer("details")
    vivre(.4)


def test_langue_au_clavier():
    viser(APP.btn_langue)
    for ouvrir in ("space", "Return"):
        touche(ouvrir)
        assert APP.menu_langue.winfo_ismapped() and focus() is APP.items_langue["en"]
        touche("Escape")
        assert not APP.menu_langue.winfo_ismapped() and focus() is APP.btn_langue
    touche("Return")
    touche("Down")
    assert focus() is APP.items_langue["fr"] and anneau_autour(focus())
    touche("Return")
    assert APP.lang == "fr" and focus() is APP.btn_langue
    APP._choisir_langue("en")
    vivre()


def test_codes_au_clavier():
    viser(APP.bouton)
    touche("space")
    assert len(APP.codes) == 10
    viser(APP.liste)
    assert APP.liste.curselection() == (0,) and anneau_autour(APP.liste)
    touche("Down")
    touche("Down")
    touche("Return")
    assert APP.clipboard_get() == APP.codes[2] and APP.liste.curselection() == (2,)
    touche("Up")
    touche("space")
    assert APP.clipboard_get() == APP.codes[1]
    viser(APP.liste_qr)
    touche("Down")
    touche("Return")
    assert APP.fenetre_qr.winfo_ismapped() and APP.qr_code.cget("text") == APP.codes[1]
    assert anneau_autour(focus())
    touche("Escape")
    assert not APP.fenetre_qr.winfo_ismapped() and focus() is APP.liste_qr


def test_listes_defilent_ensemble():
    APP.nombre.delete(0, "end")
    APP.nombre.insert(0, "300")
    APP.generer()
    for liste in (APP.liste, APP.liste_qr):
        viser(liste)
        for nom in ("Control-End", "Up", "Home", "Next"):
            touche(nom)
            assert abs(APP.liste.nearest(0) - APP.liste_qr.nearest(0)) <= 1, nom


def test_qr_trop_long_explique():
    APP.codes = ["A" * 260]
    APP.genre = "ticket"
    APP._montrer_billet(0)
    vivre()
    assert not APP.billet.winfo_ismapped() and cd.texte("err_qr_long", "en") in APP.toast.cget("text")
    APP.toast.configure(text="")
    APP._ouvrir_qr(0)
    vivre()
    assert not (APP.fenetre_qr and APP.fenetre_qr.winfo_ismapped())
    assert cd.texte("err_qr_long", "en") in APP.toast.cget("text")
    APP._appliquer_preset(fenetre.PRESETS[1])
    APP.generer()


def test_tab_reste_dans_la_fenetre_qr():
    APP._ouvrir_qr(0)
    vivre()
    for nom in ("Tab", "Tab", "Tab", "Shift-Tab", "Shift-Tab"):
        avant = focus()
        touche(nom)
        assert focus() is not avant and APP._dans(focus(), APP.fenetre_qr), focus()
    APP._basculer_menu_langue()
    vivre()
    assert not APP.fenetre_qr.winfo_ismapped() and APP.menu_langue.winfo_ismapped()
    touche("Escape")
    assert focus().winfo_viewable() and not APP.menu_langue.winfo_ismapped()


def test_reglages_au_clavier():
    viser(APP.type)
    avant = APP.alphabet
    touche("Left")
    assert APP.alphabet != avant
    touche("Right")
    assert APP.alphabet == avant
    viser(APP.longueur)
    longueur = int(APP.longueur.get())
    touche("Down")
    assert int(APP.longueur.get()) == longueur + 1
    touche("Up")
    assert int(APP.longueur.get()) == longueur


def test_aucun_historique_sans_mode_chaos():
    def historiques():
        return [APP.hist_souris, APP.hist_molette, APP.hist_touches, APP._appuyees]

    def agir():
        viser(APP.prefixe._entry)
        for i in range(3):
            APP.prefixe.event_generate("<Motion>", x=5 + i, y=5, rootx=APP.winfo_rootx() + 60 + i, rooty=200)
            APP._molette(SimpleNamespace(delta=120))
            for evenement in ("<KeyPress-Control_L>", "<KeyRelease-Control_L>"):
                focus().event_generate(evenement)
        APP.update()

    assert not APP.var_chaos.get()
    agir()
    assert not any(historiques()) and APP._derniere_pos is None, historiques()
    APP._recolter = lambda: None
    APP.var_chaos.set(True)
    APP._chaos_change()
    agir()
    assert all(historiques()[:3]), historiques()
    APP.var_chaos.set(False)
    APP._chaos_change()
    vivre(.2)
    agir()
    assert not any(historiques()) and APP._derniere_pos is None, historiques()
    del APP._recolter


def contraste(couleur, fond):
    def lumiere(nom):
        parts = [v / 65535 for v in APP.winfo_rgb(APP._apply_appearance_mode(nom))]
        r, v, b = (p / 12.92 if p <= .03928 else ((p + .055) / 1.055) ** 2.4 for p in parts)
        return .2126 * r + .7152 * v + .0722 * b
    clair, sombre = sorted((lumiere(couleur), lumiere(fond)), reverse=True)
    return (clair + .05) / (sombre + .05)


def test_contrastes():
    for theme in ("sombre", "clair"):
        APP._appliquer_theme(theme)
        vivre()
        contrastes_du_theme()


def contrastes_du_theme():
    APP._recolter = lambda: None
    APP._basculer("details")
    vivre(.6)
    APP.var_chaos.set(True)
    APP._chaos_change()
    for i, cle in enumerate(APP.vars):
        APP.vars[cle].set(i % 2 == 0)
        APP._statut(cle, "attente")
    vivre()
    faibles = []
    for widget in descendants(APP):
        boutons = [widget]
        if isinstance(widget, ctk.CTkSegmentedButton):
            boutons = widget._buttons_dict.values()
            paires = [(widget.cget("text_color"), widget.cget("selected_hover_color"))]
        else:
            paires = []
        for bouton in boutons:
            texte = getattr(bouton, "_text_label", None) or getattr(bouton, "_label", None)
            if texte is not None and texte.cget("text") and bouton.cget("state") != "disabled":
                paires.append((texte.cget("fg"), texte.cget("bg")))
        faibles += [(str(widget), *p, round(contraste(*p), 2)) for p in paires if contraste(*p) < 4.5]
    APP.var_chaos.set(False)
    APP._chaos_change()
    APP._basculer("details")
    vivre(.6)
    del APP._recolter
    assert not faibles, faibles


def test_liste_en_lignes_entieres():
    largeur, depart = APP.winfo_width(), APP.winfo_height()
    APP.nombre.delete(0, "end")
    APP.nombre.insert(0, "100")
    for theme in ("clair", "sombre"):
        APP._appliquer_theme(theme)
        for preset, panneau in ((1, None), (6, None), (1, "options"), (1, "details")):
            APP._appliquer_preset(fenetre.PRESETS[preset])
            APP.generer()
            if panneau:
                APP._basculer(panneau)
            for hauteur in range(depart, depart - 60, -7):
                tk.Tk.wm_geometry(APP, f"{largeur}x{hauteur}")
                vivre(.05)
                for debut in (0, 40, 99):
                    APP.liste.see(debut)
                    APP.update()
                    premier, dernier = APP.liste.nearest(0), APP.liste.nearest(APP.liste.winfo_height())
                    bas = APP.liste.bbox(dernier)
                    ligne = APP.liste.bbox(premier + 1)[1] - APP.liste.bbox(premier)[1] if dernier > premier else bas[3]
                    assert APP.liste.winfo_height() == APP.liste_qr.winfo_height() == (dernier - premier + 1) * ligne, (
                        theme, preset, panneau, hauteur, APP.liste.winfo_height(), ligne)
                    assert bas[1] + bas[3] <= APP.liste.winfo_height() and APP.barre.winfo_ismapped()
            tk.Tk.wm_geometry(APP, f"{largeur}x{depart}")
            vivre(.2)
            if panneau:
                APP._basculer(panneau)
                vivre(.2)


def test_etat_entier_a_la_largeur_minimale():
    largeur, hauteur = APP.winfo_width(), APP.winfo_height()
    tk.Tk.wm_geometry(APP, f"100x{hauteur}")
    for lang in cd.LANGUES:
        APP._choisir_langue(lang)
        for etat in ("ready_start", "ready_many"):
            APP.etat_texte = (etat, {"n": 1000}, fenetre.T["texte"])
            APP._maj_etat()
            vivre(.1)
            for carte in APP.cartes:
                assert carte.winfo_x() >= 0 and carte.winfo_x() + carte.winfo_width() <= APP.winfo_width(), (lang, etat)
            texte = APP.etat._label
            assert texte.winfo_height() >= texte.winfo_reqheight() and texte.winfo_width() >= texte.winfo_reqwidth(), (
                lang, etat)
    tk.Tk.wm_geometry(APP, f"{largeur}x{hauteur}")
    APP._choisir_langue("en")
    vivre(.2)


def test_details_laissent_voir_trois_codes():
    APP._appliquer_preset(fenetre.PRESETS[1])
    APP._basculer("details")
    recolter, APP._recolter = APP._recolter, lambda: None
    for chaos in (True, False):
        APP.var_chaos.set(chaos)
        APP._chaos_change()
        for lang in cd.LANGUES:
            APP._choisir_langue(lang)
            APP.generer()
            vivre(.2)
            assert APP.liste.winfo_ismapped() and APP.liste.winfo_height() >= 3 * APP._ligne, (chaos, lang)
            assert APP.details.winfo_y() + APP.details.winfo_height() <= APP.winfo_height(), (chaos, lang)
            for segments in (APP.choix_effets, APP.segments_theme):
                droite = segments.winfo_rootx() + segments.winfo_width()
                assert droite < APP.details.winfo_rootx() + APP.details.winfo_width(), (chaos, lang)
    APP._recolter = recolter
    APP._choisir_langue("en")
    APP._basculer("details")
    vivre(.2)


def test_billet_entier():
    largeur, depart = APP.winfo_width(), APP.winfo_height()
    APP._appliquer_preset(fenetre.PRESETS[6])
    for lang in ("ar", "ja", "en"):
        APP._choisir_langue(lang)
        for hauteur in (660, 720, 640, depart):
            tk.Tk.wm_geometry(APP, f"{largeur}x{hauteur}")
            APP.generer()
            vivre(.25)
            png = APP.billet.winfo_children()[-1]
            bas = APP.billet.master.winfo_rooty() + APP.billet.master.winfo_height()
            assert png.winfo_viewable() and png.winfo_height() >= png.winfo_reqheight(), (lang, hauteur, png.winfo_height())
            assert png.winfo_rooty() + png.winfo_height() < bas, (lang, hauteur)
            cote = APP.billet_toile.winfo_width()
            modules = len(cd.qr_matrice(APP.codes[0])) + 8
            assert cote == APP.billet_toile.winfo_height() and cote // modules >= 3, (lang, hauteur, cote)


def test_poissons_hors_du_titre():
    aquarium = APP.aquarium
    aquarium.appliquer("complets")
    aquarium.arreter()
    bas = max(APP.toile.bbox("titre")[3], APP.btn_langue.winfo_y() + APP.btn_langue.winfo_height())
    assert bas <= aquarium.haut * aquarium.ch
    haut = aquarium.haut
    for i in range(1500):
        aquarium.rendu(.1)
        cases = {}
        aquarium.haut = 0
        for poisson in aquarium.poissons:
            aquarium._poser(cases, poisson)
        aquarium.haut = haut
        assert min(list(cases) + list(aquarium.avant)) >= haut * aquarium.cols, i
    aquarium.appliquer("aucun")


def test_choix_du_theme():
    global APP
    APP._basculer("details")
    vivre(.2)
    avant = APP
    for nom, theme in (("theme_light", "clair"), ("theme_dark", "sombre"), ("theme_light", "clair")):
        APP.segments_theme._buttons_dict[APP.t(nom)].invoke()
        vivre(.1)
        couleurs = fenetre.THEMES[theme]
        assert APP.theme == theme and APP is avant
        for widget, cle in ((APP, "fond"), (APP.toile, "fond"), (APP.liste, "carte"), (APP.liste_qr, "carte"),
                            (APP.globe, "carte")):
            assert widget.winfo_rgb(tk.Misc.cget(widget, "bg")) == APP.winfo_rgb(couleurs[cle]), (theme, widget)
        assert APP.bouton._text_label.cget("bg") == couleurs["texte"]
        assert APP.toile.itemcget("titre_a", "fill") == couleurs["texte"]
        assert fenetre.lire_config()["theme"] == theme
    systeme = fenetre.theme_du_systeme
    try:
        APP.segments_theme._buttons_dict[APP.t("theme_system")].invoke()
        for theme in ("sombre", "clair"):
            fenetre.theme_du_systeme = lambda theme=theme: theme
            APP._suivre_systeme()
            vivre(.3)
            assert APP.theme == theme and APP.choix_theme == "systeme"
    finally:
        fenetre.theme_du_systeme = systeme
    for choix in ("sombre", "clair"):
        APP._theme_choisi(APP.t({"sombre": "theme_dark", "clair": "theme_light"}[choix]))
        APP.destroy()
        APP = fenetre.App(effets="aucun")
        vivre(.3)
        assert (APP.choix_theme, APP.theme) == (choix, choix)


def test_nom_affiche():
    titre = "".join(APP.toile.itemcget(t, "text") for t in ("titre_a", "titre_b"))
    assert APP.title() == titre == "ShintMikuji"


def test_ancien_registre_repris_ou_explique():
    ancien = registry.ancien_registre()
    os.makedirs(os.path.dirname(ancien))
    with open(ancien, "wb") as f:
        f.write(b"pas une base")
    for lang in cd.LANGUES:
        APP._choisir_langue(lang)
        APP._reprendre_registre()
        vivre(.3)
        if lang != "ar":
            assert cd.texte("err_registry_damaged", lang, chemin=ancien) in APP.toast.cget("text"), lang
        cadre = APP.cadre_toast
        assert cadre.winfo_ismapped() and cadre.winfo_x() >= 0 and cadre.winfo_width() <= APP.winfo_width(), lang
        assert cadre.winfo_y() + cadre.winfo_height() <= APP.winfo_height(), lang
    APP._choisir_langue("en")
    os.remove(ancien)
    base = registry.Registre(ancien)
    with base.base:
        base.ajouter(["EKL-7K3P"], "alnum:EKL-XXXX")
    base.fermer()
    APP._reprendre_registre()
    assert not os.path.exists(ancien)
    with registry.ouvrir_registre(None) as nouveau:
        assert nouveau.deja_donnes(["EKL-7K3P"])
    cd.vider_registre()


def principal():
    global APP, fenetre
    if ctk is None or (sys.platform.startswith("linux") and not os.environ.get("DISPLAY")):
        print("  (pas d'écran ou de customtkinter : fenêtre non vérifiée ici)")
        return
    from shintmikuji.ui import fenetre
    APP = fenetre.App(effets="aucun")
    erreurs = []
    APP.report_callback_exception = lambda exc, val, _tb: erreurs.append(f"{exc.__name__} : {val}")
    APP._choisir_langue("en")
    vivre(.5)
    choix = sys.argv[1:]
    for nom, test in list(globals().items()):
        if nom.startswith("test_") and callable(test) and (not choix or any(c in nom for c in choix)):
            test()
            assert not erreurs, erreurs
            print(f"OK  {nom}", flush=True)
    APP.destroy()


if __name__ == "__main__":
    principal()
    print("TOUS LES TESTS SONT PASSÉS")
