# -*- coding: utf-8 -*-
import math
import random
import time
import tkinter.font as tkfont
from collections import deque

from .theme import GLYPHES_POISSON, MONO, POISSONS, THEMES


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

    def __init__(self, toile, quand_lent, theme, haut):
        self.toile = toile
        self.quand_lent = quand_lent
        self.couleurs, self.teintes = THEMES[theme], POISSONS[theme]
        self.police = tkfont.Font(family=MONO, size=10)
        self.cw = max(6, self.police.measure("M"))
        self.ch = self.police.metrics("linespace") + 2
        self.k = self.ch / self.cw
        self.cols = self.rows = 0
        self.haut = math.ceil(haut / self.ch)
        self.mode = "aucun"
        self.poissons, self.bulles = [], []
        self.avant, self.items, self.libres = {}, {}, []
        self.rects, self.masque = [], bytearray()
        self.temps, self.lents, self.lent_depuis, self.images = 0.0, 0, 0.0, 0
        self.actif, self.apres, self.minuteur_taille = False, None, None
        self.derniere = time.perf_counter()
        self.couts = deque(maxlen=60)
        toile.bind("<Configure>", self._taille_changee, add="+")

    def _fond(self, c, r):
        if c % 16 == 0 and r % 8 == 0:
            return "+", self.couleurs["grille_forte"]
        if c % 4 == 0 and r % 2 == 0:
            return "·", self.couleurs["grille"]
        return None

    def colorer(self, theme):
        self.couleurs, self.teintes = THEMES[theme], POISSONS[theme]
        self._calculer_masque()
        if self.mode != "aucun":
            self.rendu(0)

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
            x = min(max(f.x, 2), cols - 2)
            y = min(max(f.y, (self.haut + 2) * self.k), (rows - 2) * self.k)
            f.trace = [(tx + x - f.x, ty + y - f.y) for tx, ty in f.trace]
            f.x, f.y = x, y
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
        self.actif, self.lents = True, 0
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
        self.toile.update_idletasks()
        maintenant = time.perf_counter()
        dt = min(.2, maintenant - self.derniere)
        self.derniere = maintenant
        self.rendu(dt)
        self.toile.update_idletasks()
        self.images += 1
        cout = (time.perf_counter() - maintenant) * 1000
        self.couts.append(cout)
        if cout > 40 and not self.minuteur_taille:
            if not self.lents:
                self.lent_depuis = maintenant
            self.lents += 1
            if self.lents >= 3 and maintenant - self.lent_depuis >= 1 and self.mode == "complets":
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
        f.y = max(f.y + math.sin(f.a) * v * dt, (self.haut + 1.7) * k)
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
        etats, cases, couleurs = {}, {}, self.couleurs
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
                    etats[r * cols + c] = (glyphe, couleurs["bulle_douce" if glyphe == "·" else "bulle"], couleurs["fond"])
            self.bulles = restantes
        for f in self.poissons:
            self._poser(cases, f)
        glyphes = GLYPHES_POISSON
        for cle, (niveau, couleur) in cases.items():
            fonds, devants = self.teintes[couleur]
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
