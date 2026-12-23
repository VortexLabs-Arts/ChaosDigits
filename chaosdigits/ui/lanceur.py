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


def _langue(argv):
    for i, option in enumerate(argv):
        nom, egal, valeur = option.partition("=")
        if nom == "--lang":
            valeur = (valeur if egal else "".join(argv[i + 1:i + 2])).lower()
            if valeur in cd.LANGUES:
                return valeur
    return cd.langue_systeme()


def _parents_windows():
    import ctypes
    from ctypes import wintypes

    class Processus(ctypes.Structure):
        _fields_ = [("taille", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD),
                    ("tas", ctypes.c_size_t), ("module", wintypes.DWORD), ("fils", wintypes.DWORD),
                    ("parent", wintypes.DWORD), ("priorite", wintypes.LONG), ("drapeaux", wintypes.DWORD),
                    ("nom", wintypes.WCHAR * 260)]

    k = ctypes.WinDLL("kernel32")
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Processus)]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    liste, p, parents = k.CreateToolhelp32Snapshot(2, 0), Processus(taille=ctypes.sizeof(Processus)), {}
    suite = k.Process32FirstW(liste, ctypes.byref(p))
    while suite:
        parents[p.pid] = p.parent
        suite = k.Process32NextW(liste, ctypes.byref(p))
    k.CloseHandle(liste)
    pid = os.getpid()
    for _ in range(3):
        pid = parents.get(pid)
        if not pid:
            return
        yield pid


def _ouvrir_terminal():
    import ctypes
    if any(ctypes.windll.kernel32.AttachConsole(pid) for pid in _parents_windows()):
        sys.stdout = open("CONOUT$", "w", encoding="utf-8")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    lang = _langue(argv)
    if "--diagnostic" in argv:
        if sys.platform == "win32" and sys.stdout is None:
            _ouvrir_terminal()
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
