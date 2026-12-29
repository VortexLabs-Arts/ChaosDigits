# -*- coding: utf-8 -*-
import ctypes
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import tkinter as tk
import zipfile
from ctypes import wintypes

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)

import zxingcpp  # noqa: E402
from PIL import Image, ImageGrab  # noqa: E402

import shintmikuji as cd  # noqa: E402
from shintmikuji.ui import fenetre  # noqa: E402

EXE = os.path.abspath(sys.argv[1])
DOSSIER = os.path.abspath(sys.argv[2])
APPDATA = tempfile.mkdtemp(prefix="exe-")
A = "[2-9A-HJ-NP-Z]"
FORMES = [r"\d{16}", f"PROMO-{A}{{5}}", "-".join([f"{A}{{5}}"] * 4), r"\d{6}", f"{A}{{12}}", r"[a-z]+-[a-z]+-\d{4}",
          f"TICKET-{A}{{5}}-{A}{{5}}"]
u32 = ctypes.windll.user32
u32.FindWindowW.restype = wintypes.HWND
u32.GetForegroundWindow.restype = wintypes.HWND
u32.OpenClipboard.argtypes = [wintypes.HWND]
u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
u32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
u32.SetForegroundWindow.argtypes = [wintypes.HWND]
u32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
VK = {"ctrl": 0x11, "entree": 0x0D, "bas": 0x28, "echap": 0x1B, "a": 0x41, "v": 0x56}
bilan = []


def note(nom, ok, detail=""):
    bilan.append((nom, bool(ok), str(detail)))
    print(f"{'OK   ' if ok else 'ÉCHEC'} {nom} {detail}", flush=True)


def attendre(condition, duree=10.0):
    fin = time.time() + duree
    while time.time() < fin:
        valeur = condition()
        if valeur:
            return valeur
        time.sleep(.1)
    return condition()


def classe(h):
    nom = ctypes.create_unicode_buffer(200)
    u32.GetClassNameW(wintypes.HWND(h), nom, 200)
    return nom.value


def fenetre_exe():
    trouve = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def voir(h, _l):
        texte = ctypes.create_unicode_buffer(200)
        u32.GetWindowTextW(wintypes.HWND(h), texte, 200)
        proc = wintypes.DWORD()
        u32.GetWindowThreadProcessId(wintypes.HWND(h), ctypes.byref(proc))
        if (texte.value == "ShintMikuji" and classe(h) == "TkTopLevel" and proc.value != os.getpid()
                and u32.IsWindowVisible(wintypes.HWND(h))):
            trouve.append(h)
        return True
    u32.EnumWindows(voir, 0)
    return trouve[0] if trouve else None


def touche(*noms):
    for n in noms:
        u32.keybd_event(VK[n], 0, 0, 0)
    for n in reversed(noms):
        u32.keybd_event(VK[n], 0, 2, 0)
    time.sleep(.15)


def presse_papiers(texte=None):
    ecrire = "" if texte is None else f"Set-Clipboard -Value '{texte}';"
    for _ in range(5):
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                            + ecrire + "Get-Clipboard -Raw"], capture_output=True, encoding="utf-8", timeout=60)
        lu = r.stdout.strip().replace("\r\n", "\n")
        if lu and texte in (None, lu):
            break
        print(f"presse-papiers occupé, nouvel essai {r.stderr.strip()[:200]}", flush=True)
        time.sleep(.3)
    return lu


