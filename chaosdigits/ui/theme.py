# -*- coding: utf-8 -*-
import os
import sys


THEMES = {
    "clair": {
        "fond": "#F6F7F8",
        "carte": "#FDFDFC",
        "survol": "#EEF0F2",
        "ligne": "#DFE2E6",
        "bord": "#858C95",
        "texte": "#1B1E22",
        "texte_doux": "#565D66",
        "principal_survol": "#3A4047",
        "sur_principal": "#FDFDFC",
        "accent": "#0B6E9E",
        "succes": "#117E39",
        "attention": "#986803",
        "erreur": "#DC2626",
        "voile": "#1B1E2280",
        "grille": "#DADDE1",
        "grille_forte": "#C3C8CE",
        "bulle": "#9AA1A9",
        "bulle_douce": "#C3C8CE",
    },
    "sombre": {
        "fond": "#121416",
        "carte": "#1A1D20",
        "survol": "#24282C",
        "ligne": "#2F3439",
        "bord": "#6E767F",
        "texte": "#ECEDEE",
        "texte_doux": "#A3A9B0",
        "principal_survol": "#CFD2D6",
        "sur_principal": "#121416",
        "accent": "#5BB8E0",
        "succes": "#6CC08B",
        "attention": "#DDBB55",
        "erreur": "#EC7F7B",
        "voile": "#000000AA",
        "grille": "#24282C",
        "grille_forte": "#383E44",
        "bulle": "#6E767F",
        "bulle_douce": "#454C53",
    },
}
THEME = {cle: (clair, THEMES["sombre"][cle]) for cle, clair in THEMES["clair"].items()}
CHOIX_THEME = ("systeme", "clair", "sombre")
CASCADE = [("#D5D7D9", "#373A3D"), ("#A9ACAF", "#5F6265"), ("#7A7E82", "#8F9193"), ("#4A4E53", "#BFC1C3"),
           THEME["texte"]]
EFFETS = ("complets", "legers", "aucun")
MAX_CODES_INTERFACE = 1000
PRESETS = [
    ("digits", "", "", 16, "chiffres", "simple"),
    ("promo", "PROMO", "-", 5, "alnum", "simple"),
    ("licence", "", "-", 20, "alnum", "simple"),
    ("pin", "", "", 6, "chiffres", "simple"),
    ("alnum", "", "", 12, "alnum", "simple"),
    ("memorable", "", "-", 2, "chiffres", "memorable"),
    ("ticket", "TICKET", "-", 10, "alnum", "ticket"),
]
PRESET_DEFAUT = 1
POISSONS = {
    "clair": {
        "bleu": (["#EBF1F7", "#E1EAF4", "#D5E2F0", "#C7D9EC", "#D5E2F0"],
                 ["#B4CAE2", "#98B7D8", "#7BA2CB", "#5F8DBC", "#3F719F"]),
        "orange": (["#F8F1E6", "#F6EBDA", "#F3E3CA", "#F0DAB7", "#F3E3CA"],
                   ["#E3C79C", "#D8B37B", "#CA9D5A", "#B7863E", "#946623"]),
    },
    "sombre": {
        "bleu": (["#151B24", "#18222F", "#1B2A3C", "#20344C", "#1B2A3C"],
                 ["#2B4766", "#345A84", "#3F6E9F", "#5085BA", "#7DA9D3"]),
        "orange": (["#1E1A14", "#272015", "#312717", "#3D3019", "#312717"],
                   ["#5E4420", "#7A5826", "#946B2D", "#AE8038", "#CFA868"]),
    },
}
ICONE = {"bord": "#1E4FA8", "face": "#3B82F6", "point": "#FFFFFF"}
GLYPHES_POISSON = "#%$&@SX8Z"
MONO = {"win32": "Consolas", "darwin": "Menlo"}.get(sys.platform, "DejaVu Sans Mono")


def effets_forces(sans_effets=False):
    valeur = os.environ.get("CHAOSDIGITS_EFFECTS", "").strip().lower()
    return "aucun" if sans_effets or valeur in ("off", "0", "non", "no", "none", "aucun", "false") else None
