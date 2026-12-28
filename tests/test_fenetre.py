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
import chaosdigits as cd  # noqa: E402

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


def principal():
    global APP, fenetre
    if ctk is None or (sys.platform.startswith("linux") and not os.environ.get("DISPLAY")):
        print("  (pas d'écran ou de customtkinter : fenêtre non vérifiée ici)")
        return
    from chaosdigits.ui import fenetre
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
