# -*- coding: utf-8 -*-
from .core import (ALPHABETS, MODES, caractere_controle, code, codes, contient_mot_genant, exemple, motif_simple,
                   verify)
from .export import csv_texte, ecrire_csv, ecrire_xlsx, xlsx_octets
from .i18n import LANGUES, NOMS_LANGUES, langue_systeme, texte
from .qr import nom_fichier_qr, qr_matrice, qr_png, qr_zip
from .registry import registre_par_defaut, vider_registre

__version__ = "6.0.0"
__all__ = ["code", "codes", "verify", "qr_png", "exemple", "motif_simple", "caractere_controle",
           "contient_mot_genant", "csv_texte", "ecrire_csv", "xlsx_octets", "ecrire_xlsx", "qr_matrice",
           "qr_zip", "nom_fichier_qr", "vider_registre", "registre_par_defaut", "texte", "langue_systeme", "LANGUES", "NOMS_LANGUES",
           "ALPHABETS", "MODES", "main"]


def main(argv=None):
    from .cli import main as principal
    return principal(argv)
