# -*- coding: utf-8 -*-
import json
import os
import subprocess
import sys
import time
import traceback

DEPART = time.perf_counter()
RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)

from chaosdigits.ui import fenetre  # noqa: E402

PS = r"""Add-Type -AssemblyName System.Drawing
$b = New-Object System.Drawing.Bitmap {w}, {h}
$g = [System.Drawing.Graphics]::FromImage($b)
$g.CopyFromScreen({x}, {y}, 0, 0, $b.Size)
$b.Save('{chemin}', [System.Drawing.Imaging.ImageFormat]::Png)"""


def main():
    dossier = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "captures")
    os.makedirs(dossier, exist_ok=True)
    app = fenetre.App()
    origine = app.report_callback_exception
    erreurs = []

    def erreur(exc, val, tb):
        traceback.print_exception(exc, val, tb)
        erreurs.append(exc.__name__)
        origine(exc, val, tb)
        app.after(100, suite)
    app.report_callback_exception = erreur
    app.attributes("-topmost", True)
    fenetre.tk.Tk.wm_geometry(app, "+0+0")
    mesures = {"langue_depart": app.lang, "polices": {l: app._famille(l) for l in fenetre.POLICES}}
    systeme = "windows" if sys.platform == "win32" else "linux"

    def capture(nom):
        depart = app.theme
        for theme, suffixe in (("sombre", "-sombre"), ("clair", "")):
            app._appliquer_theme(theme)
            app.update()
            time.sleep(.2)
            photographier(nom + suffixe)
        app._appliquer_theme(depart)

    def photographier(nom):
        app.update()
        x, y, w, h = app.winfo_rootx(), app.winfo_rooty(), app.winfo_width(), app.winfo_height()
        chemin = os.path.join(dossier, f"{nom}-{systeme}.png")
        if sys.platform == "win32":
            commande = ["powershell", "-NoProfile", "-Command", PS.format(w=w, h=h, x=x, y=y, chemin=chemin)]
        else:
            commande = ["import", "-window", "root", "-crop", f"{w}x{h}+{x}+{y}", chemin]
        subprocess.run(commande, check=True, timeout=60)
        print(f"capture {chemin}", flush=True)

    def cpu(nom, duree, suite):
        app.focus_force()
        app._focus = True
        app.aquarium.demarrer()
        debut = (time.perf_counter(), time.process_time(), app.aquarium.images, len(app.aquarium.couts))

        def fin():
            mur, proc, images = (time.perf_counter() - debut[0], time.process_time() - debut[1],
                                 app.aquarium.images - debut[2])
            couts = list(app.aquarium.couts)[-max(1, images):] if images else [0]
            mesures[nom] = {"cpu_pourcent": round(proc / mur * 100, 1), "images_par_s": round(images / mur, 1),
                            "image_moyenne_ms": round(sum(couts) / len(couts), 2), "image_max_ms": round(max(couts), 2)}
            suite()
        app.after(int(duree * 1000), fin)

    etapes = []
    ASYNCHRONE = object()

    def suite():
        if etapes:
            attente, action = etapes.pop(0)
            app.after(attente, lambda: None if action() is ASYNCHRONE else suite())

    def generer(i):
        app.boutons_presets[i].invoke()
        app.bouton.invoke()

    def mesurer_cpu(nom, duree, effets):
        def action():
            app.aquarium.appliquer(effets)
            if app.recolte_en_cours:
                app.after(100, action)
            else:
                app.after(300, lambda: cpu(nom, duree, lambda: app.after(300, suite)))
            return ASYNCHRONE
        return action

    etapes += [
        (3000, mesurer_cpu("effets_complets", 5, "complets")),
        (100, lambda: generer(1)),
        (600, lambda: capture("fenetre-en")),
        (100, mesurer_cpu("effets_legers", 4, "legers")),
        (100, mesurer_cpu("effets_aucun", 3, "aucun")),
        (100, lambda: app.aquarium.appliquer("complets")),
        (200, app._basculer_menu_langue),
        (500, lambda: capture("menu-langue")),
        (100, lambda: app._choisir_langue("fr")),
        (300, lambda: generer(1)),
        (700, lambda: capture("fenetre-fr")),
        (100, lambda: app._choisir_langue("ja")),
        (700, lambda: capture("fenetre-ja")),
        (100, lambda: app._choisir_langue("ar")),
        (700, lambda: capture("fenetre-ar")),
        (100, lambda: app._choisir_langue("hi")),
        (700, lambda: capture("fenetre-hi")),
        (100, lambda: app._choisir_langue("en")),
        (100, lambda: app._basculer("options")),
        (1000, lambda: capture("options")),
        (100, lambda: app._basculer("options")),
        (600, lambda: generer(6)),
        (800, lambda: capture("billet-qr")),
        (100, lambda: app._ouvrir_qr(0)),
        (600, lambda: capture("qr")),
        (100, app._fermer_surcouches),
        (100, lambda: app._basculer("details")),
        (1200, lambda: capture("details")),
        (100, lambda: (app.var_chaos.set(True), app._chaos_change())),
        (3000, lambda: capture("mode-chaos")),
        (100, lambda: (app.var_chaos.set(False), app._chaos_change())),
        (300, lambda: app._basculer("details")),
        (300, lambda: fin()),
    ]

    def fin():
        print("MESURES " + json.dumps(mesures), flush=True)
        with open(os.path.join(dossier, "mesures-fenetre.json"), "w", encoding="utf-8") as f:
            json.dump(mesures, f, indent=2)
        app.destroy()

    def depart():
        mesures["demarrage_s"] = round(time.perf_counter() - DEPART, 3)
        suite()

    app.after_idle(lambda: app.after(1, depart))
    app.mainloop()
    if erreurs:
        sys.exit(f"Erreurs dans la fenêtre : {erreurs}")


if __name__ == "__main__":
    main()
