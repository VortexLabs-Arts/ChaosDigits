# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import time
import tkinter as tk

os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import customtkinter as ctk  # noqa: E402

import chaosdigits as cd  # noqa: E402
from chaosdigits.ui import fenetre  # noqa: E402

ZOOM = float(sys.argv[1])


def saisies():
    app = fenetre.App(effets="complets")
    erreurs = []
    fenetre.App.report_callback_exception = lambda _s, exc, val, _tb: erreurs.append(f"{exc.__name__} : {val}")

    def nombre(valeur):
        app.nombre.delete(0, "end")
        app.nombre.insert(0, valeur)
        app._nombre_change()
        app.generer()

    app.update()
    nombre("1000")
    app.update()
    nombre("1")
    fin = time.time() + .5
    while time.time() < fin:
        app.update()
        time.sleep(.005)
    nombre("²")
    app.debut.insert("end", "²")
    app._reglage_change()
    app.debut.delete(1, "end")
    app.var_controle.set(True)
    nombre("10")
    app.verif.insert(0, next(c for c in app.codes if not cd.verify(c, "chiffres")))
    app._verifier()
    app.type.set(app.t("type_digits"))
    app._type_choisi()
    if app.resultat_verif.cget("text") != app.t("invalid"):
        erreurs.append("« vérifier » garde l'ancien résultat")
    lents, aquarium = [], app.aquarium
    aquarium.quand_lent = lambda: lents.append(1)
    aquarium.rendu = lambda _dt: time.sleep(.05)
    for duree, redimensionne, attendu in ((1.3, True, False), (.4, False, False), (1.3, False, True)):
        aquarium.arreter()
        aquarium.actif, aquarium.lents = True, 0
        fin = time.time() + duree
        while time.time() < fin and not lents:
            if aquarium.minuteur_taille:
                app.after_cancel(aquarium.minuteur_taille)
            aquarium.minuteur_taille = app.after(5000, aquarium.mesurer) if redimensionne else None
            aquarium._image()
            aquarium.toile.after_cancel(aquarium.apres)
        if bool(lents) != attendu:
            erreurs.append(f"effets réduits : {bool(lents)} après {duree} s, redimensionne={redimensionne}")
    del aquarium.rendu
    app.effets = "aucun"
    app.aquarium.appliquer("aucun")
    app.geometry("100x640")
    for lang in cd.LANGUES:
        app._choisir_langue(lang)
        app.update()
        carte = app.cartes[0]
        if carte.winfo_x() < 0 or carte.winfo_x() + carte.winfo_width() > app.winfo_width():
            erreurs.append(f"{lang} : contenu coupé à la largeur minimale")
    app.destroy()
    print("Saisies :", erreurs or "OK", flush=True)
    if erreurs:
        sys.exit(1)


def main():
    ctk.set_widget_scaling(ZOOM)
    ctk.set_window_scaling(ZOOM)
    app = fenetre.App(effets="aucun")
    rates = []

    def vivre(duree):
        fin = time.time() + duree
        while time.time() < fin:
            app.update()
            time.sleep(.01)

    def controler(etape, panneau=None):
        vivre(.6)
        dernier = panneau or app.cartes[2]
        ok = (app.winfo_rooty() + app.winfo_height() <= app.winfo_screenheight() - fenetre.BARRE_TACHES
              and app.winfo_width() <= app.winfo_screenwidth()
              and dernier.winfo_y() + dernier.winfo_height() <= app.winfo_height()
              and dernier.winfo_height() >= (panneau.winfo_reqheight() - 1 if panneau else 100))
        print(f"{'OK   ' if ok else 'ÉCHEC'} {app.winfo_screenwidth()}x{app.winfo_screenheight()} à {ZOOM:.0%} : "
              f"{etape}, fenêtre {app.winfo_width()}x{app.winfo_height()}", flush=True)
        if not ok:
            rates.append(etape)

    controler("départ")
    app._basculer("options")
    controler("options", app.options)
    app._basculer("details")
    vivre(.3)
    controler("détails", app.details)
    app.var_chaos.set(True)
    app._chaos_change()
    controler("Mode Chaos", app.details)
    app._basculer("details")
    controler("panneau fermé")
    if not app.cartes[0].winfo_ismapped():
        rates.append("réglages non réaffichés")
    app.destroy()
    if rates:
        sys.exit(f"Hors de l'écran : {rates}")


if __name__ == "__main__":
    try:
        main()
        if ZOOM == 1:
            saisies()
    except tk.TclError as e:
        sys.exit(str(e))
