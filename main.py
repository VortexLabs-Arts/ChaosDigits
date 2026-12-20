# -*- coding: utf-8 -*-
import importlib
import os
import sys

import chaosdigits as cd


def _sans_fenetre(raison):
    if sys.stderr is None:
        return 1
    print(f"La fenêtre ChaosDigits ne peut pas s'ouvrir : {raison}.\n"
          "Pour l'avoir : sudo apt install python3-tk  puis  pip install customtkinter\n"
          'Sans fenêtre : python chaosdigits.py --web (dans le navigateur) ou python chaosdigits.py "EKL-XXXX" -n 10',
          file=sys.stderr)
    return 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--diagnostic" in argv:
        cd.diagnostic()
        return 0
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return _sans_fenetre("aucun écran détecté")
    try:
        import tkinter
    except ImportError:
        return _sans_fenetre("tkinter n'est pas installé")
    try:
        importlib.import_module("customtkinter")
    except ImportError:
        return _sans_fenetre("customtkinter n'est pas installé")
    import fenetre
    try:
        app = fenetre.App(effets=cd.effets_forces("--no-effects" in argv))
    except tkinter.TclError:
        return _sans_fenetre("l'écran refuse la connexion")
    try:
        app.mainloop()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
