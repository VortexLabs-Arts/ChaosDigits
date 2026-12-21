# -*- coding: utf-8 -*-
import json
import math
import os
import queue
import random
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from collections import deque
from tkinter import filedialog, messagebox

import customtkinter as ctk

import chaosdigits as cd

T = cd.THEME
PRESETS = cd.PRESETS
TYPES = (("type_digits", "chiffres"), ("type_letters", "lettres"), ("type_alnum", "alnum"))
EFFETS = (("eff_full", "complets"), ("eff_light", "legers"), ("eff_none", "aucun"))
MAX_CODES = cd.MAX_CODES_INTERFACE
MONO = {"win32": "Consolas", "darwin": "Menlo"}.get(sys.platform, "DejaVu Sans Mono")
CASCADE = ["#24324F", "#3E5273", "#7D90AE", "#B8C6DA", T["texte"]]
GRIS_EXEMPLE = "#7D8DA6"
POLICES = {
    "ja": ("Yu Gothic UI", "Meiryo UI", "Meiryo", "MS UI Gothic", "Noto Sans CJK JP", "Noto Sans JP", "IPAGothic",
           "IPAexGothic", "TakaoGothic", "VL Gothic", "Hiragino Sans", "Droid Sans Fallback"),
    "zh": ("Microsoft YaHei UI", "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "Noto Sans SC",
           "WenQuanYi Micro Hei", "WenQuanYi Zen Hei", "Source Han Sans SC", "PingFang SC", "Droid Sans Fallback"),
    "ko": ("Malgun Gothic", "Noto Sans CJK KR", "Noto Sans KR", "NanumGothic", "UnDotum", "Apple SD Gothic Neo",
           "Baekmuk Gulim"),
    "hi": ("Nirmala UI", "Mangal", "Noto Sans Devanagari", "Lohit Devanagari", "Lohit Hindi", "Gargi",
           "Kohinoor Devanagari", "Devanagari Sangam MN"),
    "ar": ("Segoe UI", "Tahoma", "Noto Sans Arabic", "Noto Naskh Arabic", "DejaVu Sans", "Geeza Pro", "Arial"),
}
FORMES_ARABES = {
    0x621: (0xFE80,), 0x622: (0xFE81, 0xFE82), 0x623: (0xFE83, 0xFE84), 0x624: (0xFE85, 0xFE86),
    0x625: (0xFE87, 0xFE88), 0x626: (0xFE89, 0xFE8A, 0xFE8B, 0xFE8C), 0x627: (0xFE8D, 0xFE8E),
    0x628: (0xFE8F, 0xFE90, 0xFE91, 0xFE92), 0x629: (0xFE93, 0xFE94), 0x62A: (0xFE95, 0xFE96, 0xFE97, 0xFE98),
    0x62B: (0xFE99, 0xFE9A, 0xFE9B, 0xFE9C), 0x62C: (0xFE9D, 0xFE9E, 0xFE9F, 0xFEA0),
    0x62D: (0xFEA1, 0xFEA2, 0xFEA3, 0xFEA4), 0x62E: (0xFEA5, 0xFEA6, 0xFEA7, 0xFEA8), 0x62F: (0xFEA9, 0xFEAA),
    0x630: (0xFEAB, 0xFEAC), 0x631: (0xFEAD, 0xFEAE), 0x632: (0xFEAF, 0xFEB0),
    0x633: (0xFEB1, 0xFEB2, 0xFEB3, 0xFEB4), 0x634: (0xFEB5, 0xFEB6, 0xFEB7, 0xFEB8),
    0x635: (0xFEB9, 0xFEBA, 0xFEBB, 0xFEBC), 0x636: (0xFEBD, 0xFEBE, 0xFEBF, 0xFEC0),
    0x637: (0xFEC1, 0xFEC2, 0xFEC3, 0xFEC4), 0x638: (0xFEC5, 0xFEC6, 0xFEC7, 0xFEC8),
    0x639: (0xFEC9, 0xFECA, 0xFECB, 0xFECC), 0x63A: (0xFECD, 0xFECE, 0xFECF, 0xFED0),
    0x641: (0xFED1, 0xFED2, 0xFED3, 0xFED4), 0x642: (0xFED5, 0xFED6, 0xFED7, 0xFED8),
    0x643: (0xFED9, 0xFEDA, 0xFEDB, 0xFEDC), 0x644: (0xFEDD, 0xFEDE, 0xFEDF, 0xFEE0),
    0x645: (0xFEE1, 0xFEE2, 0xFEE3, 0xFEE4), 0x646: (0xFEE5, 0xFEE6, 0xFEE7, 0xFEE8),
    0x647: (0xFEE9, 0xFEEA, 0xFEEB, 0xFEEC), 0x648: (0xFEED, 0xFEEE), 0x649: (0xFEEF, 0xFEF0),
    0x64A: (0xFEF1, 0xFEF2, 0xFEF3, 0xFEF4),
}
LAM_ALEF = {0x622: (0xFEF5, 0xFEF6), 0x623: (0xFEF7, 0xFEF8), 0x625: (0xFEF9, 0xFEFA), 0x627: (0xFEFB, 0xFEFC)}
MIROIRS = str.maketrans("()[]{}<>«»", ")(][}{><»«")


def _sens(c):
    o = ord(c)
    if 0x590 <= o <= 0x8FF or 0xFB1D <= o <= 0xFEFC:
        return "R"
    return "L" if c.isalnum() else "N"


def arabe_visuel(texte):
    n, sortie, i = len(texte), [], 0

    def voisin(j, pas):
        j += pas
        while 0 <= j < n and 0x64B <= ord(texte[j]) <= 0x652:
            j += pas
        return j

    while i < n:
        c = texte[i]
        formes = FORMES_ARABES.get(ord(c))
        if formes is None:
            sortie.append(c)
            i += 1
            continue
        p = voisin(i, -1)
        avant = p >= 0 and (len(FORMES_ARABES.get(ord(texte[p]), ())) == 4 or texte[p] == "\u0640")
        s = voisin(i, 1)
        if ord(c) == 0x644 and s < n and ord(texte[s]) in LAM_ALEF:
            sortie.append(chr(LAM_ALEF[ord(texte[s])][1 if avant else 0]))
            i = s + 1
            continue
        apres = s < n and (ord(texte[s]) in FORMES_ARABES and ord(texte[s]) != 0x621 or texte[s] == "\u0640")
        if len(formes) == 4:
            sortie.append(chr(formes[3 if avant and apres else 1 if avant else 2 if apres else 0]))
        else:
            sortie.append(chr(formes[1 if avant and len(formes) == 2 else 0]))
        i += 1
    lettres = "".join(sortie)
    sens = [_sens(c) for c in lettres]
    for j, d in enumerate(sens):
        if d == "N":
            g = next((sens[k] for k in range(j - 1, -1, -1) if sens[k] != "N"), "R")
            dr = next((sens[k] for k in range(j + 1, len(sens)) if _sens(lettres[k]) != "N"), "R")
            sens[j] = g if g == dr else "R"
    morceaux = []
    for c, d in zip(lettres, sens):
        if morceaux and morceaux[-1][0] == d:
            morceaux[-1][1].append(c)
        else:
            morceaux.append([d, [c]])
    return "".join("".join(reversed(m)).translate(MIROIRS) if d == "R" else "".join(m)
                   for d, m in reversed(morceaux))


def chemin_ressource(nom):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nom)


def dossier_config():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ChaosDigits")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/ChaosDigits")
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "chaosdigits")


def lire_config():
    try:
        with open(os.path.join(dossier_config(), "config.json"), encoding="utf-8") as f:
            donnees = json.load(f)
        return donnees if isinstance(donnees, dict) else {}
    except (OSError, ValueError):
        return {}


def ecrire_config(donnees):
    try:
        os.makedirs(dossier_config(), exist_ok=True)
        with open(os.path.join(dossier_config(), "config.json"), "w", encoding="utf-8") as f:
            json.dump(donnees, f)
    except OSError:
        pass


def icone_de():
    img = tk.PhotoImage(width=32, height=32)
    img.put("#1E4FA8", to=(2, 2, 30, 30))
    img.put("#3B82F6", to=(3, 3, 29, 29))
    for x, y in ((9, 9), (23, 9), (16, 16), (9, 23), (23, 23)):
        img.put("#FFFFFF", to=(x - 3, y - 3, x + 3, y + 3))
    return img


def largeur_poisson(u):
    if u < .2:
        return .35 + u * 3.2
    if u < .5:
        return 1.0
    if u < .78:
        return 1 - (u - .5) * 2.9
    return .2 + (u - .78) * 6


class Poisson:

    def __init__(self, i, cols, rows, k, haut):
        self.L = 13 + random.random() * 7
        self.a = (0 if random.random() < .5 else math.pi) + (random.random() - .5) * .5
        self.x = 4 + random.random() * max(1, cols - 8)
        self.y = (haut + 2 + random.random() * max(1, rows - haut - 4)) * k
        self.av, self.v = 0.0, 2.2 + random.random() * 2
        self.T, self.phi = 1.5 + random.random() * .9, random.random() * 6.3
        self.couleur = "orange" if i % 2 else "bleu"
        self.virage = None
        self.trace = [(self.x - math.cos(self.a) * s * .5, self.y - math.sin(self.a) * s * .5)
                      for s in range(1, int((self.L + 2) * 2) + 1)]


