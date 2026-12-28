# -*- coding: utf-8 -*-
import os
import sys


THEME = {
    "fond": "#070B14",
    "carte": "#0F1626",
    "bordure": "#1E2A44",
    "champ": "#0A1120",
    "primaire": "#22D3EE",
    "primaire_survol": "#67E8F9",
    "sur_primaire": "#04121A",
    "secondaire": "#7C3AED",
    "violet_texte": "#A78BFA",
    "orange": "#F59E0B",
    "bleu": "#3B82F6",
    "texte": "#E6EDF7",
    "texte_doux": "#8FA3C0",
    "succes": "#34D399",
    "erreur": "#F87171",
    "grille": "#111C31",
    "grille_forte": "#1A2A47",
    "bulle": "#67E8F9",
    "bulle_douce": "#2B6F7E",
}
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
    "bleu": (["#0B1E3F", "#102A5C", "#16397D", "#1E4FA8", "#16397D"],
             ["#3B82F6", "#60A5FA", "#93C5FD", "#DBEAFE", "#F8FAFC"]),
    "orange": (["#3A2206", "#5A3308", "#7C470B", "#A35E0F", "#7C470B"],
               ["#F59E0B", "#FBBF24", "#FCD34D", "#FEF3C7", "#FFFBEB"]),
}
GLYPHES_POISSON = "#%$&@SX8Z"
MONO = {"win32": "Consolas", "darwin": "Menlo"}.get(sys.platform, "DejaVu Sans Mono")


def effets_forces(sans_effets=False):
    valeur = os.environ.get("CHAOSDIGITS_EFFECTS", "").strip().lower()
    return "aucun" if sans_effets or valeur in ("off", "0", "non", "no", "none", "aucun", "false") else None
