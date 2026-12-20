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
from tkinter import filedialog

import customtkinter as ctk

import chaosdigits as cd

T = cd.THEME
PRESETS = cd.PRESETS
TYPES = {"Chiffres": "chiffres", "Lettres": "lettres", "Lettres + chiffres": "alnum"}
NOMS_TYPES = {v: k for k, v in TYPES.items()}
NOMS_EFFETS = {"Complets": "complets", "Légers": "legers", "Aucun": "aucun"}
MAX_CODES = cd.MAX_CODES_INTERFACE
MONO = {"win32": "Consolas", "darwin": "Menlo"}.get(sys.platform, "DejaVu Sans Mono")
CASCADE = ["#24324F", "#3E5273", "#7D90AE", "#B8C6DA", T["texte"]]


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
        self.sources = cd.sources_du_systeme()
        recommande = cd.profil_recommande()
        self.vars = {s[0]: tk.BooleanVar(self, value=s[0] in recommande) for s in self.sources}
        self.statuts = {}
        self.file = queue.Queue()
        self.recolte_en_cours = False
        self.codes = []
        self.hist_souris, self.hist_molette, self.hist_touches = deque(), deque(), deque()
        self._derniere_pos, self._appuyees = None, {}
        self._toast_id = None
        self._details_construits = False
        self._anime_details = False
        self._delta_details = 0
        self._survol_generer = False
        self._focus = True
        self._phase_pouls = 0.0
        self.mono = ctk.CTkFont(family=MONO, size=16)

        self.toile = tk.Canvas(self, bg=T["fond"], highlightthickness=0, borderwidth=0)
        self.toile.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.lower(self.toile)
        self.aquarium = Aquarium(self.toile, self._trop_lent)
        self._construire()
        self.bind_all("<KeyPress>", self._touche_pressee, add="+")
        self.bind_all("<KeyRelease>", self._touche_relachee, add="+")
        self.bind_all("<MouseWheel>", self._molette, add="+")
        self.bind("<FocusIn>", self._focus_change, add="+")
        self.bind("<FocusOut>", self._focus_change, add="+")
        self.bind("<Unmap>", self._focus_change, add="+")
        self.bind("<Map>", self._focus_change, add="+")
        self._appliquer_preset(PRESETS[1])
        self._suivi_passif()
        self._lire_file()
        self.after(1, self._demarrer_effets)
        self.after(50, self._recolter)
        self.after(400, self._construire_details)

    def report_callback_exception(self, exc, val, tb):
        try:
            self._afficher(f"Petit souci interne ({exc.__name__}) : réessaie.", T["erreur"])
        except Exception:
            pass

    def _carte(self, **options):
        return ctk.CTkFrame(self, fg_color=T["carte"], border_color=T["bordure"], border_width=1, corner_radius=14,
                            bg_color=T["fond"], **options)

    def _bouton(self, parent, texte, commande, **options):
        reglages = dict(fg_color=T["champ"], hover_color="#16213A", border_color=T["bordure"], border_width=1,
                        text_color=T["texte"], corner_radius=9, height=34)
        reglages.update(options)
        b = ctk.CTkButton(parent, text=texte, command=commande, **reglages)
        b.bind("<Enter>", lambda _e: b.configure(border_color=T["primaire"]), add="+")
        b.bind("<Leave>", lambda _e: b.configure(border_color=getattr(b, "_bordure_repos", T["bordure"])), add="+")
        return b

    def _construire(self):
        self.grid_columnconfigure(0, weight=1, minsize=24)
        self.grid_columnconfigure(2, weight=1, minsize=24)
        self.grid_rowconfigure(0, minsize=78)
        self.grid_rowconfigure(5, weight=1, minsize=150)

        self.toile.create_text(0, 0, text="Chaos", anchor="nw", fill=T["texte"], font=(MONO, 22, "bold"),
                               tags=("titre", "titre_a"))
        self.toile.create_text(0, 0, text="Digits", anchor="nw", fill=T["primaire"], font=(MONO, 22, "bold"),
                               tags=("titre", "titre_b"))
        self.toile.create_text(0, 0, text="Des codes uniques, vraiment aléatoires. Tout reste sur cet ordinateur.",
                               anchor="nw", fill=T["texte_doux"], font=("TkDefaultFont", 10), tags=("titre", "titre_c"))

        haut = self._carte()
        haut.grid(row=1, column=1, sticky="ew", pady=(0, 10))
        haut.grid_columnconfigure(1, weight=1)
        presets = ctk.CTkFrame(haut, fg_color="transparent")
        presets.grid(row=0, column=0, columnspan=3, sticky="ew", padx=14, pady=(14, 8))
        self.boutons_presets = []
        for i, preset in enumerate(PRESETS):
            presets.grid_columnconfigure(i, weight=1, uniform="p")
            b = self._bouton(presets, preset[0], lambda p=preset: self._appliquer_preset(p), height=50, width=128,
                             corner_radius=12, font=ctk.CTkFont(size=14, weight="bold"))
            b.grid(row=0, column=i, sticky="ew", padx=4)
            self.boutons_presets.append(b)

        ctk.CTkLabel(haut, text="Motif", text_color=T["texte_doux"]).grid(row=1, column=0, sticky="w",
                                                                          padx=(18, 10), pady=6)
        self.motif = ctk.CTkEntry(haut, font=self.mono, fg_color=T["champ"], border_color=T["bordure"],
                                  text_color=T["texte"], corner_radius=9, height=38)
        self.motif.grid(row=1, column=1, sticky="ew", pady=6)
        self.motif.bind("<KeyRelease>", lambda _e: self._reglage_change(), add="+")
        self.motif.bind("<Return>", lambda _e: self.generer(), add="+")
        self.apercu = ctk.CTkLabel(haut, text="", width=230, anchor="w", text_color=T["texte_doux"],
                                   font=ctk.CTkFont(family=MONO, size=14))
        self.apercu.grid(row=1, column=2, sticky="w", padx=14, pady=6)
        ctk.CTkLabel(haut, text="Caractères", text_color=T["texte_doux"]).grid(row=2, column=0, sticky="w",
                                                                               padx=(18, 10), pady=6)
        self.type = ctk.CTkSegmentedButton(haut, values=list(TYPES), command=lambda _v: self._reglage_change(),
                                           fg_color=T["champ"], selected_color=T["secondaire"],
                                           selected_hover_color="#7C4DEB", unselected_color=T["champ"],
                                           unselected_hover_color="#16213A", text_color=T["texte"])
        self.type.grid(row=2, column=1, columnspan=2, sticky="w", pady=6)
        ctk.CTkLabel(haut, text="Combien", text_color=T["texte_doux"]).grid(row=3, column=0, sticky="w",
                                                                            padx=(18, 10), pady=(6, 16))
        ligne = ctk.CTkFrame(haut, fg_color="transparent")
        ligne.grid(row=3, column=1, columnspan=2, sticky="ew", pady=(6, 16), padx=(0, 18))
        ligne.grid_columnconfigure(1, weight=1)
        self.nombre = ctk.CTkEntry(ligne, width=80, justify="center", fg_color=T["champ"], border_color=T["bordure"],
                                   text_color=T["texte"], corner_radius=9)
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

        self.bouton = ctk.CTkButton(self, text="Générer", height=62, corner_radius=12, bg_color=T["fond"],
                                    fg_color=T["primaire"], hover_color=T["primaire_survol"],
                                    text_color=T["sur_primaire"], font=ctk.CTkFont(size=22, weight="bold"),
                                    command=self.generer)
        self.bouton.grid(row=2, column=1, sticky="ew", pady=(0, 10))
        self.bouton.bind("<Enter>", lambda _e: self._survol(True), add="+")
        self.bouton.bind("<Leave>", lambda _e: self._survol(False), add="+")

        resultats = self._carte()
        resultats.grid(row=5, column=1, sticky="nsew", pady=(0, 10))
        resultats.grid_columnconfigure(0, weight=1)
        resultats.grid_rowconfigure(1, weight=1)
        tete = ctk.CTkFrame(resultats, fg_color="transparent")
        tete.grid(row=0, column=0, columnspan=2, sticky="ew", padx=14, pady=(12, 6))
        tete.grid_columnconfigure(0, weight=1)
        self.etat = ctk.CTkLabel(tete, text="Préparation…", text_color=T["orange"], anchor="w")
        self.etat.grid(row=0, column=0, sticky="w")
        self._bouton(tete, "Tout copier", self._tout_copier, width=110).grid(row=0, column=1, padx=(8, 0))
        self._bouton(tete, "Enregistrer .txt", self._enregistrer, width=130).grid(row=0, column=2, padx=(8, 0))
        self.btn_details = self._bouton(tete, "Détails ▸", self._basculer_details, width=96)
        self.btn_details.grid(row=0, column=3, padx=(8, 0))
        self.liste = tk.Listbox(resultats, activestyle="none", borderwidth=0, highlightthickness=0,
                                bg=T["carte"], fg=T["texte"], selectbackground="#123B4A",
                                selectforeground=T["primaire_survol"], font=(MONO, 14), cursor="hand2", height=8)
        self.liste.grid(row=1, column=0, sticky="nsew", padx=(16, 0), pady=(0, 12))
        barre = ctk.CTkScrollbar(resultats, command=self.liste.yview, button_color=T["bordure"],
                                 button_hover_color=T["secondaire"], fg_color=T["carte"])
        barre.grid(row=1, column=1, sticky="ns", pady=(0, 12), padx=(0, 6))
        self.liste.configure(yscrollcommand=barre.set)
        self.liste.bind("<ButtonRelease-1>", self._copier_un)
        self.liste.bind("<MouseWheel>", self._molette_liste)
        self.liste.bind("<Button-4>", lambda _e: self._defiler(-3))
        self.liste.bind("<Button-5>", lambda _e: self._defiler(3))

        self.toast = ctk.CTkLabel(self, text="", fg_color=T["carte"], corner_radius=10, text_color=T["succes"],
                                  bg_color=T["fond"], height=36, font=ctk.CTkFont(size=14))

        self.details = self._carte()
        self.details.grid_columnconfigure(0, weight=1)
        self.cartes = [haut, self.bouton, resultats, self.details]
        self._minuteur_masque = None
        self.bind("<Configure>", self._disposition_changee, add="+")

    def _disposition_changee(self, _evt=None):
        if self._minuteur_masque:
            self.after_cancel(self._minuteur_masque)
        self._minuteur_masque = self.after(120, self._placer_titre)

    def _placer_titre(self, _evt=None):
        self._minuteur_masque = None
        x = self.bouton.winfo_x()
        if x <= 0:
            return
        self.aquarium.definir_masque([(w.winfo_x(), w.winfo_y(), w.winfo_x() + w.winfo_width(),
                                       w.winfo_y() + w.winfo_height()) for w in self.cartes if w.winfo_ismapped()])
        self.toile.coords("titre_a", x + 2, 20)
        bbox = self.toile.bbox("titre_a")
        self.toile.coords("titre_b", bbox[2] if bbox else x + 80, 20)
        self.toile.coords("titre_c", x + 2, 52)
        self.toile.tag_raise("titre")

    def _construire_details(self):
        if self._details_construits:
            return
        self._details_construits = True
        ligne = ctk.CTkFrame(self.details, fg_color="transparent")
        ligne.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
        ctk.CTkLabel(ligne, text="Effets", text_color=T["texte_doux"]).pack(side="left", padx=(4, 10))
        self.choix_effets = ctk.CTkSegmentedButton(ligne, values=list(NOMS_EFFETS), command=self._effets_choisis,
                                                   fg_color=T["champ"], selected_color=T["secondaire"],
                                                   selected_hover_color="#7C4DEB", unselected_color=T["champ"],
                                                   unselected_hover_color="#16213A", text_color=T["texte"])
        self.choix_effets.set({v: k for k, v in NOMS_EFFETS.items()}[self.effets])
        self.choix_effets.pack(side="left")
        if self.effets_forces:
            self.choix_effets.configure(state="disabled")
            ctk.CTkLabel(ligne, text="désactivés par --no-effects ou CHAOSDIGITS_EFFECTS=off",
                         text_color=T["texte_doux"]).pack(side="left", padx=10)
        for texte, action in (("Tout décocher", lambda: self._cocher(lambda c: False)),
                              ("Recommandé", lambda: self._cocher(lambda c: c in cd.profil_recommande())),
                              ("Tout cocher", lambda: self._cocher(lambda c: True))):
            self._bouton(ligne, texte, action, width=110, height=28).pack(side="right", padx=(6, 0))
        self.bilan = ctk.CTkLabel(self.details, text="", text_color=T["texte_doux"], anchor="w", justify="left")
        self.bilan.grid(row=1, column=0, sticky="ew", padx=18)
        corps = ctk.CTkScrollableFrame(self.details, height=240 if self.winfo_screenheight() >= 1000 else 90, fg_color=T["champ"], corner_radius=10,
                                       scrollbar_button_color=T["bordure"],
                                       scrollbar_button_hover_color=T["secondaire"])
        corps.grid(row=2, column=0, sticky="ew", padx=14, pady=(4, 14))
        corps.grid_columnconfigure(0, weight=1)
        r = 0
        for cat in cd.CATEGORIES:
            sources = [s for s in self.sources if s[1] == cat]
            if not sources:
                continue
            ctk.CTkLabel(corps, text=cat, text_color=T["secondaire"], font=ctk.CTkFont(size=13, weight="bold")
                         ).grid(row=r, column=0, columnspan=2, sticky="w", padx=6, pady=(8, 2))
            r += 1
            for s in sources:
                ctk.CTkCheckBox(corps, text=s[2], variable=self.vars[s[0]], checkbox_width=18, checkbox_height=18,
                                fg_color=T["primaire"], hover_color=T["primaire_survol"], border_color=T["bordure"],
                                checkmark_color=T["sur_primaire"], text_color=T["texte"]
                                ).grid(row=r, column=0, sticky="w", padx=14, pady=2)
                lbl = ctk.CTkLabel(corps, text="", width=110, anchor="e")
                lbl.grid(row=r, column=1, sticky="e", padx=8)
                self.statuts[s[0]] = lbl
                r += 1
        self._statuts_initiaux()
        for cle, res in getattr(self, "_derniers_resultats", {}).items():
            self._statut(cle, res)

    def _demarrer_effets(self):
        self._placer_titre()
        self.aquarium.appliquer(self.effets)
        self._pouls()

    def _effets_choisis(self, nom):
        self.effets = NOMS_EFFETS[nom]
        self.preferences["effets"] = self.effets
        ecrire_config(self.preferences)
        self.aquarium.appliquer(self.effets)
        if self._focus is False:
            self.aquarium.arreter()

    def _trop_lent(self):
        self.effets = "legers"
        if self._details_construits:
            self.choix_effets.set("Légers")
        self.aquarium.appliquer("legers")
        self._afficher_toast("Effets passés en Légers pour rester fluide.", T["texte_doux"])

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

    def _basculer_details(self):
        if self._anime_details:
            return
        self._construire_details()
        largeur, hauteur = self.winfo_width(), self.winfo_height()
        if self.details.winfo_ismapped():
            delta = -self._delta_details
            self.btn_details.configure(text="Détails ▸")
            fin = self.details.grid_remove
        else:
            self.details.grid(row=6, column=1, sticky="ew", pady=(0, 14))
            self.btn_details.configure(text="Détails ▾")
            self.update_idletasks()
            delta = min(self.details.winfo_reqheight() + 14,
                        max(0, self.winfo_screenheight() - 80 - hauteur))
            self._delta_details = delta
            fin = None
        etapes = 1 if self.effets == "aucun" else 5
        self._anime_details = True

        def pas(i):
            tk.Tk.wm_geometry(self, f"{largeur}x{hauteur + round(delta * i / etapes)}")
            if i < etapes:
                self.after(30, pas, i + 1)
            else:
                self._anime_details = False
                if fin:
                    fin()
        pas(1)

    def _cocher(self, regle):
        for cle, v in self.vars.items():
            v.set(regle(cle))

    def _statuts_initiaux(self):
        for cle, lbl in self.statuts.items():
            actif = self.vars[cle].get()
            lbl.configure(text="· en attente" if actif else "— désactivée",
                          text_color=T["texte_doux"] if actif else "#4A5A78")

    def _statut(self, cle, res):
        lbl = self.statuts.get(cle)
        if lbl is None:
            return
        if res is None:
            lbl.configure(text="lecture…", text_color=T["orange"])
        else:
            ok = res[0] == "ok"
            lbl.configure(text="OK" if ok else "Échec", text_color=T["succes"] if ok else T["erreur"])

    def _appliquer_preset(self, preset):
        self.motif.delete(0, "end")
        self.motif.insert(0, preset[1])
        self.type.set(NOMS_TYPES[preset[2]])
        self._reglage_change()

    def _alphabet(self):
        return TYPES.get(self.type.get(), "alnum")

    def _reglage_change(self):
        motif, alphabet = self.motif.get(), self._alphabet()
        for b, p in zip(self.boutons_presets, PRESETS):
            actif = (p[1], p[2]) == (motif, alphabet)
            b._bordure_repos = T["primaire"] if actif else T["bordure"]
            b.configure(fg_color="#0E2633" if actif else T["carte"], border_color=b._bordure_repos,
                        text_color=T["primaire_survol"] if actif else T["texte"])
        try:
            self.apercu.configure(text=f"→ {cd.code(motif, alphabet)}", text_color=T["texte_doux"])
        except (TypeError, ValueError) as e:
            self.apercu.configure(text=str(e), text_color=T["erreur"])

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
            self._afficher_toast(f"Combien de codes : écris un nombre entre 1 et {MAX_CODES}.", T["erreur"])
            return
        try:
            self.codes = cd.codes(self.motif.get(), n, self._alphabet())
        except (TypeError, ValueError) as e:
            self._afficher_toast(str(e), T["erreur"])
            return
        self.liste.delete(0, "end")
        self.liste.insert("end", *self.codes)
        if self.effets != "aucun":
            self._cascade(0, min(len(self.codes), 30))
        self.etat.configure(text=f"{n} code{'s' if n > 1 else ''} prêt{'s' if n > 1 else ''}. "
                                 "Clique sur un code pour le copier.", text_color=T["texte_doux"])
        self._recolter()

    def _cascade(self, etape, visibles):
        for i in range(visibles):
            niveau = max(0, min(len(CASCADE) - 1, etape - i // 8))
            self.liste.itemconfigure(i, fg=CASCADE[niveau])
        if etape < len(CASCADE) - 1 + (visibles - 1) // 8:
            self.after(15, self._cascade, etape + 1, visibles)

    def _afficher(self, texte, couleur):
        self._afficher_toast(texte, couleur)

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
        self._copier(self.liste.get(i))
        self._afficher_toast(f"Copié ! {self.liste.get(i)}")

    def _tout_copier(self):
        if not self.codes:
            self._afficher_toast("Rien à copier : clique d'abord sur Générer.", T["erreur"])
            return
        self._copier("\n".join(self.codes))
        self._afficher_toast(f"Copié ! ({len(self.codes)} codes)")

    def _enregistrer(self):
        if not self.codes:
            self._afficher_toast("Rien à enregistrer : clique d'abord sur Générer.", T["erreur"])
            return
        chemin = filedialog.asksaveasfilename(parent=self, defaultextension=".txt", initialfile="codes.txt",
                                              filetypes=[("Fichier texte", "*.txt")])
        if not chemin:
            return
        try:
            with open(chemin, "w", encoding="utf-8") as f:
                f.write("\n".join(self.codes) + "\n")
        except OSError as e:
            self._afficher_toast(f"Impossible d'enregistrer : {e.strerror}.", T["erreur"])
            return
        self._afficher_toast(f"Enregistré : {os.path.basename(chemin)}")

    def _defiler(self, pas):
        self.liste.yview_scroll(pas, "units")
        return "break"

    def _molette_liste(self, evt):
        self._molette(evt)
        return self._defiler(-3 if evt.delta > 0 else 3)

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
        self.after(10, self._suivi_passif)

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
        self._statuts_initiaux()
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
                else:
                    self.recolte_en_cours = False
                    self._pret()
        except queue.Empty:
            pass
        self.after(40, self._lire_file)

    def _pret(self):
        if self.etat.cget("text").startswith("Préparation"):
            self.etat.configure(text="Prêt. Choisis un modèle puis clique sur Générer.", text_color=T["succes"])

    def _fin_recolte(self, graine, resultats):
        self.recolte_en_cours = False
        self._derniers_resultats = resultats
        self._pret()
        ok = sum(1 for r in resultats.values() if r[0] == "ok")
        ascii_ok = "oui" if all(b < 128 for b in graine) else "NON"
        if self._details_construits:
            self.bilan.configure(text=f"Dernière récolte : {ok} OK / {len(resultats) - ok} échec(s) sur "
                                      f"{len(resultats)} sources cochées · graine de {len(graine)} octets ASCII "
                                      f"(tous < 128 : {ascii_ok}) + os.urandom")
