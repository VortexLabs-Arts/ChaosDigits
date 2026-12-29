# -*- coding: utf-8 -*-
import contextlib
import os
import sys
import time

from .i18n import texte

NOM, ANCIEN_NOM = "ShintMikuji", "ChaosDigits"
ATTENTE = 10


def dossier_donnees(nom=NOM):
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, nom)
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/" + nom)
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, nom.lower())


def registre_par_defaut():
    return os.path.join(dossier_donnees(), "registre.db")


def ancien_registre():
    return os.path.join(dossier_donnees(ANCIEN_NOM), "registre.db")


def meme_fichier(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


class Registre:

    def __init__(self, chemin=None):
        import sqlite3
        prive = chemin in (None, True) and os.name == "posix"
        self.chemin = os.fspath(chemin) if chemin not in (None, True) else registre_par_defaut()
        dossier = os.path.dirname(os.path.abspath(self.chemin))
        os.makedirs(dossier, exist_ok=True)
        if prive:
            os.chmod(dossier, 0o700)
            # O_EXCL: closing a second handle on an existing registry would drop the locks SQLite holds on it.
            with contextlib.suppress(FileExistsError):
                os.close(os.open(self.chemin, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600))
            os.chmod(self.chemin, 0o600)
        self.base = sqlite3.connect(self.chemin, timeout=ATTENTE)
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

    def __init__(self, message, chemin):
        super().__init__(message)
        self.chemin = chemin


def _erreur(e, chemin, lang, cle_abime="err_registry_damaged"):
    import sqlite3
    if type(e) is sqlite3.DatabaseError:
        return RegistreAbime(texte(cle_abime, lang, chemin=chemin), chemin)
    occupe = "locked" in str(e) or getattr(e, "winerror", None) == 32
    return ValueError(texte("err_registry_busy" if occupe else "err_registry", lang, chemin=chemin, erreur=e))


@contextlib.contextmanager
def _erreurs_de(chemin, lang):
    import sqlite3
    try:
        yield
    except (sqlite3.Error, OSError) as e:
        raise _erreur(e, chemin, lang) from None


def _present(chemin):
    try:
        os.lstat(chemin)
    except (FileNotFoundError, NotADirectoryError):
        return False
    return True


def retirer(chemin):
    """Remove a file taken over from the old folder, then the folder itself once it is empty."""
    with contextlib.suppress(FileNotFoundError):
        os.remove(chemin)
    with contextlib.suppress(OSError):
        os.rmdir(os.path.dirname(chemin))


def _ouvrir_ancien(chemin):
    import sqlite3
    from urllib.parse import quote
    chemin = os.path.abspath(chemin).replace(os.sep, "/")
    return sqlite3.connect("file://" + "/" * (not chemin.startswith("/")) + quote(chemin) + "?mode=rw", uri=True,
                           timeout=ATTENTE, isolation_level=None)


def _lots(base):
    curseur = base.execute("SELECT code, motif, date FROM codes")
    while True:
        lot = curseur.fetchmany(5000)
        if not lot:
            return
        yield lot


def _verifier_ancien(base):
    import sqlite3
    sain = base.execute("PRAGMA integrity_check(1)").fetchone()[0] == "ok"
    colonnes = {c[1] for c in base.execute("PRAGMA table_info(codes)")}
    if not sain or not {"code", "motif", "date"} <= colonnes:
        raise sqlite3.DatabaseError


def _copier_ancien(base, registre, lang):
    import sqlite3
    _verifier_ancien(base)
    for lot in _lots(base):
        with _erreurs_de(registre.chemin, lang):
            registre.base.executemany("INSERT OR IGNORE INTO codes VALUES (?, ?, ?)", lot)
    with _erreurs_de(registre.chemin, lang):
        registre.base.commit()
    for lot in _lots(base):
        voulus = [ligne[0] for ligne in lot]
        with _erreurs_de(registre.chemin, lang):
            connus = registre.deja_donnes(voulus)
        if not connus.issuperset(voulus):
            raise sqlite3.DatabaseError


def _reprendre(registre, lang):
    """Move the codes given under the old name into the registry, whose write lock is held.

    The old file stays locked until its codes are saved and read back, and is only removed then: an interruption
    leaves it in place, and the next call starts again.
    """
    import sqlite3
    ancien, fin = ancien_registre(), time.monotonic() + ATTENTE
    with _erreurs_de(ancien, lang):
        while _present(ancien):
            base = None
            try:
                base = _ouvrir_ancien(ancien)
                base.execute("BEGIN EXCLUSIVE")
                if _present(ancien):
                    _copier_ancien(base, registre, lang)
                    if os.name == "nt":
                        base.close()  # Windows never removes a file that a program has open, this one included.
                    retirer(ancien)
            except (sqlite3.OperationalError, PermissionError) as e:
                # When the old file has just gone, another start has finished the same move.
                if _present(ancien) and (getattr(e, "winerror", None) != 32 or time.monotonic() > fin):
                    raise
                time.sleep(.1)
            finally:
                if base is not None:
                    base.close()
            with _erreurs_de(registre.chemin, lang):
                registre.base.commit()
                registre.base.execute("BEGIN IMMEDIATE")


def reprendre_ancien_registre(lang=None):
    """Bring the registry of the old name into the current one. Nothing happens when there is none."""
    with _erreurs_de(ancien_registre(), lang):
        present = _present(ancien_registre())
    if present:
        with ouvrir_registre(None, lang):
            pass


@contextlib.contextmanager
def ouvrir_registre(chemin, lang=None):
    import sqlite3
    registre, defaut = None, chemin in (None, True)
    try:
        defaut = defaut or any(meme_fichier(chemin, r) for r in (registre_par_defaut(), ancien_registre()))
        registre = Registre(None if defaut else chemin)
        registre.base.execute("BEGIN IMMEDIATE")
        if defaut:
            _reprendre(registre, lang)
        with registre.base:
            yield registre
    except (sqlite3.Error, OSError, TypeError, ValueError) as e:
        if registre is not None and isinstance(e, (TypeError, ValueError)):
            raise
        if defaut:
            raise _erreur(e, registre_par_defaut(), lang) from None
        raise _erreur(e, chemin, lang, "err_registry_file") from None
    finally:
        if registre is not None:
            registre.fermer()


def _mettre_de_cote(abime, lang):
    garde = nom = abime + time.strftime(".damaged-%Y%m%d-%H%M%S")
    numero = 1
    while os.path.exists(garde):
        numero += 1
        garde = f"{nom}-{numero}"
    with _erreurs_de(abime, lang):
        for suffixe in ("-journal", "-wal", "-shm", ""):
            if os.path.exists(abime + suffixe):
                os.replace(abime + suffixe, garde + suffixe)


def vider_registre(chemin=None, lang=None):
    """Forget every code of the registry. A damaged file is kept next to the new one, under another name."""
    while True:
        try:
            with ouvrir_registre(chemin, lang) as registre:
                abime = registre.chemin
                if registre.base.execute("PRAGMA quick_check(1)").fetchone()[0] == "ok":
                    registre.vider()
                    return
        except RegistreAbime as e:
            abime = os.fspath(e.chemin)
        _mettre_de_cote(abime, lang)
