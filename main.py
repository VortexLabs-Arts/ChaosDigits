# -*- coding: utf-8 -*-
import os
import queue
import sys
import threading
import time
import tkinter as tk
from collections import deque
from tkinter import filedialog

import customtkinter as ctk

import chaosdigits as cd

PRESETS = [
    ("Chiffres", "X" * 16, "chiffres"),
    ("Code promo", "PROMO-XXXX", "alnum"),
    ("Clé de licence", "XXXXX-XXXXX-XXXXX-XXXXX", "alnum"),
    ("Code PIN", "XXXXXX", "chiffres"),
    ("Lettres + chiffres", "X" * 12, "alnum"),
]
TYPES = {"Chiffres": "chiffres", "Lettres": "lettres", "Lettres + chiffres": "alnum"}
NOMS_TYPES = {v: k for k, v in TYPES.items()}
MAX_CODES = 1000
BLEU, GRIS, ROUGE, VERT, JAUNE = "#1f6aa5", "gray30", "#e74c3c", "#2ecc71", "#f1c40f"


def chemin_ressource(nom):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nom)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title("ChaosDigits")
        self.geometry("760x820")
        self.minsize(640, 620)
        try:
            self.iconbitmap(chemin_ressource(os.path.join("assets", "icon.ico")))
        except tk.TclError:
            pass

        self.vars = {s[0]: ctk.BooleanVar(value=s[0] in cd.PROFIL_RECOMMANDE) for s in cd.SOURCES}
        self.statuts = {}
        self.file = queue.Queue()
        self.recolte_en_cours = False
        self.codes = []
        self.hist_souris, self.hist_molette, self.hist_touches = deque(), deque(), deque()
        self._derniere_pos, self._appuyees = None, {}
        self._message_id = None

        self._construire()
        self.bind_all("<KeyPress>", self._touche_pressee, add="+")
        self.bind_all("<KeyRelease>", self._touche_relachee, add="+")
        self.bind_all("<MouseWheel>", self._molette, add="+")
        self._appliquer_preset(PRESETS[1])
        self._suivi_passif()
        self._lire_file()
        self.after(50, self._recolter)

    def _construire(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        haut = ctk.CTkFrame(self, fg_color="transparent")
        haut.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 6))
        self.boutons_presets = []
        for i, preset in enumerate(PRESETS):
            haut.grid_columnconfigure(i, weight=1, uniform="p")
            b = ctk.CTkButton(haut, text=preset[0], height=58, font=ctk.CTkFont(size=15, weight="bold"),
                              command=lambda p=preset: self._appliquer_preset(p))
            b.grid(row=0, column=i, sticky="ew", padx=4)
            self.boutons_presets.append(b)

        reglages = ctk.CTkFrame(self)
        reglages.grid(row=1, column=0, sticky="ew", padx=14, pady=6)
        reglages.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(reglages, text="Motif").grid(row=0, column=0, sticky="w", padx=(14, 10), pady=(12, 4))
        self.motif = ctk.CTkEntry(reglages, font=ctk.CTkFont(family="Consolas", size=16))
        self.motif.grid(row=0, column=1, sticky="ew", pady=(12, 4))
        self.motif.bind("<KeyRelease>", lambda _e: self._reglage_change())
        self.apercu = ctk.CTkLabel(reglages, text="", width=260, anchor="w",
                                   font=ctk.CTkFont(family="Consolas", size=15))
        self.apercu.grid(row=0, column=2, sticky="w", padx=14, pady=(12, 4))
        ctk.CTkLabel(reglages, text="Caractères").grid(row=1, column=0, sticky="w", padx=(14, 10), pady=6)
        self.type = ctk.CTkSegmentedButton(reglages, values=list(TYPES), command=lambda _v: self._reglage_change())
        self.type.grid(row=1, column=1, columnspan=2, sticky="w", pady=6)
        ctk.CTkLabel(reglages, text="Combien").grid(row=2, column=0, sticky="w", padx=(14, 10), pady=(4, 12))
        ligne = ctk.CTkFrame(reglages, fg_color="transparent")
        ligne.grid(row=2, column=1, columnspan=2, sticky="ew", pady=(4, 12), padx=(0, 14))
        ligne.grid_columnconfigure(1, weight=1)
        self.nombre = ctk.CTkEntry(ligne, width=80, justify="center")
        self.nombre.insert(0, "10")
        self.nombre.grid(row=0, column=0)
        self.nombre.bind("<KeyRelease>", self._nombre_change)
        self.nombre.bind("<Return>", lambda _e: self.generer())
        self.curseur = ctk.CTkSlider(ligne, from_=1, to=MAX_CODES, number_of_steps=MAX_CODES - 1,
                                     command=self._curseur_change)
        self.curseur.set(10)
        self.curseur.grid(row=0, column=1, sticky="ew", padx=(12, 0))

        self.bouton = ctk.CTkButton(self, text="🎲  Générer", height=68, font=ctk.CTkFont(size=24, weight="bold"),
                                    command=self.generer)
        self.bouton.grid(row=2, column=0, sticky="ew", padx=18, pady=8)

        self.message = ctk.CTkLabel(self, text="", height=22)
        self.message.grid(row=3, column=0, sticky="ew", padx=14)

        cadre = ctk.CTkFrame(self)
        cadre.grid(row=4, column=0, sticky="nsew", padx=14, pady=4)
        cadre.grid_columnconfigure(0, weight=1)
        cadre.grid_rowconfigure(0, weight=1)
        self.liste = tk.Listbox(cadre, activestyle="none", borderwidth=0, highlightthickness=0,
                                bg="#1d1e1e", fg="#ececec", selectbackground=BLEU, selectforeground="white",
                                font=("Consolas", 15), cursor="hand2")
        self.liste.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)
        barre = ctk.CTkScrollbar(cadre, command=self.liste.yview)
        barre.grid(row=0, column=1, sticky="ns", pady=10)
        self.liste.configure(yscrollcommand=barre.set)
        self.liste.bind("<ButtonRelease-1>", self._copier_un)
        self.liste.bind("<MouseWheel>", self._molette_liste)
        self.liste.bind("<Button-4>", lambda _e: self._defiler(-3))
        self.liste.bind("<Button-5>", lambda _e: self._defiler(3))

        bas = ctk.CTkFrame(self, fg_color="transparent")
        bas.grid(row=5, column=0, sticky="ew", padx=14, pady=(4, 10))
        bas.grid_columnconfigure(2, weight=1)
        ctk.CTkButton(bas, text="📋 Tout copier", width=150, command=self._tout_copier).grid(row=0, column=0, padx=(0, 8))
        ctk.CTkButton(bas, text="💾 Enregistrer en .txt", width=180,
                      command=self._enregistrer).grid(row=0, column=1)
        self.etat = ctk.CTkLabel(bas, text="⏳ Préparation…", text_color=JAUNE)
        self.etat.grid(row=0, column=2, sticky="e", padx=10)
        self.btn_details = ctk.CTkButton(bas, text="Détails ▸", width=90, fg_color="transparent", border_width=1,
                                         command=self._basculer_details)
        self.btn_details.grid(row=0, column=3)

        self._construire_details()

    def _construire_details(self):
        self.details = ctk.CTkFrame(self)
        self.details.grid(row=6, column=0, sticky="ew", padx=14, pady=(0, 14))
        self.details.grid_columnconfigure(0, weight=1)
        b = ctk.CTkFrame(self.details, fg_color="transparent")
        b.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 4))
        for texte, action in (("Tout cocher", lambda: self._cocher(lambda c: True)),
                              ("Profil Recommandé", lambda: self._cocher(lambda c: c in cd.PROFIL_RECOMMANDE)),
                              ("Tout décocher", lambda: self._cocher(lambda c: False))):
            ctk.CTkButton(b, text=texte, width=140, height=28, fg_color=GRIS,
                          command=action).pack(side="left", padx=(0, 6))
        self.bilan = ctk.CTkLabel(self.details, text="", text_color="gray70", anchor="w", justify="left")
        self.bilan.grid(row=1, column=0, sticky="ew", padx=12)
        corps = ctk.CTkScrollableFrame(self.details, height=260)
        corps.grid(row=2, column=0, sticky="ew", padx=10, pady=(4, 10))
        corps.grid_columnconfigure(0, weight=1)
        r = 0
        if sys.platform != "win32":
            ctk.CTkLabel(corps, text="Hors Windows, la plupart des sources affichent « Échec » : c'est normal.",
                         text_color="#e67e22").grid(row=r, column=0, columnspan=2, sticky="w", padx=6)
            r += 1
        for cat in cd.CATEGORIES:
            ctk.CTkLabel(corps, text=cat, font=ctk.CTkFont(size=13, weight="bold")
                         ).grid(row=r, column=0, columnspan=2, sticky="w", padx=6, pady=(8, 2))
            r += 1
            for s in [s for s in cd.SOURCES if s[1] == cat]:
                ctk.CTkCheckBox(corps, text=s[2], variable=self.vars[s[0]], checkbox_width=18, checkbox_height=18
                                ).grid(row=r, column=0, sticky="w", padx=14, pady=2)
                lbl = ctk.CTkLabel(corps, text="", width=110, anchor="e")
                lbl.grid(row=r, column=1, sticky="e", padx=8)
                self.statuts[s[0]] = lbl
                r += 1
        self._statuts_initiaux()
        self.details.grid_remove()

    def _basculer_details(self):
        largeur, hauteur = self.winfo_width(), self.winfo_height()
        if self.details.winfo_ismapped():
            delta = -self.details.winfo_height()
            self.details.grid_remove()
            self.btn_details.configure(text="Détails ▸")
        else:
            self.details.grid()
            self.btn_details.configure(text="Détails ▾")
            self.update_idletasks()
            delta = min(self.details.winfo_reqheight(), max(0, self.winfo_screenheight() - 80 - hauteur))
        tk.Tk.wm_geometry(self, f"{largeur}x{hauteur + delta}")

    def _cocher(self, regle):
        for cle, v in self.vars.items():
            v.set(regle(cle))

    def _statuts_initiaux(self):
        for cle, lbl in self.statuts.items():
            actif = self.vars[cle].get()
            lbl.configure(text="· en attente" if actif else "— désactivée", text_color="gray55" if actif else "gray40")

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
            b.configure(fg_color=BLEU if (p[1], p[2]) == (motif, alphabet) else GRIS)
        try:
            self.apercu.configure(text=f"→ {cd.code(motif, alphabet)}", text_color="gray75")
        except (TypeError, ValueError) as e:
            self.apercu.configure(text=str(e), text_color=ROUGE)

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
        n = self._lire_nombre()
        if n is None:
            self._afficher(f"Combien de codes : écris un nombre entre 1 et {MAX_CODES}.", ROUGE)
            return
        try:
            self.codes = cd.codes(self.motif.get(), n, self._alphabet())
        except (TypeError, ValueError) as e:
            self._afficher(str(e), ROUGE)
            return
        self.liste.delete(0, "end")
        self.liste.insert("end", *self.codes)
        self._afficher(f"{n} code{'s' if n > 1 else ''} prêt{'s' if n > 1 else ''}. Clique sur un code pour le copier.",
                       "gray75", duree=None)
        self._recolter()

    def _afficher(self, texte, couleur, duree=4000):
        if self._message_id:
            self.after_cancel(self._message_id)
            self._message_id = None
        self.message.configure(text=texte, text_color=couleur)
        if duree:
            self._message_id = self.after(duree, lambda: self.message.configure(text=""))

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
        self._afficher(f"Copié ! {self.liste.get(i)}", VERT, duree=1500)

    def _tout_copier(self):
        if not self.codes:
            self._afficher("Rien à copier : clique d'abord sur Générer.", ROUGE)
            return
        self._copier("\n".join(self.codes))
        self._afficher(f"Copié ! ({len(self.codes)} codes)", VERT, duree=1500)

    def _enregistrer(self):
        if not self.codes:
            self._afficher("Rien à enregistrer : clique d'abord sur Générer.", ROUGE)
            return
        chemin = filedialog.asksaveasfilename(parent=self, defaultextension=".txt", initialfile="codes.txt",
                                              filetypes=[("Fichier texte", "*.txt")])
        if not chemin:
            return
        try:
            with open(chemin, "w", encoding="utf-8") as f:
                f.write("\n".join(self.codes) + "\n")
        except OSError as e:
            self._afficher(f"Impossible d'enregistrer : {e.strerror}.", ROUGE)
            return
        self._afficher(f"Enregistré : {os.path.basename(chemin)}", VERT)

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
            cd._GENERATEUR.ensemencer(graine)
            self.file.put(("tout", graine, resultats))
        except Exception as e:
            self.file.put(("erreur", str(e), None))

    def _lire_file(self):
        try:
            while True:
                quoi, a, b = self.file.get_nowait()
                if quoi == "debut":
                    self.statuts[a].configure(text="⏳ lecture…", text_color=JAUNE)
                elif quoi == "fin":
                    ok = b[0] == "ok"
                    self.statuts[a].configure(text="✅ OK" if ok else "❌ Échec", text_color=VERT if ok else ROUGE)
                elif quoi == "tout":
                    self._fin_recolte(a, b)
                else:
                    self.recolte_en_cours = False
                    self.etat.configure(text="Prêt ✅", text_color=VERT)
        except queue.Empty:
            pass
        self.after(40, self._lire_file)

    def _fin_recolte(self, graine, resultats):
        self.recolte_en_cours = False
        self.etat.configure(text="Prêt ✅", text_color=VERT)
        ok = sum(1 for r in resultats.values() if r[0] == "ok")
        ascii_ok = "oui" if all(b < 128 for b in graine) else "NON"
        self.bilan.configure(text=f"Dernière récolte : {ok} ✅ / {len(resultats) - ok} ❌ sur {len(resultats)} sources "
                                  f"cochées · graine de {len(graine)} octets ASCII (tous < 128 : {ascii_ok}) "
                                  f"+ os.urandom")


def main():
    if "--diagnostic" in sys.argv:
        cd.diagnostic()
    else:
        App().mainloop()


if __name__ == "__main__":
    main()