class Pilote:

    def __init__(self):
        os.environ["APPDATA"] = tempfile.mkdtemp(prefix="miroir-")
        self.miroir = fenetre.App(effets="aucun")
        fenetre.tk.Tk.wm_geometry(self.miroir, "+-5000+0")
        self.vivre(.8)
        self.proc = self.h = None

    def vivre(self, duree=.3):
        fin = time.time() + duree
        while time.time() < fin:
            self.miroir.update()
            time.sleep(.01)

    def lancer(self):
        debut = time.time()
        self.proc = subprocess.Popen([EXE], env=dict(os.environ, APPDATA=APPDATA))
        self.h = attendre(fenetre_exe, 60)
        duree = time.time() - debut
        if self.h:
            u32.SetWindowPos(self.h, wintypes.HWND(-1), 0, 0, 0, 0, 1)
            u32.SetForegroundWindow(self.h)
            self.vivre(2)
        return duree

    def fermer(self):
        u32.PostMessageW(self.h, 0x10, 0, 0)
        try:
            return self.proc.wait(15)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], capture_output=True)
            return "bloqué"

    def origine(self):
        p = wintypes.POINT(0, 0)
        u32.ClientToScreen(self.h, ctypes.byref(p))
        return p.x, p.y

    def taille(self):
        r = wintypes.RECT()
        u32.GetClientRect(self.h, ctypes.byref(r))
        return r.right, r.bottom

    def etat(self):
        h = wintypes.HWND(self.h)
        return {"taille": self.taille(), "processus": self.proc.poll(), "existe": u32.IsWindow(h),
                "visible": u32.IsWindowVisible(h), "réduite": u32.IsIconic(h),
                "même fenêtre": fenetre_exe() == self.h}

    def clic(self, widget, dx=None, dy=None):
        self.miroir.update()
        x0, y0 = self.origine()
        x = x0 + widget.winfo_rootx() - self.miroir.winfo_rootx() + (widget.winfo_width() // 2 if dx is None else dx)
        y = y0 + widget.winfo_rooty() - self.miroir.winfo_rooty() + (widget.winfo_height() // 2 if dy is None else dy)
        u32.SetCursorPos(x, y)
        time.sleep(.12)
        u32.mouse_event(2, 0, 0, 0, 0)
        time.sleep(.05)
        u32.mouse_event(4, 0, 0, 0, 0)
        self.vivre(.25)

    def image(self):
        (x, y), (l, h) = self.origine(), self.taille()
        return ImageGrab.grab((x, y, x + l, y + h))

    def couleur_dans(self, widget, couleur):
        x, y = widget.winfo_rootx() - self.miroir.winfo_rootx(), widget.winfo_rooty() - self.miroir.winfo_rooty()
        zone = self.image().crop((x, y, x + widget.winfo_width(), y + widget.winfo_height())).convert("RGB")
        voulu = tuple(int(couleur[i:i + 2], 16) for i in (1, 3, 5))
        proches = [p for p in zone.getdata() if max(abs(a - b) for a, b in zip(p, voulu)) < 25]
        return len(proches) > 10

    def capture(self, nom):
        self.image().save(os.path.join(DOSSIER, nom + ".png"))

    def ecrire(self, texte):
        presse_papiers(texte)
        touche("ctrl", "a")
        touche("ctrl", "v")
        self.vivre(.3)

    def generer(self):
        self.clic(self.miroir.bouton)
        self.miroir.generer()
        self.vivre(.5)

    def tout_copier(self):
        presse_papiers("vide")
        self.clic(self.copier_tout())
        return presse_papiers().split("\n")

    def copier_tout(self):
        return next(w for w, c, _s in self.miroir.textes if c == "copy_all")

    def preset(self, i):
        self.clic(self.miroir.boutons_presets[i])
        self.miroir.boutons_presets[i].invoke()
        self.vivre(.3)

    def langue(self, lang):
        m = self.miroir
        self.clic(m.btn_langue)
        m._basculer_menu_langue()
        self.vivre(.3)
        self.clic(m.items_langue[lang])
        m._choisir_langue(lang)
        self.vivre(.8)

    def panneau(self, nom):
        m = self.miroir
        self.clic(m.btn_options if nom == "options" else m.btn_details)
        m._basculer(nom)
        self.vivre(1)

    def fichier(self, chemin):
        if not attendre(lambda: classe(u32.GetForegroundWindow()) == "#32770", 15):
            print(f"pas de fenêtre d'enregistrement : {classe(u32.GetForegroundWindow())}", flush=True)
            return False
        self.vivre(2)
        self.ecrire(chemin)
        touche("entree")
        self.vivre(1)
        return attendre(lambda: os.path.isfile(chemin) and os.path.getsize(chemin) > 0, 8)


def qr_dans(image):
    grand = image.resize((image.width * 2, image.height * 2), Image.NEAREST)
    return [r.text for r in zxingcpp.read_barcodes(grand)]


def config():
    try:
        with open(os.path.join(APPDATA, "ShintMikuji", "config.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def registre():
    chemin = os.path.join(APPDATA, "ShintMikuji", "registre.db")
    if not os.path.isfile(chemin):
        return None
    base = sqlite3.connect(chemin, timeout=5)
    try:
        return {r[0] for r in base.execute("SELECT code FROM codes")}
    finally:
        base.close()


def widget_de(p, cle):
    return next(w for w, c, _s in p.miroir.textes if c == cle)


def tester_fenetre(p):
    m = p.miroir
    duree = p.lancer()
    note("la fenêtre s'ouvre", p.h, f"{duree:.1f} s")
    if not p.h:
        return
    note("même taille que la fenêtre des sources", p.taille() == (m.winfo_width(), m.winfo_height()), p.etat())
    p.capture("01-depart")
    p.generer()
    premiers = p.tout_copier()
    note("générer puis tout copier", len(set(premiers)) == 10 and all(re.fullmatch(FORMES[1], c) for c in premiers),
         premiers[:2])
    p.generer()
    note("générer encore donne d'autres codes", not set(premiers) & set(p.tout_copier()))
    for i, forme in enumerate(FORMES):
        p.preset(i)
        p.generer()
        lus = p.tout_copier()
        note(f"modèle {fenetre.PRESETS[i][0]}", len(set(lus)) == 10 and all(re.fullmatch(forme, c) for c in lus),
             lus[0])
    note("QR du billet lisible à l'écran", qr_dans(p.image()) == [lus[0]], qr_dans(p.image()))
    p.capture("02-billet")

    p.preset(1)
    p.generer()
    lus = p.tout_copier()
    ligne = m.liste.bbox(2)
    p.clic(m.liste, 40, ligne[1] + ligne[3] // 2)
    note("clic sur un code = copié", presse_papiers() == lus[2], lus[2])
    ligne = m.liste_qr.bbox(1)
    p.clic(m.liste_qr, None, ligne[1] + ligne[3] // 2)
    m._ouvrir_qr(1)
    p.vivre(.5)
    note("fenêtre QR lisible à l'écran", qr_dans(p.image()) == [lus[1]], qr_dans(p.image()))
    p.capture("03-qr")
    png = os.path.join(APPDATA, "code.png")
    bouton = [w for w, c, _s in m.textes if c == "save_png"][-1]
    p.clic(bouton)
    note("enregistrer le QR en PNG", p.fichier(png) and qr_dans(Image.open(png)) == [lus[1]])
    touche("echap")
    m._fermer_surcouches()
    p.vivre(.4)
    for n, ext in enumerate(("txt", "xlsx", "csv", "zip"), 1):
        chemin = os.path.join(APPDATA, "codes." + ext)
        p.clic(m.btn_enregistrer)
        for _ in range(n):
            touche("bas")
        touche("entree")
        ok = p.fichier(chemin)
        if ok and ext == "zip":
            with zipfile.ZipFile(chemin) as z:
                ok = len(z.namelist()) == 10 and z.testzip() is None
        elif ok and ext == "xlsx":
            with zipfile.ZipFile(chemin) as z:
                contenu = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
            ok = all(f">{c}</t>" in contenu for c in lus)
        elif ok:
            with open(chemin, encoding="utf-8-sig") as f:
                contenu = f.read()
            ok = all(c in contenu for c in lus)
        note(f"enregistrer en {ext.upper()}", ok)

    p.clic(m.nombre)
    p.ecrire("1000")
    m.nombre.delete(0, "end")
    m.nombre.insert(0, "1000")
    p.generer()
    note("1000 codes différents", len(set(p.tout_copier())) == 1000)
    p.clic(m.nombre)
    p.ecrire("0")
    p.clic(m.bouton)
    p.vivre(.4)
    p.capture("04-nombre-refuse")
    p.clic(m.nombre)
    p.ecrire("10")
    m.nombre.delete(0, "end")
    m.nombre.insert(0, "10")

    p.panneau("options")
    p.clic(widget_de(p, "opt_check"), 12)
    m.var_controle.set(True)
    m._reglage_change()
    p.generer()
    lus = p.tout_copier()
    note("caractère de contrôle", all(cd.verify(c) for c in lus), lus[0])
    p.vivre(2)
    faux = lus[0][:-1] + ("A" if lus[0][-1] != "A" else "B")
    for code, couleur, nom in ((faux, "erreur", "refusé"), (lus[0], "succes", "accepté")):
        p.clic(m.verif)
        p.ecrire(code)
        note(f"vérifier un code : {nom}", attendre(lambda: p.couleur_dans(m.resultat_verif, fenetre.THEMES[m.theme][couleur]), 3),
             code)
    p.capture("05-options")
    zone = [w - o for w, o in zip((m.verif.winfo_rootx(), m.verif.winfo_rooty()), (m.winfo_rootx(), m.winfo_rooty()))]
    note("champ « vérifier » dans la fenêtre", zone[1] + m.verif.winfo_height() <= p.taille()[1], zone)
    p.clic(widget_de(p, "opt_check"), 12)
    m.var_controle.set(False)
    note("registre absent tant que la case est décochée", registre() is None)
    p.clic(widget_de(p, "opt_unique"), 12)
    m.var_unique.set(True)
    lots = []
    for _ in range(2):
        p.generer()
        lots += p.tout_copier()
    note("ne jamais répéter un code : codes retenus", len(set(lots)) == 20 and registre() == set(lots), lots[:2])
    p.clic(widget_de(p, "clear_registry"))
    p.vivre(.7)
    touche("entree")
    note("ne jamais répéter un code : liste vidée", attendre(lambda: registre() == set(), 3), registre())
    p.clic(widget_de(p, "opt_unique"), 12)
    m.var_unique.set(False)
    p.generer()
    note("case décochée : codes non retenus", len(p.tout_copier()) == 10 and registre() == set(), registre())
    p.panneau("options")

    for lang in list(cd.LANGUES)[1:] + ["en"]:
        p.langue(lang)
        p.generer()
        lus = p.tout_copier()
        note(f"langue {lang}", config().get("langue") == lang and all(re.fullmatch(FORMES[1], c) for c in lus),
             lus[0])
        p.capture("06-langue-" + lang)

    p.panneau("details")
    p.capture("07-details")
    p.clic(widget_de(p, "chaos_mode"), 12)
    m.var_chaos.set(True)
    m._chaos_change()
    p.vivre(9)
    p.capture("08-chaos")
    bas = m.zone_chaos.winfo_rooty() - m.winfo_rooty() + m.zone_chaos.winfo_height()
    note("liste des capteurs dans la fenêtre", bas <= p.taille()[1], bas)
    note("Mode Chaos coché et enregistré", config().get("chaos") is True, config())
    p.generer()
    lus = p.tout_copier()
    note("codes en Mode Chaos", len(set(lus)) == 10 and all(re.fullmatch(FORMES[1], c) for c in lus), lus[0])
    p.vivre(4)
    p.capture("09-chaos-codes")
    p.panneau("details")
    p.langue("fr")
    p.tout_copier()
    note("fermeture propre", p.fermer() == 0)
    note("les codes copiés restent collables après la fermeture", presse_papiers().split("\n") == lus)
    p.lancer()
    p.capture("10-relance-fr-chaos")
    note("réglages gardés au redémarrage", p.h and config() == {"langue": "fr", "chaos": True}, config())
    if p.h:
        note("deuxième fermeture propre", p.fermer() == 0)


def tester_diagnostic():
    env = dict(os.environ, APPDATA=APPDATA, SHINTMIKUJI_LANG="en")
    r = subprocess.run([EXE, "--diagnostic"], capture_output=True, timeout=120, env=env)
    sortie = r.stdout.decode("utf-8", "replace")
    print(sortie, r.stderr.decode("utf-8", "replace"))
    note("--diagnostic redirigé", r.returncode == 0 and "HMAC-DRBG" in sortie, f"{len(sortie)} caractères")
    r = subprocess.run([EXE, "--diagnostic", "--lang", "ja"], capture_output=True, timeout=120, env=env)
    sortie = r.stdout.decode("utf-8", "replace")
    note("--diagnostic --lang ja", cd.texte("diag_mix", "ja") in sortie and "回測定" in sortie, f"{len(sortie)} caractères")
    lecteur = os.path.join(APPDATA, "console.py")
    resultat = os.path.join(APPDATA, "console.txt")
    with open(lecteur, "w", encoding="utf-8") as f:
        f.write(f"""import ctypes, subprocess
from ctypes import wintypes
k = ctypes.windll.kernel32
k.CreateFileW.restype = wintypes.HANDLE
con = wintypes.HANDLE(k.CreateFileW("CONOUT$", 0xC0000000, 3, None, 3, 0, None))
k.SetConsoleScreenBufferSize(con, wintypes._COORD(160, 300))
code = subprocess.run('cmd /c start /wait "" /b "' + {EXE!r} + '" --diagnostic').returncode
texte = ctypes.create_unicode_buffer(160 * 300 + 1)
lus = wintypes.DWORD()
k.ReadConsoleOutputCharacterW(con, texte, 160 * 300, wintypes._COORD(0, 0), ctypes.byref(lus))
open(r"{resultat}", "w", encoding="utf-8").write(str(code) + "\\n" + texte.value)
""")
    proc = subprocess.Popen([sys.executable, lecteur], creationflags=subprocess.CREATE_NEW_CONSOLE, env=env)
    vu = ""
    try:
        proc.wait(40)
        with open(resultat, encoding="utf-8") as f:
            vu = f.read()
    except subprocess.TimeoutExpired:
        ImageGrab.grab().save(os.path.join(DOSSIER, "00-diagnostic-bloque.png"))
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    note("--diagnostic affiché dans un terminal", "HMAC-DRBG" in vu, " ".join(vu.split())[:120])


def tester_ouvertures(p):
    for i in range(10):
        duree = p.lancer()
        note(f"ouverture {i + 1}", p.h and p.taille() == (p.miroir.winfo_width(), p.miroir.winfo_height()),
             f"{duree:.1f} s {p.etat() if p.h else ''}")
        note(f"fermeture {i + 1}", p.fermer() == 0)


def main():
    os.makedirs(DOSSIER, exist_ok=True)
    tester_diagnostic()
    p = Pilote()
    try:
        tester_ouvertures(p)
        tester_fenetre(p)
    except (tk.TclError, IndexError, TypeError, OSError) as e:
        note("scénario complet", False, repr(e))
        ImageGrab.grab().save(os.path.join(DOSSIER, "99-erreur.png"))
        raise
    finally:
        if p.proc and p.proc.poll() is None:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.proc.pid)], capture_output=True)
        rates = [b for b in bilan if not b[1]]
        print(f"BILAN : {len(bilan) - len(rates)} réussis, {len(rates)} échoués")
        for nom, _ok, detail in rates:
            print(f"  ÉCHEC {nom} {detail}")
    if rates:
        sys.exit(1)


if __name__ == "__main__":
    main()
