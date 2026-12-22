# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import time
import tkinter as tk

os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import customtkinter as ctk  # noqa: E402

from chaosdigits.ui import fenetre  # noqa: E402

ZOOM = float(sys.argv[1])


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
    except tk.TclError as e:
        sys.exit(str(e))
