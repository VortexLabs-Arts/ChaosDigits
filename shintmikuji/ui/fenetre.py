# -*- coding: utf-8 -*-
import contextlib
import json
import os
import queue
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from collections import deque
from tkinter import filedialog, messagebox

import customtkinter as ctk

import shintmikuji as cd
from shintmikuji.core import LONGUEURS, SEPARATEURS
from shintmikuji.registry import ANCIEN_NOM, NOM, dossier_donnees, reprendre_ancien_registre, retirer

from .aquarium import Aquarium
from .theme import (CASCADE, CHOIX_THEME, EFFETS as NOMS_EFFETS, ICONE, MAX_CODES_INTERFACE, MONO, PRESET_DEFAUT, PRESETS,
                    THEME as T, THEMES)

TYPES = (("type_digits", "chiffres"), ("type_letters", "lettres"), ("type_alnum", "alnum"))
THEMES_AFFICHES = (("theme_system", "systeme"), ("theme_light", "clair"), ("theme_dark", "sombre"))
EFFETS = (("eff_full", "complets"), ("eff_light", "legers"), ("eff_none", "aucun"))
MAX_CODES = MAX_CODES_INTERFACE
MARGE_ECRAN, BARRE_TACHES = 90, 48
PERIODE_THEME = 3000
HAUTEUR_TITRE, MARGE_LISTE, COTE_BILLET, HAUTEUR_CAPTEURS = 78, 12, 190, 200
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
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    return os.path.join(base, nom)


def fichier_config(nom=NOM):
    if sys.platform in ("win32", "darwin"):
        return os.path.join(dossier_donnees(nom), "config.json")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, nom.lower(), "config.json")


def _lire_reglages(chemin):
    try:
        with open(chemin, encoding="utf-8") as f:
            donnees = json.load(f)
        return donnees if isinstance(donnees, dict) else None
    except (OSError, ValueError):
        return None


def lire_config():
    config, anciens = _lire_reglages(fichier_config()) or {}, _lire_reglages(fichier_config(ANCIEN_NOM))
    if anciens is not None:
        config = {**anciens, **config}
        if ecrire_config(config):
            with contextlib.suppress(OSError):
                retirer(fichier_config(ANCIEN_NOM))
    return config


