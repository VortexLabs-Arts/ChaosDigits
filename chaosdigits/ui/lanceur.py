# -*- coding: utf-8 -*-
import importlib
import os
import sys

import chaosdigits as cd


def _sans_fenetre(cle, lang):
    if sys.stderr is None:
        return 1
    print("\n".join((cd.texte("launcher_cannot", lang, reason=cd.texte(cle, lang)),
                     cd.texte("launcher_install", lang), cd.texte("launcher_without", lang))), file=sys.stderr)
    return 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    lang = cd.langue_systeme()
    if "--diagnostic" in argv:
        from chaosdigits.chaos import diagnostic
        diagnostic(lang)
        return 0
    if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return _sans_fenetre("reason_no_screen", lang)
    try:
        import tkinter
    except ImportError:
        return _sans_fenetre("reason_no_tk", lang)
    try:
        importlib.import_module("customtkinter")
    except ImportError:
        return _sans_fenetre("reason_no_ctk", lang)
    from .fenetre import App
    from .theme import effets_forces
    try:
        app = App(effets=effets_forces("--no-effects" in argv))
    except tkinter.TclError:
        return _sans_fenetre("reason_refused", lang)
    try:
        app.mainloop()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
