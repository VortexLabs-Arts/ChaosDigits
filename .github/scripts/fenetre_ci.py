# -*- coding: utf-8 -*-
import json
import os
import subprocess
import sys
import time

DEPART = time.perf_counter()
RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)

import fenetre  # noqa: E402

PS = r"""Add-Type -AssemblyName System.Drawing
$b = New-Object System.Drawing.Bitmap {w}, {h}
$g = [System.Drawing.Graphics]::FromImage($b)
$g.CopyFromScreen({x}, {y}, 0, 0, $b.Size)
$b.Save('{chemin}', [System.Drawing.Imaging.ImageFormat]::Png)"""


def main():
    dossier = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "captures")
    os.makedirs(dossier, exist_ok=True)
    app = fenetre.App()
    app.attributes("-topmost", True)
    fenetre.tk.Tk.wm_geometry(app, "+0+0")
    mesures = {}

    def capture(nom):
        app.update()
        x, y, w, h = app.winfo_rootx(), app.winfo_rooty(), app.winfo_width(), app.winfo_height()
        chemin = os.path.join(dossier, nom + ".png")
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

    def etape1():
        mesures["demarrage_s"] = round(time.perf_counter() - DEPART, 3)
        app.after(3000, etape2)

    def etape2():
        capture("fenetre")
        cpu("effets_complets", 5, etape3)

    def etape3():
        app._basculer_details()
        app.after(1200, etape4)

    def etape4():
        capture("details")
        app._basculer_details()
        app.after(400, etape5)

    def etape5():
        app.boutons_presets[1].invoke()
        app.bouton.invoke()
        app.after(600, etape6)

    def etape6():
        capture("code-promo")
        app.aquarium.appliquer("legers")
        cpu("effets_legers", 4, etape7)

    def etape7():
        app.aquarium.appliquer("aucun")
        cpu("effets_aucun", 3, etape8)

    def etape8():
        print("MESURES " + json.dumps(mesures), flush=True)
        with open(os.path.join(dossier, "mesures-fenetre.json"), "w", encoding="utf-8") as f:
            json.dump(mesures, f, indent=2)
        app.destroy()

    app.after_idle(lambda: app.after(1, etape1))
    app.mainloop()


if __name__ == "__main__":
    main()
