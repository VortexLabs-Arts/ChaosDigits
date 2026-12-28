# -*- coding: utf-8 -*-
import contextlib
import os
import sys
import time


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
        self.chemin = os.fspath(chemin) if chemin not in (None, True) else registre_par_defaut()
        dossier = os.path.dirname(os.path.abspath(self.chemin))
        os.makedirs(dossier, exist_ok=True)
        self.base = sqlite3.connect(self.chemin, timeout=10)
        self.base.execute("CREATE TABLE IF NOT EXISTS codes (code TEXT PRIMARY KEY, motif TEXT, date TEXT)")
        self.base.execute("CREATE INDEX IF NOT EXISTS codes_motif ON codes (motif)")

    @contextlib.contextmanager
    def reserver(self):
        self.base.execute("BEGIN IMMEDIATE")
        with self.base:
            yield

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
        with self.base:
            self.base.execute("DELETE FROM codes")

    def fermer(self):
        self.base.close()


def vider_registre(chemin=None):
    registre = Registre(chemin)
    try:
        registre.vider()
    finally:
        registre.fermer()