def ecrire_config(donnees):
    chemin = fichier_config()
    try:
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin + ".tmp", "w", encoding="utf-8") as f:
            json.dump(donnees, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(chemin + ".tmp", chemin)
    except OSError:
        return False
    return True


def icone_de():
    img = tk.PhotoImage(width=32, height=32)
    img.put(ICONE["bord"], to=(2, 2, 30, 30))
    img.put(ICONE["face"], to=(3, 3, 29, 29))
    for x, y in ((9, 9), (23, 9), (16, 16), (9, 23), (23, 23)):
        img.put(ICONE["point"], to=(x - 3, y - 3, x + 3, y + 3))
    return img


class Segments(ctk.CTkSegmentedButton):

    def _unselect_button_by_value(self, value):
        super()._unselect_button_by_value(value)
        if value in self._buttons_dict:
            self._buttons_dict[value].configure(border_color=T["ligne"])

    def _select_button_by_value(self, value):
        super()._select_button_by_value(value)
        self._buttons_dict[value].configure(border_color=T["accent"])


def theme_du_systeme():
    return "sombre" if ctk.AppearanceModeTracker.detect_appearance_mode() else "clair"


class App(ctk.CTk):

    def __init__(self, effets=None):
        self.preferences = lire_config()
        choix = self.preferences.get("theme")
        self.choix_theme = choix if choix in CHOIX_THEME else "systeme"
        self.theme = theme_du_systeme() if self.choix_theme == "systeme" else self.choix_theme
        ctk.set_appearance_mode("dark" if self.theme == "sombre" else "light")
        super().__init__(fg_color=T["fond"])
        self.title("ShintMikuji")
        z = self._zoom()
        ecran_l, ecran_h = self.winfo_screenwidth(), self.winfo_screenheight()
        largeur, hauteur = min(980, int((ecran_l - 40) / z)), min(860, int((ecran_h - MARGE_ECRAN) / z))
        self.geometry(f"{largeur}x{hauteur}+{max(0, int(ecran_l - largeur * z) // 2)}"
                      f"+{max(0, int(ecran_h - MARGE_ECRAN - hauteur * z) // 2)}")
        self.minsize(min(860, largeur), min(640, hauteur))
        self._icone = None
        try:
            if sys.platform == "win32":
                self.iconbitmap(chemin_ressource(os.path.join("assets", "icon.ico")))
            else:
                self._icone = icone_de()
                self.iconphoto(True, self._icone)
        except tk.TclError:
            pass

        self.effets_forces = effets
        choix = self.preferences.get("effets")
        self.effets = effets or (choix if choix in NOMS_EFFETS else "complets")
        self.x11 = self.tk.call("tk", "windowingsystem") == "x11"
        self._familles = None
        demande = self.preferences.get("langue")
        self.lang, manquante = self._langue_possible(demande if demande in cd.LANGUES else cd.langue_systeme())
        self.police_defaut = ctk.CTkFont().cget("family")
        self.polices = {nom: ctk.CTkFont(size=taille, weight=poids) for nom, (taille, poids) in {
            "normal": (13, "normal"), "petit": (12, "normal"), "gras": (14, "bold"), "titre": (13, "bold"),
            "generer": (22, "bold"), "toast": (14, "normal"), "sous_titre": (round(12 * z), "normal")}.items()}
        self.mono = ctk.CTkFont(family=MONO, size=16)
        self.exemple_police = ctk.CTkFont(family=MONO, size=16, slant="italic")
        self._appliquer_polices()

        self.sources, self.vars = [], {}
        self.var_chaos = tk.BooleanVar(self, value=self.preferences.get("chaos") is True)
        self.zone_chaos = None
        self.var_filtre = tk.BooleanVar(self, value=True)
        self.var_controle = tk.BooleanVar(self, value=False)
        self.var_unique = tk.BooleanVar(self, value=False)
        self.statuts, self.etats_sources = {}, {}
        self.file = queue.Queue()
        self.recolte_en_cours = False
        self.codes, self.selection = [], 0
        self.genre, self.personnalise, self.alphabet = "simple", False, "alnum"
        self.textes = []
        self.etat_texte = ("preparing", {}, T["attention"]) if self.var_chaos.get() else ("ready_start", {}, T["succes"])
        self.bilan_valeurs = None
        self._oublier_gestes()
        self._suivi_actif = False
        self._toast_id = None
        self.details = None
        self.ouvert, self._anime, self._delta = None, False, 0
        self._focus = True
        self.menu_langue = self.fenetre_qr = self._focus_avant = None
        self.anneau = [tk.Frame(self) for _ in range(4)]
        self._minuteur_masque = self._minuteur_cascade = None

        self.toile = tk.Canvas(self, highlightthickness=0, borderwidth=0)
        self.toile.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Misc.lower(self.toile)
        self.aquarium = Aquarium(self.toile, self._trop_lent, self.theme, HAUTEUR_TITRE * z)
        self._construire()
        self._colorer()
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
        self._appliquer_preset(PRESETS[PRESET_DEFAUT])
        self._traduire(depart=True)
        self._lire_file()
        self.after(1, self._demarrer_effets)
        self.after(PERIODE_THEME, self._suivre_systeme)
        if self.var_chaos.get():
            self.after(50, self._activer_chaos)
        threading.Thread(target=self._reprendre_registre, daemon=True).start()
        if manquante:
            self.after(400, lambda: self._afficher_toast(self._t_en_manque(manquante), T["texte_doux"], 4000))

    def report_callback_exception(self, exc, val, tb):
        try:
            self._afficher_toast(self.t("internal_error", name=exc.__name__), T["erreur"])
        except Exception:
            pass

    def _reprendre_registre(self):
        try:
            reprendre_ancien_registre(self.lang)
        except ValueError as e:
            self.file.put(("registre", str(e), None))

    def _suivre_systeme(self):
        if self.choix_theme == "systeme":
            threading.Thread(target=lambda: self.file.put(("theme", theme_du_systeme(), None)), daemon=True).start()
        self.after(PERIODE_THEME, self._suivre_systeme)

    def _appliquer_theme(self, theme):
        if theme == self.theme:
            return
        self.theme = theme
        ctk.set_appearance_mode("dark" if theme == "sombre" else "light")
        self._colorer()
        self.aquarium.colorer(theme)

    def _colorer(self):
        c = THEMES[self.theme]
        self.toile.configure(bg=c["fond"])
        for etiquette, cle in (("titre_a", "texte"), ("titre_b", "texte_doux"), ("titre_c", "texte_doux")):
            self.toile.itemconfigure(etiquette, fill=c[cle])
        for trait in self.anneau:
            trait.configure(bg=c["accent"])
        self.globe.configure(bg=c["carte"])
        self.globe.itemconfigure("cercle", outline=c["texte_doux"])
        self.globe.itemconfigure("trait", fill=c["texte_doux"])
        for liste, cle in ((self.liste, "texte"), (self.liste_qr, "texte_doux")):
            liste.configure(bg=c["carte"], fg=c[cle], selectbackground=c["survol"], selectforeground=c["accent"])

    def _zoom(self):
        return self._get_window_scaling()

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
        if self.lang != "ar":
            return texte
        return arabe_visuel(texte) if self.x11 else f"\u200f{texte}\u200f"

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
        reglages = dict(fg_color=T["carte"], border_color=T["ligne"], border_width=1, corner_radius=8,
                        bg_color=T["fond"] if parent is None else "transparent")
        reglages.update(options)
        return ctk.CTkFrame(parent or self, **reglages)

    def _bouton(self, parent, cle, commande, **options):
        reglages = dict(fg_color=T["carte"], hover_color=T["survol"], border_color=T["ligne"], border_width=1,
                        text_color=T["texte"], corner_radius=6, height=34, font=self.polices["normal"])
        reglages.update(options)
        b = ctk.CTkButton(parent, text="", command=commande, **reglages)
        self._clavier(b, {"space Return": b.invoke})
        if cle:
            self._lier(b, cle)
        return b

    def _case(self, parent, cle, **options):
        reglages = dict(checkbox_width=18, checkbox_height=18, fg_color=T["accent"],
                        hover_color=T["accent"], border_color=T["bord"], checkmark_color=T["sur_principal"],
                        text_color=T["texte"], font=self.polices["normal"])
        reglages.update(options)
        case = ctk.CTkCheckBox(parent, text="", **reglages)
        self._clavier(case, {"space Return": case.toggle})
        return self._lier(case, cle)

    def _clavier(self, widget, actions):
        tk.Misc.configure(widget, takefocus=1)
        for touches, action in actions.items():
            for touche in touches.split():
                tk.Misc.bind(widget, f"<{touche}>", lambda _e, a=action: (a(), "break")[1])
        tk.Misc.bind(widget, "<FocusIn>", lambda _e: self._entourer(widget), add="+")
        tk.Misc.bind(widget, "<FocusOut>", lambda _e: self._entourer(None), add="+")

    def _entourer(self, widget):
        cotes = ((0, 0, 1, 0), (0, 1, 1, 0), (0, 0, 0, 1), (1, 0, 0, 1))
        for trait, (relx, rely, relw, relh) in zip(self.anneau, cotes):
            trait.place_forget()
            if widget is not None:
                trait.place(in_=widget, relx=relx, rely=rely, relwidth=relw, relheight=relh, x=6 * relx - 4,
                            y=6 * rely - 4, width=8 if relw else 2, height=8 if relh else 2)
                trait.lift()

    def _choix_au_clavier(self, widget, commande):
        def bouger(pas):
            valeurs = widget.cget("values")
            i = valeurs.index(widget.get()) + pas
            if widget.cget("state") != "disabled" and 0 <= i < len(valeurs):
                widget.set(valeurs[i])
                commande(valeurs[i])
        self._clavier(widget, {"Left Up": lambda: bouger(-1), "Right Down": lambda: bouger(1)})
        return widget

    def _segments(self, parent, commande):
        return self._choix_au_clavier(Segments(
            parent, values=["-"], command=commande, corner_radius=6, border_width=1, fg_color=T["ligne"],
            selected_color=T["carte"], selected_hover_color=T["carte"], unselected_color=T["fond"],
            unselected_hover_color=T["survol"], text_color=T["texte"], text_color_disabled=T["texte_doux"],
            font=self.polices["normal"]), commande)

    def _menu_options(self, parent, largeur, commande):
        cadre = ctk.CTkFrame(parent, fg_color=T["carte"], border_color=T["bord"], border_width=1, corner_radius=6)
        menu = ctk.CTkOptionMenu(
            cadre, values=["-"], width=largeur - 4, height=32, corner_radius=4, command=commande, fg_color=T["carte"],
            button_color=T["carte"], button_hover_color=T["survol"], text_color=T["texte"],
            font=self.polices["normal"], dropdown_font=self.polices["normal"], dropdown_fg_color=T["carte"],
            dropdown_hover_color=T["survol"], dropdown_text_color=T["texte"], dynamic_resizing=False)
        menu.pack(padx=2, pady=2)
        return self._choix_au_clavier(menu, commande)

    def _entree(self, parent, **options):
        reglages = dict(fg_color=T["carte"], border_color=T["bord"], border_width=1, text_color=T["texte"],
                        corner_radius=6, height=36)
        reglages.update(options)
        entree = ctk.CTkEntry(parent, **reglages)
        entree.bind("<FocusIn>", lambda _e: self._entourer(entree), add="+")
        entree.bind("<FocusOut>", lambda _e: self._entourer(None), add="+")
        return entree

    def _construire(self):
        self.grid_columnconfigure(0, weight=1, minsize=24)
        self.grid_columnconfigure(2, weight=1, minsize=24)
        self.grid_rowconfigure(0, minsize=round(HAUTEUR_TITRE * self._zoom()))
        self.grid_rowconfigure(5, weight=1, minsize=round(150 * self._zoom()))

        titre = (self.police_defaut, 22, "bold")
        self.toile.create_text(0, 0, text="Shint", anchor="nw", font=titre, tags=("titre", "titre_a"))
        self.toile.create_text(0, 0, text="Mikuji", anchor="nw", font=titre, tags=("titre", "titre_b"))
        self.toile.create_text(0, 0, text="", anchor="nw", font=self.polices["sous_titre"], tags=("titre", "titre_c"))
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
                             font=self.polices["titre"])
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
        self.separateur.master.grid(row=1, column=1, sticky="w", padx=(0, 10))
        self._seps = [(self._nom_sep(x), x) for x in SEPARATEURS]
        self.separateur.configure(values=[n for n, _x in self._seps])
        self.titre_longueur = self._label(self.champs_simples, "length", anchor="w")
        self.titre_longueur.grid(row=0, column=2, sticky="w")
        self.longueur = self._menu_options(self.champs_simples, 76, lambda _v: self._reglage_change())
        self.longueur.configure(values=[str(v) for v in LONGUEURS])
        self.longueur.master.grid(row=1, column=2, sticky="w", padx=(0, 16))
        self.mots = self._menu_options(self.champs_simples, 76, lambda _v: self._reglage_change())
        self.mots.configure(values=["2", "3"])
        self.mots.set("2")
        self._label(self.champs_simples, "example", anchor="w").grid(row=0, column=3, sticky="w")
        self.exemple = ctk.CTkLabel(self.champs_simples, text="", anchor="w", text_color=T["texte_doux"],
                                    font=self.exemple_police, width=260)
        self.exemple.grid(row=1, column=3, sticky="w")

        self.champs_motif = ctk.CTkFrame(champs, fg_color="transparent")
        self.champs_motif.grid_columnconfigure(1, weight=1)
        self._label(self.champs_motif, "pattern", anchor="w").grid(row=0, column=0, sticky="w")
        self.motif = self._entree(self.champs_motif, width=320, font=self.mono)
        self.motif.grid(row=1, column=0, sticky="w", padx=(0, 16))
        self._label(self.champs_motif, "example", anchor="w").grid(row=0, column=1, sticky="w")
        self.exemple_motif = ctk.CTkLabel(self.champs_motif, text="", anchor="w", text_color=T["texte_doux"],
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
                                     command=self._curseur_change, button_color=T["texte"],
                                     button_hover_color=T["principal_survol"], progress_color=T["bord"],
                                     fg_color=T["ligne"])
        self.curseur.set(10)
        self.curseur.grid(row=0, column=1, sticky="ew", padx=(12, 0))

        self.bouton = ctk.CTkButton(self, text="", height=62, corner_radius=6, bg_color=T["fond"],
                                    fg_color=T["texte"], hover_color=T["principal_survol"],
                                    text_color=T["sur_principal"], font=self.polices["generer"],
                                    command=self.generer)
        self._lier(self.bouton, "generate")
        self._clavier(self.bouton, {"space Return": self.bouton.invoke})
        self.bouton.grid(row=2, column=1, sticky="ew", pady=(0, 10))

        resultats = self._carte()
        resultats.grid(row=5, column=1, sticky="nsew", pady=(0, 10))
        resultats.grid_columnconfigure(0, weight=1)
        resultats.grid_rowconfigure(1, weight=1)
        tete = ctk.CTkFrame(resultats, fg_color="transparent")
        tete.grid(row=0, column=0, columnspan=4, sticky="ew", padx=14, pady=(12, 6))
        tete.grid_columnconfigure(0, weight=1)
        self.etat = ctk.CTkLabel(tete, text="", anchor="w", justify="left", font=self.polices["normal"])
        self.etat.grid(row=0, column=0, sticky="ew")
        self.etat.bind("<Configure>", self._ajuster_etat)
        self._bouton(tete, "copy_all", self._tout_copier, width=100).grid(row=0, column=1, padx=(8, 0))
        self.btn_enregistrer = self._bouton(tete, None, self._menu_enregistrer, width=110)
        self.btn_enregistrer.grid(row=0, column=2, padx=(8, 0))
        self.btn_options = self._bouton(tete, None, lambda: self._basculer("options"), width=100)
        self.btn_options.grid(row=0, column=3, padx=(8, 0))
        self.btn_details = self._bouton(tete, None, lambda: self._basculer("details"), width=100)
        self.btn_details.grid(row=0, column=4, padx=(8, 0))
        listes = dict(activestyle="none", borderwidth=0, selectborderwidth=0, highlightthickness=0, cursor="hand2", height=8,
                      exportselection=False)
        self.liste = tk.Listbox(resultats, font=(MONO, 14), **listes)
        self.liste.grid(row=1, column=0, sticky="nsew", padx=(16, 0), pady=(0, MARGE_LISTE))
        self.liste_qr = tk.Listbox(resultats, font=(MONO, 14), width=3, justify="center", **listes)
        self.liste_qr.grid(row=1, column=1, sticky="ns", padx=(4, 0), pady=(0, MARGE_LISTE))
        self.barre = ctk.CTkScrollbar(resultats, command=self._defiler_vers, button_color=T["bord"],
                                      button_hover_color=T["texte_doux"], fg_color=T["carte"])
        self.barre.grid(row=1, column=2, sticky="ns", pady=(0, MARGE_LISTE), padx=(0, 6))
        self._ligne = tkfont.Font(font=(MONO, 14)).metrics("linespace") + 1
        self._reste = self._place = 0
        self.liste.bind("<Configure>", self._lignes_entieres)
        self.liste.configure(yscrollcommand=self._liste_defilee)
        self.liste_qr.configure(yscrollcommand=lambda debut, _fin: self.liste.yview_moveto(debut))
        for lb, action in ((self.liste, self._copier_un), (self.liste_qr, self._ouvrir_qr)):
            lb.bind("<ButtonRelease-1>", lambda e, lb=lb, action=action: action(lb.nearest(e.y)))
            self._clavier(lb, {"space Return": lambda lb=lb, action=action: action(lb.index("active"))})
            lb.bind("<FocusIn>", lambda _e, lb=lb: lb.curselection() or lb.selection_set("active"), add="+")
            lb.bind("<MouseWheel>", self._molette_liste)
            lb.bind("<Button-4>", lambda _e: self._defiler(-3))
            lb.bind("<Button-5>", lambda _e: self._defiler(3))
        self.billet = ctk.CTkFrame(resultats, fg_color="transparent")
        self.billet_toile = tk.Canvas(self.billet, bg="#FFFFFF", highlightthickness=0)
        self.billet_toile.pack()
        self.billet_code = ctk.CTkLabel(self.billet, text="", font=ctk.CTkFont(family=MONO, size=12),
                                        text_color=T["texte"], wraplength=COTE_BILLET)
        self.billet_code.pack()
        self._bouton(self.billet, "save_png", lambda: self._enregistrer_png(self.codes[self.selection]),
                     width=150, height=30).pack(pady=(6, 0))

        self.cadre_toast = self._carte(border_color=T["bord"])
        self.toast = ctk.CTkLabel(self.cadre_toast, text="", height=32, font=self.polices["toast"], wraplength=780)
        self.toast.pack(padx=8, pady=2)
        self._construire_options()
        self.cartes = [haut, self.bouton, resultats]
        self.bind("<Configure>", self._disposition_changee, add="+")

    def _construire_langue(self):
        self.btn_langue = ctk.CTkFrame(self, fg_color=T["carte"], border_color=T["ligne"], border_width=1,
                                       corner_radius=6, bg_color=T["fond"], height=38)
        self.globe = globe = tk.Canvas(self.btn_langue, width=22, height=22, highlightthickness=0)
        globe.create_oval(2, 2, 20, 20, width=1.6, tags="cercle")
        globe.create_oval(7, 2, 15, 20, width=1.4, tags="cercle")
        for trait in ((3, 8, 19, 8), (3, 14, 19, 14), (11, 2, 11, 20)):
            globe.create_line(*trait, width=1.4, tags="trait")
        globe.pack(side="left", padx=(10, 5), pady=7)
        self.code_langue = ctk.CTkLabel(self.btn_langue, text="EN", text_color=T["texte"], width=24,
                                        font=ctk.CTkFont(size=13, weight="bold"))
        self.code_langue.pack(side="left", padx=(0, 12))
        for w in (self.btn_langue, globe, self.code_langue):
            w.bind("<Button-1>", lambda _e: self._basculer_menu_langue(), add="+")
            w.bind("<Enter>", lambda _e: self.btn_langue.configure(border_color=T["bord"]), add="+")
            w.bind("<Leave>", lambda _e: self.btn_langue.configure(border_color=T["ligne"]), add="+")
            w.configure(cursor="hand2")
        self._clavier(self.btn_langue, {"space Return": self._basculer_menu_langue})

    def _construire_options(self):
        self.options = self._carte()
        self.options.grid_columnconfigure(1, weight=1)
        r = 0
        for var, cle in ((self.var_filtre, "opt_filter"), (self.var_controle, "opt_check"),
                         (self.var_unique, "opt_unique")):
            case = self._case(self.options, cle, variable=var, command=self._reglage_change)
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
                                        hover_color=T["carte"], text_color=T["accent"], anchor="w", height=26,
                                        font=ctk.CTkFont(size=13, underline=True), cursor="hand2")
        self._clavier(self.lien_motif, {"space Return": self.lien_motif.invoke})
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
            self._label(self.details, "effects_forced", anchor="w").grid(row=1, column=0, sticky="ew", padx=18)
        self._label(ligne, "theme").pack(side="left", padx=(24, 10))
        self.segments_theme = self._segments(ligne, self._theme_choisi)
        self.segments_theme.pack(side="left")
        case = self._case(self.details, "chaos_mode", variable=self.var_chaos, command=self._chaos_change,
                          font=self.polices["gras"])
        case.grid(row=2, column=0, sticky="w", padx=18, pady=(8, 0))
        self._label(self.details, "chaos_note", couleur=T["texte_doux"], police="petit", anchor="w",
                    justify="left", wraplength=880).grid(row=3, column=0, sticky="ew", padx=18)
        self.bilan = ctk.CTkLabel(self.details, text="", text_color=T["texte_doux"], anchor="w", justify="left",
                                  font=self.polices["petit"], wraplength=880)
        self.bilan.grid(row=4, column=0, sticky="ew", padx=18, pady=(4, 12))
        if self.var_chaos.get():
            self._construire_zone_chaos()
        self._traduire_details()
        return self.details

    def _construire_zone_chaos(self):
        if self.zone_chaos is not None:
            self.zone_chaos.grid()
            return
        from shintmikuji import chaos
        if not self.vars:
            self.sources = chaos.sources_du_systeme()
            recommande = chaos.profil_recommande()
            self.vars = {s[0]: tk.BooleanVar(self, value=s[0] in recommande) for s in self.sources}
        self.zone_chaos = zone = ctk.CTkFrame(self.details, fg_color="transparent")
        zone.grid(row=5, column=0, sticky="ew", padx=14, pady=(0, 14))
        zone.grid_columnconfigure(0, weight=1)
        ligne = ctk.CTkFrame(zone, fg_color="transparent")
        ligne.grid(row=0, column=0, sticky="ew")
        for cle, action in (("uncheck_all", lambda: self._cocher(lambda c: False)),
                            ("recommended", lambda: self._cocher(lambda c: c in chaos.profil_recommande())),
                            ("check_all", lambda: self._cocher(lambda c: True))):
            self._bouton(ligne, cle, action, width=110, height=28).pack(side="right", padx=(6, 0))
        self.capteurs = corps = ctk.CTkScrollableFrame(
            zone, height=HAUTEUR_CAPTEURS, fg_color=T["fond"], corner_radius=6, scrollbar_button_color=T["bord"],
            scrollbar_button_hover_color=T["texte_doux"])
        corps._scrollbar.configure(height=0)
        corps.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        corps.grid_columnconfigure(0, weight=1)
        r = 0
        for cat in chaos.CATEGORIES:
            sources = [s for s in self.sources if s[1] == cat]
            if not sources:
                continue
            self._label(corps, "cat_" + cat, couleur=T["texte"], police="titre").grid(
                row=r, column=0, columnspan=2, sticky="w", padx=6, pady=(8, 2))
            r += 1
            for s in sources:
                case = self._case(corps, s[2], variable=self.vars[s[0]])
                tk.Misc.bind(case, "<FocusIn>", lambda _e, c=case: corps.master.yview_moveto(
                    max(0, c.winfo_y() - 20) / corps.winfo_height()), add="+")
                case.grid(row=r, column=0, sticky="w", padx=14, pady=2)
                lbl = ctk.CTkLabel(corps, text="", width=110, anchor="e", font=self.polices["petit"])
                lbl.grid(row=r, column=1, sticky="e", padx=8)
                self.statuts[s[0]] = lbl
                r += 1
        self._traduire()

    def _activer_chaos(self):
        if self.details is not None:
            self._construire_zone_chaos()
        elif not self.vars:
            from shintmikuji import chaos
            self.sources = chaos.sources_du_systeme()
            recommande = chaos.profil_recommande()
            self.vars = {s[0]: tk.BooleanVar(self, value=s[0] in recommande) for s in self.sources}
        if not self._suivi_actif:
            self._suivi_actif = True
            self._suivi_passif()
        self._recolter()

    def _oublier_gestes(self):
        self.hist_souris, self.hist_molette, self.hist_touches = deque(), deque(), deque()
        self._derniere_pos, self._appuyees = None, {}

    def _chaos_change(self):
        actif = self.var_chaos.get()
        self._oublier_gestes()
        self.preferences["chaos"] = actif
        ecrire_config(self.preferences)
        if actif:
            self._activer_chaos()
        elif self.zone_chaos is not None:
            self.zone_chaos.grid_remove()
        self._traduire_details()
        self._reajuster_panneau()

    def _reajuster_panneau(self):
        if self.ouvert != "details" or self._anime:
            return
        base = self.winfo_height() - self._delta
        self._delta = self._faire_place(self.details, base)
        self._redimensionner(self.winfo_width(), base + self._delta)
        self._disposition_changee()

    def _faire_place(self, panneau, base):
        if self.zone_chaos is not None:
            self.capteurs.configure(height=HAUTEUR_CAPTEURS)
        self.update_idletasks()
        z, haut = self._zoom(), self.cartes[0]
        maximum = max(base, self.winfo_screenheight() - MARGE_ECRAN)
        besoin = panneau.winfo_reqheight() + round(14 * z)
        reste = maximum - besoin - self.bouton.winfo_reqheight() - round(98 * z)
        trois_codes = self.btn_details.master.winfo_reqheight() + 3 * self._ligne + MARGE_LISTE + round(34 * z)
        if panneau is self.details and self.var_chaos.get() and reste < trois_codes:
            manque = min(trois_codes - reste, round((HAUTEUR_CAPTEURS - 60) * z))
            self.capteurs.configure(height=HAUTEUR_CAPTEURS - manque / z)
            besoin, reste = besoin - manque, reste + manque
        reste_complet = reste - haut.winfo_reqheight() - round(10 * z)
        if reste_complet >= 150 * z:
            self._montrer_reglages()
        elif haut.winfo_ismapped():
            self.grid_columnconfigure(1, minsize=haut.winfo_width())
            haut.grid_remove()
        self.grid_rowconfigure(5, minsize=round(min(150 * z, max(trois_codes - 2 * self._ligne, reste))))
        return min(besoin, maximum - base)

    def _montrer_reglages(self):
        self.cartes[0].grid()
        self.grid_columnconfigure(1, minsize=0)
        self.grid_rowconfigure(5, minsize=round(150 * self._zoom()))

    def _redimensionner(self, largeur, hauteur):
        bas = self.winfo_screenheight() - BARRE_TACHES
        position = ""
        if self.winfo_rooty() + hauteur > bas:
            y = max(0, bas - hauteur - (self.winfo_rooty() - self.winfo_y()))
            position = f"+{self.winfo_x()}+{y}"
        tk.Tk.wm_geometry(self, f"{largeur}x{hauteur}{position}")

    def _traduire_details(self):
        if self.details is None:
            return
        noms = [self.t(cle) for cle, _v in EFFETS]
        self.choix_effets.configure(values=noms)
        self.choix_effets.set(noms[[v for _c, v in EFFETS].index(self.effets)])
        noms = [self.t(cle) for cle, _v in THEMES_AFFICHES]
        self.segments_theme.configure(values=noms)
        self.segments_theme.set(noms[[v for _c, v in THEMES_AFFICHES].index(self.choix_theme)])
        for cle in self.statuts:
            self._statut(cle, self.etats_sources.get(cle, "attente"))
        if not self.var_chaos.get():
            self.bilan.configure(text=self.t("secure_summary"))
        elif self.bilan_valeurs:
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
        self._seps = [(self._nom_sep(s), s) for s in SEPARATEURS]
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
        self._placer_titre()
        if anime and self.effets != "aucun":
            self._cascade_textes(0)

    def _cascade_textes(self, etape):
        for b in self.boutons_presets + [self.etat]:
            b.configure(text_color=CASCADE[etape])
        self.toile.itemconfigure("titre_c", fill=self._apply_appearance_mode(
            CASCADE[etape] if etape < len(CASCADE) - 1 else T["texte_doux"]))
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
        ouvert = self.menu_langue is not None and self.menu_langue.winfo_ismapped()
        self._fermer_surcouches()
        if ouvert:
            return
        if self.menu_langue is None:
            self.menu_langue = self._carte()
            self.items_langue = {}
            for lang in cd.LANGUES:
                famille = self._famille(lang) or self.police_defaut
                nom = cd.NOMS_LANGUES[lang]
                b = ctk.CTkButton(self.menu_langue, text=(arabe_visuel(nom) if lang == "ar" and self.x11 else nom)
                                  + "   " + lang.upper(), anchor="w", width=180, height=30, corner_radius=6,
                                  fg_color="transparent", hover_color=T["survol"], border_width=1,
                                  border_color=T["carte"], text_color=T["texte"],
                                  font=ctk.CTkFont(family=famille, size=14),
                                  command=lambda l=lang: self._choisir_langue(l))
                b.pack(padx=6, pady=(6 if lang == "en" else 0, 6 if lang == "hi" else 0))
                self._clavier(b, {"space Return": b.invoke,
                                  "Down": lambda b=b: tk.Misc.focus_set(b.tk_focusNext()),
                                  "Up": lambda b=b: tk.Misc.focus_set(b.tk_focusPrev())})
                self.items_langue[lang] = b
        for lang, b in self.items_langue.items():
            b.configure(border_color=T["accent" if lang == self.lang else "carte"])
        tk.Place.place_configure(self.menu_langue, x=self.btn_langue.winfo_x(),
                                 y=self.btn_langue.winfo_y() + self.btn_langue.winfo_height() + 6)
        self.menu_langue.lift()
        self._prendre_focus(self.items_langue[self.lang])

    def _prendre_focus(self, widget):
        self._focus_avant = self.focus_get()
        self.update_idletasks()
        tk.Misc.focus_set(widget)

    def _dans(self, widget, parent):
        while widget is not None:
            if widget is parent:
                return True
            widget = getattr(widget, "master", None)
        return False

    def _clic_global(self, evt):
        if self.menu_langue is not None and self.menu_langue.winfo_ismapped():
            if not self._dans(evt.widget, self.menu_langue) and not self._dans(evt.widget, self.btn_langue):
                self._fermer_surcouches()

    def _fermer_surcouches(self):
        for panneau in (self.menu_langue, self.fenetre_qr):
            if panneau is not None and panneau.winfo_ismapped():
                panneau.place_forget()
                tk.Misc.focus_set(self._focus_avant or self)

    def _choisir_langue(self, lang):
        self._fermer_surcouches()
        self.lang, manquante = self._langue_possible(lang)
        self.preferences["langue"] = self.lang
        ecrire_config(self.preferences)
        self._traduire(anime=True)
        self._reajuster_panneau()
        if manquante:
            self._afficher_toast(self._t_en_manque(manquante), T["texte_doux"], 4000)

    def _ajuster_etat(self, _evt=None):
        tete = self.btn_details.master
        if not tete.winfo_exists():
            return
        boutons = sum(b.winfo_reqwidth() for b in tete.winfo_children()) - self.etat.winfo_reqwidth()
        place = max(120, int((self.winfo_width() - boutons) / self._zoom()) - 112)
        if place != self.etat.cget("wraplength"):
            self.etat.configure(wraplength=place)

    def _disposition_changee(self, evt=None):
        if evt is None or evt.widget is self:
            self._ajuster_etat()
        if self._minuteur_masque:
            self.after_cancel(self._minuteur_masque)
        self._minuteur_masque = self.after(120, self._placer_titre)

    def _placer_titre(self, _evt=None):
        self._minuteur_masque = None
        x, z = self.bouton.winfo_x(), self._zoom()
        if x <= 0:
            return
        cartes = self.cartes + [p for p in (self.options, self.details) if p is not None]
        self.aquarium.definir_masque([(w.winfo_x(), w.winfo_y(), w.winfo_x() + w.winfo_width(),
                                       w.winfo_y() + w.winfo_height()) for w in cartes if w.winfo_ismapped()])
        tk.Place.place_configure(self.btn_langue, x=x, y=round(20 * z))
        self.update_idletasks()
        x2 = x + self.btn_langue.winfo_width() + round(16 * z)
        self.toile.coords("titre_a", x2, round(10 * z))
        bbox = self.toile.bbox("titre_a")
        self.toile.coords("titre_b", bbox[2] if bbox else x2 + 80, round(10 * z))
        self.toile.coords("titre_c", x2 + 2, round(46 * z))
        self.toile.tag_raise("titre")

    def _demarrer_effets(self):
        self._placer_titre()
        self.aquarium.appliquer(self.effets)

    def _effets_choisis(self, nom):
        self.effets = dict((self.t(c), v) for c, v in EFFETS).get(nom, self.effets)
        self.preferences["effets"] = self.effets
        ecrire_config(self.preferences)
        self.aquarium.appliquer(self.effets)
        if self._focus is False:
            self.aquarium.arreter()

    def _theme_choisi(self, nom):
        self.choix_theme = dict((self.t(c), v) for c, v in THEMES_AFFICHES)[nom]
        self.preferences["theme"] = self.choix_theme
        ecrire_config(self.preferences)
        self._appliquer_theme(theme_du_systeme() if self.choix_theme == "systeme" else self.choix_theme)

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

    def _basculer(self, nom):
        if self._anime:
            return
        largeur, hauteur = self.winfo_width(), self.winfo_height()
        panneau = self.options if nom == "options" else self._construire_details()
        if self.ouvert == nom:
            delta, self.ouvert = -self._delta, None

            def fin():
                panneau.grid_remove()
                self._montrer_reglages()
        else:
            if self.ouvert is not None:
                (self.options if self.ouvert == "options" else self.details).grid_remove()
                hauteur -= self._delta
            panneau.grid(row=6, column=1, sticky="ew", pady=(0, 14))
            delta = self._faire_place(panneau, hauteur)
            self._delta, fin, self.ouvert = delta, None, nom
            if nom == "details":
                self._traduire_details()
        self._maj_boutons_panneaux()
        etapes = 1 if self.effets == "aucun" else 5
        self._anime = True

        def pas(i):
            self._redimensionner(largeur, hauteur + round(delta * i / etapes))
            if i < etapes:
                self.after(30, pas, i + 1)
            else:
                self._anime = False
                if fin:
                    fin()
                self._disposition_changee()
        pas(1)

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
            lbl.configure(text=self.t("waiting" if actif else "disabled"), text_color=T["texte_doux"])
        elif res is None:
            lbl.configure(text=self.t("reading"), text_color=T["attention"])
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
        return int(txt) if txt.isdecimal() else 1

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
        (self.longueur if memorable else self.mots).master.grid_remove()
        (self.mots if memorable else self.longueur).master.grid(row=1, column=2, sticky="w", padx=(0, 16))
        self.type.configure(state="disabled" if memorable else "normal")
        prefixe, sep = self.prefixe.get(), self._sep()
        for b, p in zip(self.boutons_presets, PRESETS):
            actif = (not self.personnalise and p[5] == self.genre and p[1] == prefixe and p[2] == sep
                     and (self.mots.get() == str(p[3]) if memorable
                          else self.longueur.get() == str(p[3]) and self.alphabet == p[4]))
            b.configure(border_color=T["accent" if actif else "ligne"], text_color=T["texte"])
        cible = self.exemple_motif if self.personnalise else self.exemple
        try:
            texte = cd.exemple(**self._reglages())
            cible.configure(text=texte, text_color=T["texte_doux"], font=self.exemple_police)
        except (TypeError, ValueError) as e:
            cible.configure(text=self._aff(str(e)), text_color=T["erreur"], font=self.polices["petit"])
        if self.genre != "ticket":
            self.billet.grid_remove()
        self._verifier()

    def _lier_titre_longueur(self, cle):
        for i, (w, _c, s) in enumerate(self.textes):
            if w is self.titre_longueur:
                self.textes[i] = (w, cle, s)
        self.titre_longueur.configure(text=self.t(cle))

    def _nombre_change(self, _evt=None):
        txt = self.nombre.get().strip()
        if txt.isdecimal():
            self.curseur.set(min(MAX_CODES, max(1, int(txt))))

    def _curseur_change(self, valeur):
        self.nombre.delete(0, "end")
        self.nombre.insert(0, str(int(round(valeur))))

    def _lire_nombre(self):
        txt = self.nombre.get().strip()
        if not txt.isdecimal() or not 1 <= int(txt) <= MAX_CODES:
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
                                  registry=True if self.var_unique.get() else None,
                                  mode="chaos" if self.var_chaos.get() else "secure", **options)
        except (TypeError, ValueError) as e:
            self._afficher_toast(self._aff(str(e)), T["erreur"])
            return
        self.liste.delete(0, "end")
        self.liste.insert("end", *self.codes)
        self.liste_qr.delete(0, "end")
        self.liste_qr.insert("end", *([self.t("qr")] * len(self.codes)))
        self.liste.activate(0)
        self.liste_qr.activate(0)
        if self._minuteur_cascade:
            self.after_cancel(self._minuteur_cascade)
            self._minuteur_cascade = None
        if self.effets != "aucun":
            self._cascade(0, min(len(self.codes), 30))
        self.etat_texte = ("ready_many" if n > 1 else "ready_one", {"n": n}, T["texte_doux"])
        self._maj_etat()
        self._montrer_billet(0)
        self._recolter()

    def _cascade(self, etape, visibles):
        for i in range(visibles):
            niveau = max(0, etape - i // 8)
            self.liste.itemconfigure(i, fg=self._apply_appearance_mode(CASCADE[niveau])
                                     if niveau < len(CASCADE) - 1 else "")
        if etape < len(CASCADE) - 1 + (visibles - 1) // 8:
            self._minuteur_cascade = self.after(15, self._cascade, etape + 1, visibles)
        else:
            self._minuteur_cascade = None

    def _dessiner_qr(self, toile, texte, cote):
        try:
            m = cd.qr_matrice(texte, self.lang)
        except ValueError as e:
            self._afficher_toast(self._aff(str(e)), T["erreur"])
            return False
        toile.delete("all")
        n = len(m)
        cote = max(cote, n + 8)
        toile.configure(width=cote, height=cote)
        k = cote // (n + 8)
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
        return True

    def _montrer_billet(self, i):
        self.selection = i
        if self.genre != "ticket" or not self.codes:
            self.billet.grid_remove()
            return
        self.billet_code.configure(text=self.codes[i])
        self.billet.update_idletasks()
        autres = self.billet.winfo_reqheight() - self.billet_toile.winfo_reqheight()
        cote = max(COTE_BILLET // 2, min(COTE_BILLET, self._place - autres))
        if self._dessiner_qr(self.billet_toile, self.codes[i], cote):
            self.billet.grid(row=1, column=3, sticky="n", padx=(8, 16), pady=(0, MARGE_LISTE))
        else:
            self.billet.grid_remove()

    def _ouvrir_qr(self, i):
        if not self.codes:
            return
        code = self.codes[i]
        if self.fenetre_qr is None:
            self.fenetre_qr = self._carte()
            self._label(self.fenetre_qr, "qr_title", couleur=T["texte"], police="gras").pack(pady=(14, 6))
            self.qr_toile = tk.Canvas(self.fenetre_qr, bg="#FFFFFF", highlightthickness=0)
            self.qr_toile.pack(padx=20)
            self.qr_code = ctk.CTkLabel(self.fenetre_qr, text="", font=ctk.CTkFont(family=MONO, size=15),
                                        text_color=T["texte"])
            self.qr_code.pack(pady=6)
            ligne = ctk.CTkFrame(self.fenetre_qr, fg_color="transparent")
            ligne.pack(pady=(0, 16))
            png = self._bouton(ligne, "save_png", lambda: self._enregistrer_png(self.qr_code.cget("text")), width=150)
            png.pack(side="left", padx=4)
            self.qr_fermer = self._bouton(ligne, "close", self._fermer_surcouches, width=100)
            self.qr_fermer.pack(side="left", padx=4)
            for bouton, autre in ((png, self.qr_fermer), (self.qr_fermer, png)):
                self._clavier(bouton, {"Tab Shift-Tab <PrevWindow>": lambda autre=autre: tk.Misc.focus_set(autre)})
        if not self._dessiner_qr(self.qr_toile, code, 290):
            return
        self.qr_code.configure(text=code)
        self.fenetre_qr.place(relx=.5, rely=.5, anchor="center")
        self.fenetre_qr.lift()
        self._prendre_focus(self.qr_fermer)

    def _afficher_toast(self, texte, couleur=None, duree=None):
        couleur = couleur or T["succes"]
        if self._toast_id:
            self.after_cancel(self._toast_id)
        self.toast.configure(text=f"  {texte}  ", text_color=couleur)
        self.update_idletasks()
        montee = (self.cadre_toast.winfo_reqheight() + round(28 * self._zoom())) / max(1, self.winfo_height())
        etapes = 1 if self.effets == "aucun" else 5

        def pas(i):
            self.cadre_toast.place(relx=.5, rely=1 - montee * (1 - (1 - i / etapes) ** 2), anchor="n")
            self.cadre_toast.lift()
            if i < etapes:
                self._toast_id = self.after(25, pas, i + 1)
            else:
                attente = duree or (3500 if couleur == T["erreur"] else 1500)
                self._toast_id = self.after(attente, self.cadre_toast.place_forget)
        pas(1)

    def _copier(self, texte):
        self.clipboard_clear()
        self.clipboard_append(texte)

    def _copier_un(self, i):
        if not self.codes:
            return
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
        c = THEMES[self.theme]
        menu = tk.Menu(self, tearoff=0, bg=c["carte"], fg=c["texte"], activebackground=c["survol"],
                       activeforeground=c["texte"], font=self.polices["normal"], borderwidth=1)
        for cle, format_fichier in (("save_txt", "txt"), ("save_xlsx", "xlsx"), ("save_csv", "csv"),
                                    ("save_zip", "zip")):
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
        nom, cle = {"txt": ("codes.txt", "file_text"), "xlsx": ("codes.xlsx", "file_xlsx"),
                    "csv": ("codes.csv", "file_csv"), "zip": ("qr-codes.zip", "file_zip")}[format_fichier]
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
            elif format_fichier == "xlsx":
                cd.ecrire_xlsx(liste, chemin, self.lang)
            else:
                cd.qr_zip(liste, chemin, self.lang)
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
            self._ecrire_en_fond(lambda: cd.qr_png(code, chemin, lang=self.lang), chemin)

    def _vider_registre(self):
        if not messagebox.askyesno("ShintMikuji", cd.texte("confirm_clear", self.lang), parent=self):
            return
        try:
            cd.vider_registre(lang=self.lang)
        except ValueError as e:
            self._afficher_toast(self._aff(str(e)), T["erreur"])
            return
        self._afficher_toast(self.t("registry_cleared"))

    def _verifier(self):
        texte = self.verif.get().strip()
        if not texte:
            self.resultat_verif.configure(text="")
            return
        valide = cd.verify(texte, self.alphabet, memorable=self.genre == "memorable", prefix=self.prefixe.get())
        self.resultat_verif.configure(text=self.t("valid" if valide else "invalid"),
                                      text_color=T["succes"] if valide else T["erreur"])

    def _lignes_entieres(self, evt):
        place = evt.height + self._reste
        if place != self._place:
            self._place = place
            self._montrer_billet(self.selection)
        reste = place % self._ligne
        if reste != self._reste:
            self._reste = reste
            for liste in (self.liste, self.liste_qr):
                liste.grid_configure(pady=(0, MARGE_LISTE + reste))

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
        if self.var_chaos.get() and pos != self._derniere_pos:
            self._derniere_pos = pos
            self.hist_souris.append((time.perf_counter_ns(), pos[0], pos[1]))

    def _suivi_passif(self):
        if not self.var_chaos.get():
            self._suivi_actif = False
            return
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
        if self.var_chaos.get() and evt.keycode not in self._appuyees:
            self._appuyees[evt.keycode] = time.perf_counter_ns()

    def _touche_relachee(self, evt):
        t0 = self._appuyees.pop(evt.keycode, None)
        if t0 is not None:
            self.hist_touches.append((t0, time.perf_counter_ns() - t0))

    def _molette(self, evt):
        if self.var_chaos.get():
            self.hist_molette.append((time.perf_counter_ns(), evt.delta))

    def _recolter(self):
        if self.recolte_en_cours or not self.var_chaos.get():
            return
        cles = [c for c, v in self.vars.items() if v.get()]
        limite = time.perf_counter_ns() - 5_000_000_000
        from shintmikuji.sensors_common import Contexte
        ctx = Contexte(souris=[e for e in self.hist_souris if e[0] >= limite], pos=self._derniere_pos,
                          molette=[e for e in self.hist_molette if e[0] >= limite],
                          touches=[e for e in self.hist_touches if e[0] >= limite])
        self.recolte_en_cours = True
        for cle in self.vars:
            self._statut(cle, "attente")
        threading.Thread(target=self._travail, args=(cles, ctx), daemon=True).start()

    def _travail(self, cles, ctx):
        try:
            from shintmikuji import chaos
            graine, resultats = chaos.recolter(cles, ctx, lambda *m: self.file.put(m))
            chaos.ensemencer(graine)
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
                elif quoi == "theme":
                    if self.choix_theme == "systeme":
                        self._appliquer_theme(a)
                elif quoi == "ecrit":
                    self._afficher_toast(self.t("saved", file=a))
                elif quoi == "registre":
                    self._afficher_toast(self._aff(a), T["erreur"], 10000)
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
