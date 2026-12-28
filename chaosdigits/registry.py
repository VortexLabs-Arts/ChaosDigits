# -*- coding: utf-8 -*-
import contextlib
import os
import sys
import time

from .i18n import texte


def dossier_donnees():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ChaosDigits")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/ChaosDigits")
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "chaosdigits")


def registre_par_defaut():
    return os.path.join(dossier_donnees(), "registre.db")


class Registre:

    def __init__(self, chemin=None):
        import sqlite3
        prive = chemin in (None, True) and os.name == "posix"
        self.chemin = os.fspath(chemin) if chemin not in (None, True) else registre_par_defaut()
        dossier = os.path.dirname(os.path.abspath(self.chemin))
        os.makedirs(dossier, exist_ok=True)
        if prive:
            os.chmod(dossier, 0o700)
            os.close(os.open(self.chemin, os.O_CREAT | os.O_RDWR, 0o600))
            os.chmod(self.chemin, 0o600)
        self.base = sqlite3.connect(self.chemin, timeout=10)
        try:
            self.base.execute("CREATE TABLE IF NOT EXISTS codes (code TEXT PRIMARY KEY, motif TEXT, date TEXT)")
            self.base.execute("CREATE INDEX IF NOT EXISTS codes_motif ON codes (motif)")
        except sqlite3.Error:
            self.base.close()
            raise

    def compter(self, motif=None):
        if motif is None:
            return self.base.execute("SELECT COUNT(*) FROM codes").fetchone()[0]
        return self.base.execute("SELECT COUNT(*) FROM codes WHERE motif = ?", (motif,)).fetchone()[0]

    def deja_donnes(self, liste):
        trouves = set()
        for i in range(0, len(liste), 500):
            lot = liste[i:i + 500]
            requete = "SELECT code FROM codes WHERE code IN (%s)" % ",".join("?" * len(lot))
            trouves.update(r[0] for r in self.base.execute(requete, lot))
        return trouves

    def ajouter(self, liste, motif):
        date = time.strftime("%Y-%m-%d %H:%M:%S")
        self.base.executemany("INSERT INTO codes VALUES (?, ?, ?)", [(c, motif, date) for c in liste])

    def vider(self):
        self.base.execute("DELETE FROM codes")

    def fermer(self):
        self.base.close()


class RegistreAbime(ValueError):
    pass


@contextlib.contextmanager
def ouvrir_registre(chemin, lang=None):
    import sqlite3
    registre = None
    try:
        registre = Registre(chemin)
        registre.base.execute("BEGIN IMMEDIATE")
        with registre.base:
            yield registre
    except (sqlite3.Error, OSError, TypeError, ValueError) as e:
        if registre is not None and isinstance(e, (TypeError, ValueError)):
            raise
        defaut = chemin in (None, True)
        chemin = registre_par_defaut() if defaut else chemin
        if type(e) is sqlite3.DatabaseError:
            cle = "err_registry_damaged" if defaut else "err_registry_file"
            raise RegistreAbime(texte(cle, lang, chemin=chemin)) from None
        cle = "err_registry_busy" if "locked" in str(e) else "err_registry"
        raise ValueError(texte(cle, lang, chemin=chemin, erreur=e)) from None
    finally:
        if registre is not None:
            registre.fermer()


def vider_registre(chemin=None, lang=None):
    """Forget every code of the registry. A damaged file is kept next to the new one, under another name."""
    try:
        with ouvrir_registre(chemin, lang) as registre:
            sain = registre.base.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok"
            if sain:
                registre.vider()
    except RegistreAbime:
        sain = False
    if not sain:
        abime = os.fspath(chemin) if chemin not in (None, True) else registre_par_defaut()
        garde = nom = abime + time.strftime(".damaged-%Y%m%d-%H%M%S")
        numero = 1
        while os.path.exists(garde):
            numero += 1
            garde = f"{nom}-{numero}"
        try:
            for suffixe in ("-journal", "-wal", "-shm", ""):
                if os.path.exists(abime + suffixe):
                    os.replace(abime + suffixe, garde + suffixe)
        except OSError as e:
            raise ValueError(texte("err_registry", lang, chemin=abime, erreur=e)) from None
        with ouvrir_registre(chemin, lang):
            pass