class Aquarium:

    def __init__(self, toile, quand_lent):
        self.toile = toile
        self.quand_lent = quand_lent
        self.police = tkfont.Font(family=MONO, size=10)
        self.cw = max(6, self.police.measure("M"))
        self.ch = self.police.metrics("linespace") + 2
        self.k = self.ch / self.cw
        self.cols = self.rows = 0
        self.haut = int(math.ceil(80 / self.ch))
        self.mode = "aucun"
        self.poissons, self.bulles = [], []
        self.avant, self.items, self.libres = {}, {}, []
        self.rects, self.masque = [], bytearray()
        self.temps, self.lents, self.images = 0.0, 0, 0
        self.actif, self.apres, self.minuteur_taille = False, None, None
        self.derniere = time.perf_counter()
        self.couts = deque(maxlen=60)
        toile.bind("<Configure>", self._taille_changee, add="+")

    def _fond(self, c, r):
        if c % 16 == 0 and r % 8 == 0:
            return "+", T["grille_forte"]
        if c % 4 == 0 and r % 2 == 0:
            return "·", T["grille"]
        return None

    def _taille_changee(self, _evt):
        if self.minuteur_taille:
            self.toile.after_cancel(self.minuteur_taille)
        self.minuteur_taille = self.toile.after(150, self.mesurer)

    def mesurer(self):
        self.minuteur_taille = None
        largeur, hauteur = self.toile.winfo_width(), self.toile.winfo_height()
        cols, rows = largeur // self.cw + 1, hauteur // self.ch + 1
        if (cols, rows) == (self.cols, self.rows):
            return
        self.cols, self.rows = cols, rows
        for cle in list(self.items):
            self._cacher(cle)
        self.avant = {}
        self._calculer_masque()
        for f in self.poissons:
            f.x = min(max(f.x, 2), cols - 2)
            f.y = min(max(f.y, (self.haut + 2) * self.k), (rows - 2) * self.k)
        if self.mode != "aucun":
            self.rendu(0)

    def definir_masque(self, rects):
        if rects != self.rects:
            self.rects = rects
            self._calculer_masque()

    def _calculer_masque(self):
        cols, rows = self.cols, self.rows
        masque = bytearray(cols * rows)
        for x0, y0, x1, y1 in self.rects:
            c0, c1 = max(0, -(-x0 // self.cw)), min(cols, x1 // self.cw)
            for r in range(max(0, -(-y0 // self.ch)), min(rows, y1 // self.ch)):
                if c1 > c0:
                    masque[r * cols + c0:r * cols + c1] = b"\x01" * (c1 - c0)
        self.masque = masque
        for cle in [c for c in self.items if masque[c]]:
            self._cacher(cle)
        self.toile.delete("grille")
        for r in range(0, rows, 2):
            for c in range(0, cols, 4):
                fond = self._fond(c, r)
                if fond and not masque[r * cols + c]:
                    self.toile.create_text(c * self.cw + self.cw / 2, r * self.ch + self.ch / 2, text=fond[0],
                                           fill=fond[1], font=self.police, tags="grille")
        self.toile.tag_lower("grille")

    def _cacher(self, cle):
        paire = self.items.pop(cle)
        self.toile.itemconfigure(paire[0], state="hidden")
        self.toile.itemconfigure(paire[1], state="hidden")
        self.libres.append(paire)

    def _peindre(self, cle, glyphe, avant_plan, fond):
        paire = self.items.get(cle)
        if paire is None:
            c, r = cle % self.cols, cle // self.cols
            x0, y0 = c * self.cw, r * self.ch
            if self.libres:
                paire = self.libres.pop()
                self.toile.coords(paire[0], x0, y0, x0 + self.cw, y0 + self.ch)
                self.toile.coords(paire[1], x0 + self.cw / 2, y0 + self.ch / 2)
            else:
                paire = (self.toile.create_rectangle(x0, y0, x0 + self.cw, y0 + self.ch, width=0, tags="case"),
                         self.toile.create_text(x0 + self.cw / 2, y0 + self.ch / 2, font=self.police, tags="case"))
                self.toile.tag_raise("titre")
            self.items[cle] = paire
        self.toile.itemconfigure(paire[0], fill=fond, state="normal")
        self.toile.itemconfigure(paire[1], text=glyphe, fill=avant_plan, state="normal")

    def appliquer(self, mode):
        self.arreter()
        self.mode = mode
        if not self.cols:
            self.mesurer()
        n = {"complets": 8, "legers": 4}.get(mode, 0)
        self.poissons = self.poissons[:n]
        while len(self.poissons) < n:
            self.poissons.append(Poisson(len(self.poissons), self.cols, self.rows, self.k, self.haut))
        self.bulles = []
        self.rendu(0)
        self.demarrer()

    def demarrer(self):
        if self.actif or self.mode == "aucun":
            return
        self.actif = True
        self.derniere = time.perf_counter()
        self.apres = self.toile.after(self._periode(), self._image)

    def arreter(self):
        self.actif = False
        if self.apres:
            self.toile.after_cancel(self.apres)
            self.apres = None

    def retarder(self):
        if self.actif and self.apres:
            self.toile.after_cancel(self.apres)
            self.apres = self.toile.after(self._periode(), self._image)

    def _periode(self):
        return 1000 // (15 if self.mode == "complets" else 8)

    def _image(self):
        if not self.actif:
            return
        maintenant = time.perf_counter()
        dt = min(.2, maintenant - self.derniere)
        self.derniere = maintenant
        self.rendu(dt)
        self.toile.update_idletasks()
        self.images += 1
        cout = (time.perf_counter() - maintenant) * 1000
        self.couts.append(cout)
        if cout > 40:
            self.lents += 1
            if self.lents >= 3 and self.mode == "complets":
                self.lents = 0
                self.quand_lent()
                return
        else:
            self.lents = 0
        self.apres = self.toile.after(max(1, self._periode() - int(cout)), self._image)

    def _diriger(self, f, dt):
        k, H = self.k, self.rows * self.k
        if f.virage is None:
            gauche = f.x < 3 and math.cos(f.a) < 0
            droite = f.x > self.cols - 3 and math.cos(f.a) > 0
            if gauche or droite or random.random() < dt * .035:
                f.virage = [math.pi, 1 if (math.cos(f.a) < 0) == (f.y > H / 2) else -1]
        if f.virage is not None:
            pas = min(f.virage[0], 2.4 * dt)
            f.a += pas * f.virage[1]
            f.virage[0] -= pas
            if f.virage[0] <= 1e-3:
                f.virage = None
        else:
            f.av = max(-.8, min(.8, (f.av + (random.random() - .5) * 3 * dt) * .3 ** dt))
            f.a += f.av * dt - math.sin(2 * f.a) * .25 * dt
        sens = 1 if math.cos(f.a) >= 0 else -1
        if f.y < (self.haut + 2) * k and math.sin(f.a) < 0:
            f.a += sens * 1.6 * dt
        if f.y > H - 2 * k and math.sin(f.a) > 0:
            f.a -= sens * 1.6 * dt
        f.a = math.atan2(math.sin(f.a), math.cos(f.a))
        v = f.v * (.85 + .15 * math.sin(self.temps * 1.3 + f.phi))
        f.x += math.cos(f.a) * v * dt
        f.y += math.sin(f.a) * v * dt
        tx, ty = f.trace[0]
        if math.hypot(f.x - tx, f.y - ty) >= .5:
            f.trace.insert(0, (f.x, f.y))
            if len(f.trace) > f.L * 2 + 4:
                f.trace.pop()

    def _poser(self, cases, f):
        pts = [(f.x, f.y)] + f.trace
        cols, rows, k, haut, couleur = self.cols, self.rows, self.k, self.haut, f.couleur
        seg, d0, oeil, s = 0, 0.0, None, 0.0
        sin, hypot = math.sin, math.hypot
        while s <= f.L:
            while seg < len(pts) - 2:
                l = hypot(pts[seg + 1][0] - pts[seg][0], pts[seg + 1][1] - pts[seg][1])
                if d0 + l >= s:
                    break
                d0 += l
                seg += 1
            ax, ay = pts[seg]
            bx, by = pts[seg + 1]
            l = hypot(bx - ax, by - ay) or 1e-6
            q = (s - d0) / l
            if q > 1:
                q = 1.0
            nx, ny, u = (by - ay) / l, -(bx - ax) / l, s / f.L
            ond = sin(f.phi + self.temps * 7 - s * .8) * .72 * u
            cx, cy = ax + (bx - ax) * q + nx * ond, ay + (by - ay) * q + ny * ond
            w = largeur_poisson(u) * f.T
            m = max(1, int(w / .35))
            pas, inv, base = 2 * w / m, 2 / (w + .01), 3 - u * 1.2
            for i in range(m + 1):
                o = -w + i * pas
                c = int(cx + nx * o + 1000) - 1000
                r = int((cy + ny * o) / k + 1000) - 1000
                if 0 <= c < cols and haut <= r < rows:
                    n = base - (o if o > 0 else -o) * inv
                    niveau = 0 if n < .5 else 3 if n >= 2.5 else int(n + .5)
                    cle = r * cols + c
                    ancien = cases.get(cle)
                    if ancien is None or ancien[0] < niveau:
                        cases[cle] = (niveau, couleur)
            if oeil is None and u >= .12:
                cote = 1 if ny < 0 else -1
                oeil = (int(cx + nx * w * .45 * cote + 1000) - 1000, int((cy + ny * w * .45 * cote) / k + 1000) - 1000)
            s += .7
        if oeil and 0 <= oeil[0] < cols and haut <= oeil[1] < rows:
            cases[oeil[1] * cols + oeil[0]] = (4, couleur)

    def rendu(self, dt):
        self.temps += dt
        cols, rows, k = self.cols, self.rows, self.k
        etats, cases = {}, {}
        for f in self.poissons:
            self._diriger(f, dt)
        if self.mode == "complets":
            for f in self.poissons:
                if random.random() < dt * .3:
                    self.bulles.append([f.x, f.y, 1.4 + random.random() * 1.4, 0.0, random.random() * 6])
            if random.random() < dt * .7:
                self.bulles.append([random.random() * cols, rows * k - .5, 1.4 + random.random() * 1.4, 0.0,
                                    random.random() * 6])
            restantes = []
            for b in self.bulles:
                b[3] += dt
                b[1] -= b[2] * k * dt
                b[0] += math.sin(b[3] * 3 + b[4]) * .6 * dt
                c, r = int(math.floor(b[0])), int(math.floor(b[1] / k))
                if r < self.haut:
                    continue
                restantes.append(b)
                if 0 <= c < cols and r < rows:
                    glyphe = "·" if b[3] < 1.2 else "°" if b[3] < 2.6 else "o"
                    etats[r * cols + c] = (glyphe, T["bulle_douce"] if glyphe == "·" else T["bulle"], T["fond"])
            self.bulles = restantes
        for f in self.poissons:
            self._poser(cases, f)
        glyphes = cd.GLYPHES_POISSON
        for cle, (niveau, couleur) in cases.items():
            fonds, devants = cd.POISSONS[couleur]
            c, r = cle % cols, cle // cols
            glyphe = "o" if niveau == 4 else glyphes[(c * 7 + r * 13) % len(glyphes)]
            etats[cle] = (glyphe, devants[niveau], fonds[niveau])
        masque, items = self.masque, self.items
        for cle, e in etats.items():
            if not masque[cle] and (cle not in items or self.avant.get(cle) != e):
                self._peindre(cle, *e)
        for cle in [c for c in items if c not in etats]:
            self._cacher(cle)
        self.avant = etats


class App(ctk.CTk):

    def __init__(self, effets=None):
        super().__init__(fg_color=T["fond"])
        ctk.set_appearance_mode("dark")
        self.title("ChaosDigits")
        self.geometry(f"{min(980, self.winfo_screenwidth() - 40)}x{min(860, self.winfo_screenheight() - 90)}")
        self.minsize(780, 640)
        self._icone = None
        try:
            if sys.platform == "win32":
                self.iconbitmap(chemin_ressource(os.path.join("assets", "icon.ico")))
            else:
                self._icone = icone_de()
                self.iconphoto(True, self._icone)
        except tk.TclError:
            pass

        self.preferences = lire_config()
        self.effets_forces = effets
        choix = self.preferences.get("effets")
        self.effets = effets or (choix if choix in cd.EFFETS else "complets")
        self.x11 = self.tk.call("tk", "windowingsystem") == "x11"
        self._familles = None
        demande = self.preferences.get("langue")
        self.lang, manquante = self._langue_possible(demande if demande in cd.LANGUES else cd.langue_systeme())
        self.police_defaut = ctk.CTkFont().cget("family")
        self.polices = {nom: ctk.CTkFont(size=taille, weight=poids) for nom, (taille, poids) in {
            "normal": (13, "normal"), "petit": (12, "normal"), "gras": (14, "bold"), "titre": (13, "bold"),
            "generer": (22, "bold"), "toast": (14, "normal")}.items()}
        self.mono = ctk.CTkFont(family=MONO, size=16)
        self.exemple_police = ctk.CTkFont(family=MONO, size=16, slant="italic")
        self._appliquer_polices()

        self.sources = cd.sources_du_systeme()
        recommande = cd.profil_recommande()
        self.vars = {s[0]: tk.BooleanVar(self, value=s[0] in recommande) for s in self.sources}
        self.var_filtre = tk.BooleanVar(self, value=True)
        self.var_controle = tk.BooleanVar(self, value=False)
        self.var_unique = tk.BooleanVar(self, value=False)
        self.statuts, self.etats_sources = {}, {}
        self.file = queue.Queue()
        self.recolte_en_cours = False
        self.codes, self.selection = [], 0
        self.genre, self.personnalise, self.alphabet = "simple", False, "alnum"
        self.textes = []
        self.etat_texte = ("preparing", {}, T["orange"])
        self.bilan_valeurs = None
        self.hist_souris, self.hist_molette, self.hist_touches = deque(), deque(), deque()
        self._derniere_pos, self._appuyees = None, {}
        self._toast_id = None
        self.details = None
        self.ouvert, self._anime, self._delta = None, False, 0
        self._survol_generer, self._focus, self._phase_pouls = False, True, 0.0
        self.menu_langue = self.fenetre_qr = None
        self._minuteur_masque = None
        if not cd._GENERATEUR.pret():
            cd.ensemencer(b"")

        self.toile = tk.Canvas(self, bg=T["fond"], highlightthickness=0, borderwidth=0)
        self.toile.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.lower(self.toile)
        self.aquarium = Aquarium(self.toile, self._trop_lent)
        self._construire()
        self.bind_all("<KeyPress>", self._touche_pressee, add="+")
        self.bind_all("<KeyRelease>", self._touche_relachee, add="+")
        self.bind_all("<MouseWheel>", self._molette, add="+")
        self.bind_all("<Motion>", self._mouvement, add="+")
        self.bind_all("<Button-1>", self._clic_global, add="+")
        self.bind_all("<Escape>", lambda _e: self._fermer_surcouches(), add="+")
        self.bind("<FocusIn>", self._focus_change, add="+")
        self.bind("<FocusOut>", self._focus_change, add="+")
        self.bind("<Unmap>", self._focus_change, add="+")
        self.bind("<Map>", self._focus_change, add="+")
        self._appliquer_preset(PRESETS[cd.PRESET_DEFAUT])
        self._traduire(depart=True)
        self._suivi_passif()
        self._lire_file()
        self.after(1, self._demarrer_effets)
        self.after(50, self._recolter)
        if manquante:
            self.after(400, lambda: self._afficher_toast(self._t_en_manque(manquante), T["texte_doux"], 4000))

    def report_callback_exception(self, exc, val, tb):
        try:
            self._afficher_toast(self.t("internal_error", name=exc.__name__), T["erreur"])
        except Exception:
            pass

    def _langue_possible(self, lang):
        candidates = POLICES.get(lang)
        if candidates and not any(f in self._polices_systeme() for f in candidates):
            return "en", lang
        return lang, None

    def _famille(self, lang):
        return next((f for f in POLICES.get(lang, ()) if f in self._polices_systeme()), None)

    def _polices_systeme(self):
        if self._familles is None:
            self._familles = set(tkfont.families(self))
        return self._familles

    def _t_en_manque(self, lang):
        return cd.texte("font_missing", "en", language=lang.upper())

    def _appliquer_polices(self):
        famille = self._famille(self.lang) or self.police_defaut
        for police in self.polices.values():
            police.configure(family=famille)

    def _aff(self, texte):
        texte = texte.replace("✅", "✓").replace("❌", "✗")
        return arabe_visuel(texte) if self.lang == "ar" and self.x11 else texte

    def t(self, cle, **valeurs):
        return self._aff(cd.texte(cle, self.lang, **valeurs))

    def _lier(self, widget, cle, suffixe=""):
        self.textes.append((widget, cle, suffixe))
        widget.configure(text=self.t(cle) + suffixe)
        return widget

    def _label(self, parent, cle, couleur=None, police="normal", **options):
        lbl = ctk.CTkLabel(parent, text="", text_color=couleur or T["texte_doux"], font=self.polices[police],
                           **options)
        return self._lier(lbl, cle) if cle else lbl

    def _carte(self, parent=None, **options):
        reglages = dict(fg_color=T["carte"], border_color=T["bordure"], border_width=1, corner_radius=14,
                        bg_color=T["fond"] if parent is None else "transparent")
        reglages.update(options)
        return ctk.CTkFrame(parent or self, **reglages)

    def _bouton(self, parent, cle, commande, **options):
        reglages = dict(fg_color=T["champ"], hover_color="#16213A", border_color=T["bordure"], border_width=1,
                        text_color=T["texte"], corner_radius=9, height=34, font=self.polices["normal"])
        reglages.update(options)
        b = ctk.CTkButton(parent, text="", command=commande, **reglages)
        b.bind("<Enter>", lambda _e: b.configure(border_color=T["primaire"]), add="+")
        b.bind("<Leave>", lambda _e: b.configure(border_color=getattr(b, "_bordure_repos", T["bordure"])), add="+")
        if cle:
            self._lier(b, cle)
        return b

    def _segments(self, parent, commande):
        return ctk.CTkSegmentedButton(parent, values=["-"], command=commande, fg_color=T["champ"],
                                      selected_color=T["secondaire"], selected_hover_color="#7C4DEB",
                                      unselected_color=T["champ"], unselected_hover_color="#16213A",
                                      text_color=T["texte"], font=self.polices["normal"])

    def _menu_options(self, parent, largeur, commande):
        return ctk.CTkOptionMenu(parent, values=["-"], width=largeur, height=36, command=commande,
                                 fg_color=T["champ"], button_color=T["bordure"], button_hover_color=T["secondaire"],
                                 text_color=T["texte"], font=self.polices["normal"],
                                 dropdown_font=self.polices["normal"], dropdown_fg_color=T["carte"],
                                 dropdown_hover_color="#16213A", dropdown_text_color=T["texte"], dynamic_resizing=False)

    def _entree(self, parent, **options):
        reglages = dict(fg_color=T["champ"], border_color=T["bordure"], text_color=T["texte"], corner_radius=9,
                        height=36)
        reglages.update(options)
        return ctk.CTkEntry(parent, **reglages)

    def _construire(self):
        self.grid_columnconfigure(0, weight=1, minsize=24)
        self.grid_columnconfigure(2, weight=1, minsize=24)
        self.grid_rowconfigure(0, minsize=78)
        self.grid_rowconfigure(5, weight=1, minsize=150)

        self.toile.create_text(0, 0, text="Chaos", anchor="nw", fill=T["texte"], font=(MONO, 22, "bold"),
                               tags=("titre", "titre_a"))
        self.toile.create_text(0, 0, text="Digits", anchor="nw", fill=T["primaire"], font=(MONO, 22, "bold"),
                               tags=("titre", "titre_b"))
        self.toile.create_text(0, 0, text="", anchor="nw", fill=T["texte_doux"], font=self.polices["petit"],
                               tags=("titre", "titre_c"))
        self._construire_langue()

        haut = self._carte()
        haut.grid(row=1, column=1, sticky="ew", pady=(0, 10))
        haut.grid_columnconfigure(1, weight=1)
        presets = ctk.CTkFrame(haut, fg_color="transparent")
        presets.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(14, 6))
        self.boutons_presets = []
        for i, preset in enumerate(PRESETS):
            presets.grid_columnconfigure(i, weight=1)
            b = self._bouton(presets, None, lambda p=preset: self._appliquer_preset(p), height=50, width=96,
                             corner_radius=12, font=self.polices["titre"])
            b.grid(row=0, column=i, sticky="ew", padx=3)
            self.boutons_presets.append(b)

        champs = ctk.CTkFrame(haut, fg_color="transparent")
        champs.grid(row=1, column=0, columnspan=2, sticky="ew", padx=18, pady=(2, 4))
        champs.grid_columnconfigure(0, weight=1)
        self.champs_simples = ctk.CTkFrame(champs, fg_color="transparent")
        self.champs_simples.grid(row=0, column=0, sticky="ew")
        self.champs_simples.grid_columnconfigure(3, weight=1)
        self._label(self.champs_simples, "prefix", anchor="w").grid(row=0, column=0, sticky="w")
        self.prefixe = self._entree(self.champs_simples, width=150, font=self.mono)
        self.prefixe.grid(row=1, column=0, sticky="w", padx=(0, 10))
        self._label(self.champs_simples, "separator", anchor="w").grid(row=0, column=1, sticky="w")
        self.separateur = self._menu_options(self.champs_simples, 104, lambda _v: self._reglage_change())
        self.separateur.grid(row=1, column=1, sticky="w", padx=(0, 10))
        self._seps = [(self._nom_sep(x), x) for x in cd.SEPARATEURS]
        self.separateur.configure(values=[n for n, _x in self._seps])
        self.titre_longueur = self._label(self.champs_simples, "length", anchor="w")
        self.titre_longueur.grid(row=0, column=2, sticky="w")
        self.longueur = self._menu_options(self.champs_simples, 76, lambda _v: self._reglage_change())
        self.longueur.configure(values=[str(v) for v in cd.LONGUEURS])
        self.longueur.grid(row=1, column=2, sticky="w", padx=(0, 16))
        self.mots = self._menu_options(self.champs_simples, 76, lambda _v: self._reglage_change())
        self.mots.configure(values=["2", "3"])
        self.mots.set("2")
        self._label(self.champs_simples, "example", anchor="w").grid(row=0, column=3, sticky="w")
        self.exemple = ctk.CTkLabel(self.champs_simples, text="", anchor="w", text_color=GRIS_EXEMPLE,
                                    font=self.exemple_police, width=260)
        self.exemple.grid(row=1, column=3, sticky="w")

        self.champs_motif = ctk.CTkFrame(champs, fg_color="transparent")
        self.champs_motif.grid_columnconfigure(1, weight=1)
        self._label(self.champs_motif, "pattern", anchor="w").grid(row=0, column=0, sticky="w")
        self.motif = self._entree(self.champs_motif, width=320, font=self.mono)
        self.motif.grid(row=1, column=0, sticky="w", padx=(0, 16))
        self._label(self.champs_motif, "example", anchor="w").grid(row=0, column=1, sticky="w")
        self.exemple_motif = ctk.CTkLabel(self.champs_motif, text="", anchor="w", text_color=GRIS_EXEMPLE,
                                          font=self.exemple_police, width=260)
        self.exemple_motif.grid(row=1, column=1, sticky="w")
        self._label(self.champs_motif, "custom_hint", police="petit", anchor="w").grid(row=2, column=0,
                                                                                     columnspan=2, sticky="w")
        for champ in (self.prefixe, self.motif):
            champ.bind("<KeyRelease>", lambda _e: self._reglage_change(), add="+")
            champ.bind("<Return>", lambda _e: self.generer(), add="+")

        self._label(haut, "characters").grid(row=2, column=0, sticky="w", padx=(18, 10), pady=6)
        self.type = self._segments(haut, lambda _v: self._type_choisi())
        self.type.grid(row=2, column=1, sticky="w", pady=6)
        self._label(haut, "how_many").grid(row=3, column=0, sticky="w", padx=(18, 10), pady=(6, 16))
        ligne = ctk.CTkFrame(haut, fg_color="transparent")
        ligne.grid(row=3, column=1, sticky="ew", pady=(6, 16), padx=(0, 18))
        ligne.grid_columnconfigure(1, weight=1)
        self.nombre = self._entree(ligne, width=80, justify="center", height=30)
        self.nombre.insert(0, "10")
        self.nombre.grid(row=0, column=0)
        self.nombre.bind("<KeyRelease>", self._nombre_change, add="+")
        self.nombre.bind("<Return>", lambda _e: self.generer(), add="+")
        self.curseur = ctk.CTkSlider(ligne, from_=1, to=MAX_CODES, number_of_steps=MAX_CODES - 1,
                                     command=self._curseur_change, button_color=T["primaire"],
                                     button_hover_color=T["primaire_survol"], progress_color=T["primaire"],
                                     fg_color=T["bordure"])
        self.curseur.set(10)
        self.curseur.grid(row=0, column=1, sticky="ew", padx=(12, 0))

        self.bouton = ctk.CTkButton(self, text="", height=62, corner_radius=12, bg_color=T["fond"],
                                    fg_color=T["primaire"], hover_color=T["primaire_survol"],
                                    text_color=T["sur_primaire"], font=self.polices["generer"],
                                    command=self.generer)
        self._lier(self.bouton, "generate")
        self.bouton.grid(row=2, column=1, sticky="ew", pady=(0, 10))
        self.bouton.bind("<Enter>", lambda _e: self._survol(True), add="+")
        self.bouton.bind("<Leave>", lambda _e: self._survol(False), add="+")

        resultats = self._carte()
        resultats.grid(row=5, column=1, sticky="nsew", pady=(0, 10))
        resultats.grid_columnconfigure(0, weight=1)
        resultats.grid_rowconfigure(1, weight=1)
        tete = ctk.CTkFrame(resultats, fg_color="transparent")
        tete.grid(row=0, column=0, columnspan=4, sticky="ew", padx=14, pady=(12, 6))
        tete.grid_columnconfigure(0, weight=1)
        self.etat = ctk.CTkLabel(tete, text="", anchor="w", font=self.polices["normal"])
        self.etat.grid(row=0, column=0, sticky="ew")
        self._bouton(tete, "copy_all", self._tout_copier, width=100).grid(row=0, column=1, padx=(8, 0))
        self.btn_enregistrer = self._bouton(tete, None, self._menu_enregistrer, width=110)
        self.btn_enregistrer.grid(row=0, column=2, padx=(8, 0))
        self.btn_options = self._bouton(tete, None, lambda: self._basculer("options"), width=100)
        self.btn_options.grid(row=0, column=3, padx=(8, 0))
        self.btn_details = self._bouton(tete, None, lambda: self._basculer("details"), width=100)
        self.btn_details.grid(row=0, column=4, padx=(8, 0))
        listes = dict(activestyle="none", borderwidth=0, highlightthickness=0, bg=T["carte"], fg=T["texte"],
                      selectbackground="#123B4A", selectforeground=T["primaire_survol"], cursor="hand2", height=8,
                      exportselection=False)
        self.liste = tk.Listbox(resultats, font=(MONO, 14), **listes)
        self.liste.grid(row=1, column=0, sticky="nsew", padx=(16, 0), pady=(0, 12))
        self.liste_qr = tk.Listbox(resultats, font=(MONO, 14), width=3, justify="center", **listes)
        self.liste_qr.configure(fg=T["texte_doux"])
        self.liste_qr.grid(row=1, column=1, sticky="ns", padx=(4, 0), pady=(0, 12))
        self.barre = ctk.CTkScrollbar(resultats, command=self._defiler_vers, button_color=T["bordure"],
                                      button_hover_color=T["secondaire"], fg_color=T["carte"])
        self.barre.grid(row=1, column=2, sticky="ns", pady=(0, 12), padx=(0, 6))
        self.liste.configure(yscrollcommand=self._liste_defilee)
        self.liste.bind("<ButtonRelease-1>", self._copier_un)
        self.liste_qr.bind("<ButtonRelease-1>", self._qr_clique)
        for lb in (self.liste, self.liste_qr):
            lb.bind("<MouseWheel>", self._molette_liste)
            lb.bind("<Button-4>", lambda _e: self._defiler(-3))
            lb.bind("<Button-5>", lambda _e: self._defiler(3))
        self.billet = ctk.CTkFrame(resultats, fg_color="transparent")
        self.billet_toile = tk.Canvas(self.billet, width=190, height=190, bg="#FFFFFF", highlightthickness=0)
        self.billet_toile.pack(pady=(0, 6))
        self.billet_code = ctk.CTkLabel(self.billet, text="", font=ctk.CTkFont(family=MONO, size=12),
                                        text_color=T["texte"], wraplength=190)
        self.billet_code.pack()
        self._bouton(self.billet, "save_png", lambda: self._enregistrer_png(self.codes[self.selection]),
                     width=150, height=30).pack(pady=(6, 0))

        self.toast = ctk.CTkLabel(self, text="", fg_color=T["carte"], corner_radius=10, text_color=T["succes"],
                                  bg_color=T["fond"], height=36, font=self.polices["toast"])
        self._construire_options()
        self.cartes = [haut, self.bouton, resultats]
        self.bind("<Configure>", self._disposition_changee, add="+")

    def _construire_langue(self):
        self.btn_langue = ctk.CTkFrame(self, fg_color=T["carte"], border_color=T["bordure"], border_width=1,
                                       corner_radius=18, bg_color=T["fond"], height=38)
        globe = tk.Canvas(self.btn_langue, width=22, height=22, bg=T["carte"], highlightthickness=0)
        c = T["primaire"]
        globe.create_oval(2, 2, 20, 20, outline=c, width=1.6)
        globe.create_oval(7, 2, 15, 20, outline=c, width=1.4)
        globe.create_line(3, 8, 19, 8, fill=c, width=1.4)
        globe.create_line(3, 14, 19, 14, fill=c, width=1.4)
        globe.create_line(11, 2, 11, 20, fill=c, width=1.4)
        globe.pack(side="left", padx=(10, 5), pady=7)
        self.code_langue = ctk.CTkLabel(self.btn_langue, text="EN", text_color=T["texte"], width=24,
                                        font=ctk.CTkFont(size=13, weight="bold"))
        self.code_langue.pack(side="left", padx=(0, 12))
        for w in (self.btn_langue, globe, self.code_langue):
            w.bind("<Button-1>", lambda _e: self._basculer_menu_langue(), add="+")
            w.bind("<Enter>", lambda _e: self.btn_langue.configure(border_color=T["primaire"]), add="+")
            w.bind("<Leave>", lambda _e: self.btn_langue.configure(border_color=T["bordure"]), add="+")
            w.configure(cursor="hand2")

    def _construire_options(self):
        self.options = self._carte()
        self.options.grid_columnconfigure(1, weight=1)
        cases = dict(checkbox_width=18, checkbox_height=18, fg_color=T["primaire"], hover_color=T["primaire_survol"],
                     border_color=T["bordure"], checkmark_color=T["sur_primaire"], text_color=T["texte"],
                     font=self.polices["normal"])
        r = 0
        for var, cle in ((self.var_filtre, "opt_filter"), (self.var_controle, "opt_check"),
                         (self.var_unique, "opt_unique")):
            case = ctk.CTkCheckBox(self.options, text="", variable=var, command=self._reglage_change, **cases)
            self._lier(case, cle)
            case.grid(row=r, column=0, columnspan=2 if r < 2 else 1, sticky="w", padx=18, pady=(14 if r == 0 else 4, 4))
            r += 1
        self._bouton(self.options, "clear_registry", self._vider_registre, height=28).grid(row=2, column=1, sticky="w")
        self._label(self.options, "start_at", couleur=T["texte"]).grid(row=3, column=0, sticky="w", padx=18, pady=4)
        self.debut = self._entree(self.options, width=80, height=30, justify="center")
        self.debut.insert(0, "1")
        self.debut.grid(row=3, column=1, sticky="w", pady=4)
        self.debut.bind("<KeyRelease>", lambda _e: self._reglage_change(), add="+")
        self._label(self.options, "verify", couleur=T["texte"]).grid(row=4, column=0, sticky="w", padx=18, pady=4)
        ligne = ctk.CTkFrame(self.options, fg_color="transparent")
        ligne.grid(row=4, column=1, sticky="w", pady=4)
        self.verif = self._entree(ligne, width=240, height=30, font=ctk.CTkFont(family=MONO, size=14))
        self.verif.pack(side="left")
        self.verif.bind("<KeyRelease>", lambda _e: self._verifier(), add="+")
        self.resultat_verif = ctk.CTkLabel(ligne, text="", font=self.polices["gras"], width=110, anchor="w")
        self.resultat_verif.pack(side="left", padx=10)
        self.lien_motif = ctk.CTkButton(self.options, text="", command=self._basculer_motif, fg_color="transparent",
                                        hover_color=T["carte"], text_color=T["primaire"], anchor="w", height=26,
                                        font=ctk.CTkFont(size=13, underline=True), cursor="hand2")
        self.lien_motif.grid(row=5, column=0, columnspan=2, sticky="w", padx=12, pady=(4, 14))

    def _construire_details(self):
        if self.details is not None:
            return self.details
        self.details = self._carte()
        self.details.grid_columnconfigure(0, weight=1)
        ligne = ctk.CTkFrame(self.details, fg_color="transparent")
        ligne.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
        self._label(ligne, "effects").pack(side="left", padx=(4, 10))
        self.choix_effets = self._segments(ligne, self._effets_choisis)
        self.choix_effets.pack(side="left")
        if self.effets_forces:
            self.choix_effets.configure(state="disabled")
            self._label(ligne, "effects_forced").pack(side="left", padx=10)
        for cle, action in (("check_all", lambda: self._cocher(lambda c: True)),
                            ("recommended", lambda: self._cocher(lambda c: c in cd.profil_recommande())),
                            ("uncheck_all", lambda: self._cocher(lambda c: False))):
            self._bouton(ligne, cle, action, width=110, height=28).pack(side="right", padx=(6, 0))
        self.bilan = ctk.CTkLabel(self.details, text="", text_color=T["texte_doux"], anchor="w", justify="left",
                                  font=self.polices["petit"])
        self.bilan.grid(row=1, column=0, sticky="ew", padx=18)
        corps = ctk.CTkScrollableFrame(self.details, height=240 if self.winfo_screenheight() >= 1000 else 90,
                                       fg_color=T["champ"], corner_radius=10, scrollbar_button_color=T["bordure"],
                                       scrollbar_button_hover_color=T["secondaire"])
        corps.grid(row=2, column=0, sticky="ew", padx=14, pady=(4, 14))
        corps.grid_columnconfigure(0, weight=1)
        r = 0
        for cat in cd.CATEGORIES:
            sources = [s for s in self.sources if s[1] == cat]
            if not sources:
                continue
            self._label(corps, "cat_" + cat, couleur=T["secondaire"], police="titre").grid(
                row=r, column=0, columnspan=2, sticky="w", padx=6, pady=(8, 2))
            r += 1
            for s in sources:
                case = ctk.CTkCheckBox(corps, text="", variable=self.vars[s[0]], checkbox_width=18,
                                       checkbox_height=18, fg_color=T["primaire"], hover_color=T["primaire_survol"],
                                       border_color=T["bordure"], checkmark_color=T["sur_primaire"],
                                       text_color=T["texte"], font=self.polices["normal"])
                self._lier(case, s[2])
                case.grid(row=r, column=0, sticky="w", padx=14, pady=2)
                lbl = ctk.CTkLabel(corps, text="", width=110, anchor="e", font=self.polices["petit"])
                lbl.grid(row=r, column=1, sticky="e", padx=8)
                self.statuts[s[0]] = lbl
                r += 1
        self._traduire_details()
        return self.details

    def _traduire_details(self):
        if self.details is None:
            return
        noms = [self.t(cle) for cle, _v in EFFETS]
        self.choix_effets.configure(values=noms)
        self.choix_effets.set(noms[[v for _c, v in EFFETS].index(self.effets)])
        for cle in self.statuts:
            self._statut(cle, self.etats_sources.get(cle, "attente"))
        if self.bilan_valeurs:
            ok, total, octets, tous = self.bilan_valeurs
            self.bilan.configure(text=self.t("last_harvest", ok=ok, fail=total - ok, total=total, bytes=octets,
                                             ascii=cd.texte("yes" if tous else "no", self.lang)))

    def _traduire(self, anime=False, depart=False):
        if not depart:
            self._appliquer_polices()
            for widget, cle, suffixe in self.textes:
                try:
                    widget.configure(text=self.t(cle) + suffixe)
                except tk.TclError:
                    pass
        self.code_langue.configure(text=self.lang.upper())
        self.toile.itemconfigure("titre_c", text=self.t("app_sous"))
        police = self.polices["gras"]
        for b, p in zip(self.boutons_presets, PRESETS):
            texte = self.t("preset_" + p[0])
            if police.measure(texte) > 108 and " " in texte:
                milieu = len(texte) // 2
                coupe = min((i for i, c in enumerate(texte) if c == " "), key=lambda i: abs(i - milieu))
                texte = texte[:coupe] + "\n" + texte[coupe + 1:]
            b.configure(text=texte)
        courant = self.separateur.get()
        ancien = dict(self._seps)
        self._seps = [(self._nom_sep(s), s) for s in cd.SEPARATEURS]
        self.separateur.configure(values=[n for n, _s in self._seps])
        self.separateur.set(self._nom_sep(ancien.get(courant, "-")))
        noms_types = [self.t(cle) for cle, _v in TYPES]
        self.type.configure(values=noms_types)
        self.type.set(noms_types[[v for _c, v in TYPES].index(self.alphabet)])
        self.btn_enregistrer.configure(text=self.t("save") + " ▾")
        self._maj_boutons_panneaux()
        self.lien_motif.configure(text=self.t("simple_fields" if self.personnalise else "custom_pattern"))
        self._maj_etat()
        self._traduire_details()
        if self.fenetre_qr is not None:
            self.fenetre_qr.destroy()
            self.fenetre_qr = None
        self._reglage_change()
        self._verifier()
        self._placer_titre()
        if anime and self.effets != "aucun":
            self._cascade_textes(0)

    def _cascade_textes(self, etape):
        couleur = CASCADE[min(etape, len(CASCADE) - 1)]
        for b in self.boutons_presets + [self.etat]:
            b.configure(text_color=couleur if etape < len(CASCADE) - 1 else T["texte"])
        self.toile.itemconfigure("titre_c", fill=couleur if etape < len(CASCADE) - 1 else T["texte_doux"])
        if etape < len(CASCADE) - 1:
            self.after(35, self._cascade_textes, etape + 1)
        else:
            self._reglage_change()
            self._maj_etat()

    def _nom_sep(self, s):
        return self.t("sep_none") if s == "" else self.t("sep_space") if s == " " else s

    def _sep(self):
        return dict(self._seps).get(self.separateur.get(), "-")

    def _maj_boutons_panneaux(self):
        self.btn_options.configure(text=self.t("options") + (" ▾" if self.ouvert == "options" else " ▸"))
        self.btn_details.configure(text=self.t("details") + (" ▾" if self.ouvert == "details" else " ▸"))

    def _maj_etat(self):
        cle, valeurs, couleur = self.etat_texte
        self.etat.configure(text=self.t(cle, **valeurs), text_color=couleur)

    def _basculer_menu_langue(self):
        if self.menu_langue is not None and self.menu_langue.winfo_ismapped():
            self.menu_langue.place_forget()
            return
        if self.menu_langue is None:
            self.menu_langue = self._carte(corner_radius=12)
            self.items_langue = {}
            for lang in cd.LANGUES:
                famille = self._famille(lang) or self.police_defaut
                nom = cd.NOMS_LANGUES[lang]
                b = ctk.CTkButton(self.menu_langue, text=(arabe_visuel(nom) if lang == "ar" and self.x11 else nom)
                                  + "   " + lang.upper(), anchor="w", width=180, height=30, corner_radius=8,
                                  fg_color="transparent", hover_color="#16213A", text_color=T["texte"],
                                  font=ctk.CTkFont(family=famille, size=14),
                                  command=lambda l=lang: self._choisir_langue(l))
                b.pack(padx=6, pady=(6 if lang == "en" else 0, 6 if lang == "hi" else 0))
                self.items_langue[lang] = b
        for lang, b in self.items_langue.items():
            b.configure(fg_color="#16213A" if lang == self.lang else "transparent",
                        text_color=T["primaire_survol"] if lang == self.lang else T["texte"])
        tk.Place.place_configure(self.menu_langue, x=self.btn_langue.winfo_x(),
                                 y=self.btn_langue.winfo_y() + self.btn_langue.winfo_height() + 6)
        self.menu_langue.lift()

    def _dans(self, widget, parent):
        while widget is not None:
            if widget is parent:
                return True
            widget = getattr(widget, "master", None)
        return False

    def _clic_global(self, evt):
        if self.menu_langue is not None and self.menu_langue.winfo_ismapped():
            if not self._dans(evt.widget, self.menu_langue) and not self._dans(evt.widget, self.btn_langue):
                self.menu_langue.place_forget()

    def _fermer_surcouches(self):
        if self.menu_langue is not None:
            self.menu_langue.place_forget()
        if self.fenetre_qr is not None:
            self.fenetre_qr.place_forget()

    def _choisir_langue(self, lang):
        self._fermer_surcouches()
        self.lang, manquante = self._langue_possible(lang)
        self.preferences["langue"] = self.lang
        ecrire_config(self.preferences)
        self._traduire(anime=True)
        if manquante:
            self._afficher_toast(self._t_en_manque(manquante), T["texte_doux"], 4000)

    def _disposition_changee(self, _evt=None):
        if self._minuteur_masque:
            self.after_cancel(self._minuteur_masque)
        self._minuteur_masque = self.after(120, self._placer_titre)

    def _placer_titre(self, _evt=None):
        self._minuteur_masque = None
        x = self.bouton.winfo_x()
        if x <= 0:
            return
        cartes = self.cartes + [p for p in (self.options, self.details) if p is not None]
        self.aquarium.definir_masque([(w.winfo_x(), w.winfo_y(), w.winfo_x() + w.winfo_width(),
                                       w.winfo_y() + w.winfo_height()) for w in cartes if w.winfo_ismapped()])
        tk.Place.place_configure(self.btn_langue, x=x, y=20)
        self.update_idletasks()
        x2 = x + self.btn_langue.winfo_width() + 16
        self.toile.coords("titre_a", x2, 14)
        bbox = self.toile.bbox("titre_a")
        self.toile.coords("titre_b", bbox[2] if bbox else x2 + 80, 14)
        self.toile.coords("titre_c", x2 + 2, 46)
        self.toile.tag_raise("titre")

    def _demarrer_effets(self):
        self._placer_titre()
        self.aquarium.appliquer(self.effets)
        self._pouls()

    def _effets_choisis(self, nom):
        self.effets = dict((self.t(c), v) for c, v in EFFETS).get(nom, self.effets)
        self.preferences["effets"] = self.effets
        ecrire_config(self.preferences)
        self.aquarium.appliquer(self.effets)
        if self._focus is False:
            self.aquarium.arreter()

    def _trop_lent(self):
        self.effets = "legers"
        self._traduire_details()
        self.aquarium.appliquer("legers")
        self._afficher_toast(self.t("effects_auto_light"), T["texte_doux"])

    def _focus_change(self, evt):
        if evt.widget is not self and evt.type not in (tk.EventType.FocusIn, tk.EventType.FocusOut):
            return
        self.after(30, self._verifier_focus)

    def _verifier_focus(self):
        try:
            actif = self.state() != "iconic" and self.focus_displayof() is not None
        except (tk.TclError, KeyError):
            actif = True
        if actif == self._focus:
            return
        self._focus = actif
        if actif:
            self.aquarium.demarrer()
        else:
            self.aquarium.arreter()

    def _survol(self, dedans):
        self._survol_generer = dedans
        if not dedans:
            self.bouton.configure(fg_color=T["primaire"])

    def _pouls(self):
        if self.effets == "aucun" or self._survol_generer or not self._focus:
            if not self._survol_generer:
                self.bouton.configure(fg_color=T["primaire"])
            self.after(400, self._pouls)
            return
        self._phase_pouls = (self._phase_pouls + .1 / 2.6) % 1
        m = (1 - math.cos(self._phase_pouls * 2 * math.pi)) / 2 * .55
        dep, arr = (0x22, 0xD3, 0xEE), (0x67, 0xE8, 0xF9)
        self.bouton.configure(fg_color="#%02X%02X%02X" % tuple(int(a + (b - a) * m) for a, b in zip(dep, arr)))
        self.after(100, self._pouls)

    def _basculer(self, nom):
        if self._anime:
            return
        largeur, hauteur = self.winfo_width(), self.winfo_height()
        panneau = self.options if nom == "options" else self._construire_details()
        if self.ouvert == nom:
            delta, fin, self.ouvert = -self._delta, panneau.grid_remove, None
        else:
            if self.ouvert is not None:
                (self.options if self.ouvert == "options" else self.details).grid_remove()
                hauteur -= self._delta
                tk.Tk.wm_geometry(self, f"{largeur}x{hauteur}")
            panneau.grid(row=6, column=1, sticky="ew", pady=(0, 14))
            self.update_idletasks()
            delta = min(panneau.winfo_reqheight() + 14, max(0, self.winfo_screenheight() - 80 - hauteur))
            self._delta, fin, self.ouvert = delta, None, nom
            if nom == "details":
                self._traduire_details()
        self._maj_boutons_panneaux()
        etapes = 1 if self.effets == "aucun" else 5
        self._anime = True

        def pas(i):
            tk.Tk.wm_geometry(self, f"{largeur}x{hauteur + round(delta * i / etapes)}")
            if i < etapes:
                self.after(30, pas, i + 1)
            else:
                self._anime = False
                if fin:
                    fin()
                self._disposition_changee()
        pas(1)

    def _basculer_details(self):
        self._basculer("details")

    def _cocher(self, regle):
        for cle, v in self.vars.items():
            v.set(regle(cle))

    def _statut(self, cle, res):
        self.etats_sources[cle] = res
        lbl = self.statuts.get(cle)
        if lbl is None:
            return
        if res == "attente":
            actif = self.vars[cle].get()
            lbl.configure(text=self.t("waiting" if actif else "disabled"),
                          text_color=T["texte_doux"] if actif else "#4A5A78")
        elif res is None:
            lbl.configure(text=self.t("reading"), text_color=T["orange"])
        else:
            ok = res[0] == "ok"
            lbl.configure(text=self.t("status_ok" if ok else "status_fail"),
                          text_color=T["succes"] if ok else T["erreur"])

    def _appliquer_preset(self, preset):
        cle, prefixe, sep, longueur, alphabet, genre = preset
        self.genre, self.personnalise = genre, False
        self.prefixe.delete(0, "end")
        self.prefixe.insert(0, prefixe)
        self.separateur.set(self._nom_sep(sep))
        if genre == "memorable":
            self.mots.set(str(longueur))
        else:
            self.longueur.set(str(longueur))
            self.alphabet = alphabet
            self.type.set(self.t(dict((v, c) for c, v in TYPES)[alphabet]))
        self.lien_motif.configure(text=self.t("custom_pattern"))
        self._reglage_change()
        if self.codes:
            self._montrer_billet(self.selection)

    def _type_choisi(self):
        self.alphabet = dict((self.t(c), v) for c, v in TYPES).get(self.type.get(), "alnum")
        self._reglage_change()

    def _basculer_motif(self):
        if not self.personnalise:
            r = self._reglages()
            self.motif.delete(0, "end")
            self.motif.insert(0, "XXXX-XXXX" if self.genre == "memorable" else r["motif"])
            if self.genre == "memorable":
                self.genre = "simple"
        self.personnalise = not self.personnalise
        self.lien_motif.configure(text=self.t("simple_fields" if self.personnalise else "custom_pattern"))
        self._reglage_change()

    def _debut(self):
        txt = self.debut.get().strip()
        return int(txt) if txt.isdigit() else 1

    def _reglages(self):
        o = dict(check=self.var_controle.get(), start=self._debut(), lang=self.lang)
        if self.genre == "memorable":
            o.update(motif=self.prefixe.get() or None, memorable=True, sep=self._sep(), words=int(self.mots.get()))
        elif self.personnalise:
            o.update(motif=self.motif.get(), alphabet=self.alphabet)
        else:
            o.update(motif=cd.motif_simple(self.prefixe.get(), self._sep(), int(self.longueur.get())),
                     alphabet=self.alphabet)
        return o

    def _reglage_change(self):
        memorable = self.genre == "memorable"
        if self.personnalise:
            self.champs_simples.grid_remove()
            self.champs_motif.grid(row=0, column=0, sticky="ew")
        else:
            self.champs_motif.grid_remove()
            self.champs_simples.grid(row=0, column=0, sticky="ew")
        self._lier_titre_longueur("words" if memorable else "length")
        (self.longueur if memorable else self.mots).grid_remove()
        (self.mots if memorable else self.longueur).grid(row=1, column=2, sticky="w", padx=(0, 16))
        self.type.configure(state="disabled" if memorable else "normal")
        prefixe, sep = self.prefixe.get(), self._sep()
        for b, p in zip(self.boutons_presets, PRESETS):
            actif = (not self.personnalise and p[5] == self.genre and p[1] == prefixe and p[2] == sep
                     and (self.mots.get() == str(p[3]) if memorable
                          else self.longueur.get() == str(p[3]) and self.alphabet == p[4]))
            b._bordure_repos = T["primaire"] if actif else T["bordure"]
            b.configure(fg_color="#0E2633" if actif else T["carte"], border_color=b._bordure_repos,
                        text_color=T["primaire_survol"] if actif else T["texte"])
        cible = self.exemple_motif if self.personnalise else self.exemple
        try:
            texte = cd.exemple(**self._reglages())
            cible.configure(text=texte, text_color=GRIS_EXEMPLE, font=self.exemple_police)
        except (TypeError, ValueError) as e:
            cible.configure(text=self._aff(str(e)), text_color=T["erreur"], font=self.polices["petit"])
        if self.genre != "ticket":
            self.billet.grid_remove()

    def _lier_titre_longueur(self, cle):
        for i, (w, _c, s) in enumerate(self.textes):
            if w is self.titre_longueur:
                self.textes[i] = (w, cle, s)
        self.titre_longueur.configure(text=self.t(cle))

    def _nombre_change(self, _evt=None):
        txt = self.nombre.get().strip()
        if txt.isdigit():
            self.curseur.set(min(MAX_CODES, max(1, int(txt))))

    def _curseur_change(self, valeur):
        self.nombre.delete(0, "end")
        self.nombre.insert(0, str(int(round(valeur))))

    def _lire_nombre(self):
        txt = self.nombre.get().strip()
        if not txt.isdigit() or not 1 <= int(txt) <= MAX_CODES:
            return None
        return int(txt)

    def generer(self):
        self.aquarium.retarder()
        n = self._lire_nombre()
        if n is None:
            self._afficher_toast(self.t("count_error", max=MAX_CODES), T["erreur"])
            return
        options = self._reglages()
        motif = options.pop("motif")
        try:
            self.codes = cd.codes(motif, n, safe=self.var_filtre.get(),
                                  registry=True if self.var_unique.get() else None, **options)
        except (TypeError, ValueError) as e:
            self._afficher_toast(self._aff(str(e)), T["erreur"])
            return
        self.liste.delete(0, "end")
        self.liste.insert("end", *self.codes)
        self.liste_qr.delete(0, "end")
        self.liste_qr.insert("end", *([self.t("qr")] * len(self.codes)))
        if self.effets != "aucun":
            self._cascade(0, min(len(self.codes), 30))
        self.etat_texte = ("ready_many" if n > 1 else "ready_one", {"n": n}, T["texte_doux"])
        self._maj_etat()
        self._montrer_billet(0)
        self._recolter()

    def _cascade(self, etape, visibles):
        for i in range(visibles):
            niveau = max(0, min(len(CASCADE) - 1, etape - i // 8))
            self.liste.itemconfigure(i, fg=CASCADE[niveau])
        if etape < len(CASCADE) - 1 + (visibles - 1) // 8:
            self.after(15, self._cascade, etape + 1, visibles)

    def _dessiner_qr(self, toile, texte, cote):
        toile.delete("all")
        m = cd.qr_matrice(texte)
        n = len(m)
        k = max(1, cote // (n + 8))
        marge = (cote - n * k) // 2
        for y, ligne in enumerate(m):
            x = 0
            while x < n:
                if ligne[x]:
                    debut = x
                    while x < n and ligne[x]:
                        x += 1
                    toile.create_rectangle(marge + debut * k, marge + y * k, marge + x * k, marge + (y + 1) * k,
                                           fill="#000000", width=0)
                x += 1

    def _montrer_billet(self, i):
        self.selection = i
        if self.genre != "ticket" or not self.codes:
            self.billet.grid_remove()
            return
        self.billet.grid(row=1, column=3, sticky="n", padx=(8, 16), pady=(0, 12))
        self._dessiner_qr(self.billet_toile, self.codes[i], 190)
        self.billet_code.configure(text=self.codes[i])

    def _ouvrir_qr(self, i):
        code = self.codes[i]
        if self.fenetre_qr is None:
            self.fenetre_qr = self._carte(corner_radius=16)
            self._label(self.fenetre_qr, "qr_title", couleur=T["texte"], police="gras").pack(pady=(14, 6))
            self.qr_toile = tk.Canvas(self.fenetre_qr, width=290, height=290, bg="#FFFFFF", highlightthickness=0)
            self.qr_toile.pack(padx=20)
            self.qr_code = ctk.CTkLabel(self.fenetre_qr, text="", font=ctk.CTkFont(family=MONO, size=15),
                                        text_color=T["texte"])
            self.qr_code.pack(pady=6)
            ligne = ctk.CTkFrame(self.fenetre_qr, fg_color="transparent")
            ligne.pack(pady=(0, 16))
            self._bouton(ligne, "save_png", lambda: self._enregistrer_png(self.qr_code.cget("text")),
                         width=150).pack(side="left", padx=4)
            self._bouton(ligne, "close", lambda: self.fenetre_qr.place_forget(), width=100).pack(side="left", padx=4)
        self._dessiner_qr(self.qr_toile, code, 290)
        self.qr_code.configure(text=code)
        self.fenetre_qr.place(relx=.5, rely=.5, anchor="center")
        self.fenetre_qr.lift()

    def _qr_clique(self, evt):
        if self.codes:
            self._ouvrir_qr(self.liste_qr.nearest(evt.y))
        self.liste_qr.selection_clear(0, "end")

    def _afficher_toast(self, texte, couleur=None, duree=None):
        couleur = couleur or T["succes"]
        if self._toast_id:
            self.after_cancel(self._toast_id)
        self.toast.configure(text=f"  {texte}  ", text_color=couleur)
        montee = 64 / max(1, self.winfo_height())
        etapes = 1 if self.effets == "aucun" else 5

        def pas(i):
            self.toast.place(relx=.5, rely=1 - montee * (1 - (1 - i / etapes) ** 2), anchor="n")
            self.toast.lift()
            if i < etapes:
                self._toast_id = self.after(25, pas, i + 1)
            else:
                attente = duree or (3500 if couleur == T["erreur"] else 1500)
                self._toast_id = self.after(attente, self.toast.place_forget)
        pas(1)

    def _copier(self, texte):
        self.clipboard_clear()
        self.clipboard_append(texte)

    def _copier_un(self, evt):
        if not self.codes:
            return
        i = self.liste.nearest(evt.y)
        self.liste.selection_clear(0, "end")
        self.liste.selection_set(i)
        self._copier(self.codes[i])
        self._afficher_toast(self.t("copied", code=self.codes[i]))
        self._montrer_billet(i)

    def _tout_copier(self):
        if not self.codes:
            self._afficher_toast(self.t("nothing_copy"), T["erreur"])
            return
        self._copier("\n".join(self.codes))
        self._afficher_toast(self.t("copied_all", n=len(self.codes)))

    def _menu_enregistrer(self):
        menu = tk.Menu(self, tearoff=0, bg=T["carte"], fg=T["texte"], activebackground="#16213A",
                       activeforeground=T["primaire_survol"], font=self.polices["normal"], borderwidth=1)
        for cle, format_fichier in (("save_txt", "txt"), ("save_csv", "csv"), ("save_zip", "zip")):
            menu.add_command(label=self.t(cle), command=lambda f=format_fichier: self._enregistrer(f))
        b = self.btn_enregistrer
        menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height() + 2)

    def _demander_fichier(self, nom, extension, cle_type):
        return filedialog.asksaveasfilename(parent=self, defaultextension=extension, initialfile=nom,
                                            filetypes=[(cd.texte(cle_type, self.lang), "*" + extension)])

    def _enregistrer(self, format_fichier):
        if not self.codes:
            self._afficher_toast(self.t("nothing_save"), T["erreur"])
            return
        nom, cle = {"txt": ("codes.txt", "file_text"), "csv": ("codes.csv", "file_csv"),
                    "zip": ("qr-codes.zip", "file_zip")}[format_fichier]
        chemin = self._demander_fichier(nom, nom[nom.rfind("."):], cle)
        if not chemin:
            return
        liste = list(self.codes)

        def ecrire():
            if format_fichier == "txt":
                with open(chemin, "w", encoding="utf-8") as f:
                    f.write("\n".join(liste) + "\n")
            elif format_fichier == "csv":
                cd.ecrire_csv(liste, chemin, self.lang)
            else:
                cd.qr_zip(liste, chemin)
        self._ecrire_en_fond(ecrire, chemin)

    def _ecrire_en_fond(self, ecrire, chemin):
        def travail():
            try:
                ecrire()
                self.file.put(("ecrit", os.path.basename(chemin), None))
            except (OSError, ValueError) as e:
                self.file.put(("echec_ecriture", getattr(e, "strerror", None) or str(e), None))
        threading.Thread(target=travail, daemon=True).start()

    def _enregistrer_png(self, code):
        chemin = self._demander_fichier(cd.nom_fichier_qr(code), ".png", "file_png")
        if chemin:
            self._ecrire_en_fond(lambda: cd.qr_png(code, chemin), chemin)

    def _vider_registre(self):
        if not messagebox.askyesno("ChaosDigits", cd.texte("confirm_clear", self.lang), parent=self):
            return
        try:
            cd.vider_registre()
        except Exception as e:
            self._afficher_toast(self._aff(str(e)), T["erreur"])
            return
        self._afficher_toast(self.t("registry_cleared"))

    def _verifier(self):
        texte = self.verif.get().strip()
        if not texte:
            self.resultat_verif.configure(text="")
            return
        valide = cd.verify(texte, "chiffres" if self.genre == "memorable" else self.alphabet)
        self.resultat_verif.configure(text=self.t("valid" if valide else "invalid"),
                                      text_color=T["succes"] if valide else T["erreur"])

    def _liste_defilee(self, debut, fin):
        self.barre.set(debut, fin)
        self.liste_qr.yview_moveto(debut)

    def _defiler_vers(self, *args):
        self.liste.yview(*args)
        self.liste_qr.yview(*args)

    def _defiler(self, pas):
        self.liste.yview_scroll(pas, "units")
        return "break"

    def _molette_liste(self, evt):
        self._molette(evt)
        return self._defiler(-3 if evt.delta > 0 else 3)

    def _mouvement(self, evt):
        pos = (evt.x_root, evt.y_root)
        if pos != self._derniere_pos:
            self._derniere_pos = pos
            self.hist_souris.append((time.perf_counter_ns(), pos[0], pos[1]))

    def _suivi_passif(self):
        t = time.perf_counter_ns()
        try:
            pos = self.winfo_pointerxy()
        except tk.TclError:
            pos = None
        if pos is not None and pos != self._derniere_pos:
            self._derniere_pos = pos
            self.hist_souris.append((t, pos[0], pos[1]))
        limite = t - 6_000_000_000
        for h in (self.hist_souris, self.hist_molette, self.hist_touches):
            while h and h[0][0] < limite:
                h.popleft()
        self.after(50, self._suivi_passif)

    def _touche_pressee(self, evt):
        if evt.keycode not in self._appuyees:
            self._appuyees[evt.keycode] = time.perf_counter_ns()

    def _touche_relachee(self, evt):
        t0 = self._appuyees.pop(evt.keycode, None)
        if t0 is not None:
            self.hist_touches.append((t0, time.perf_counter_ns() - t0))

    def _molette(self, evt):
        self.hist_molette.append((time.perf_counter_ns(), evt.delta))

    def _recolter(self):
        if self.recolte_en_cours:
            return
        cles = [c for c, v in self.vars.items() if v.get()]
        limite = time.perf_counter_ns() - 5_000_000_000
        ctx = cd.Contexte(souris=[e for e in self.hist_souris if e[0] >= limite], pos=self._derniere_pos,
                          molette=[e for e in self.hist_molette if e[0] >= limite],
                          touches=[e for e in self.hist_touches if e[0] >= limite])
        self.recolte_en_cours = True
        for cle in self.vars:
            self._statut(cle, "attente")
        threading.Thread(target=self._travail, args=(cles, ctx), daemon=True).start()

    def _travail(self, cles, ctx):
        try:
            graine, resultats = cd.recolter(cles, ctx, lambda *m: self.file.put(m))
            cd.ensemencer(graine)
            self.file.put(("tout", graine, resultats))
        except Exception as e:
            self.file.put(("erreur", str(e), None))

    def _lire_file(self):
        try:
            while True:
                quoi, a, b = self.file.get_nowait()
                if quoi == "debut":
                    self._statut(a, None)
                elif quoi == "fin":
                    self._statut(a, b)
                elif quoi == "tout":
                    self._fin_recolte(a, b)
                elif quoi == "ecrit":
                    self._afficher_toast(self.t("saved", file=a))
                elif quoi == "echec_ecriture":
                    self._afficher_toast(self.t("save_failed", error=a), T["erreur"])
                else:
                    self.recolte_en_cours = False
                    self._pret()
        except queue.Empty:
            pass
        self.after(40, self._lire_file)

    def _pret(self):
        if self.etat_texte[0] == "preparing":
            self.etat_texte = ("ready_start", {}, T["succes"])
            self._maj_etat()

    def _fin_recolte(self, graine, resultats):
        self.recolte_en_cours = False
        self._pret()
        ok = sum(1 for r in resultats.values() if r[0] == "ok")
        self.bilan_valeurs = (ok, len(resultats), len(graine), all(b < 128 for b in graine))
        self._traduire_details()
