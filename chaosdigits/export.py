# -*- coding: utf-8 -*-
import csv
import io
import time

from .i18n import TEXTES, texte


def csv_texte(liste, lang=None, delimiteur=None):
    lang = lang if lang in TEXTES else "en"
    delimiteur = delimiteur or (";" if lang in ("fr", "de", "it", "es") else ",")
    tampon = io.StringIO()
    ecrivain = csv.writer(tampon, delimiter=delimiteur, lineterminator="\r\n")
    ecrivain.writerow([texte("csv_numero", lang), texte("csv_code", lang), texte("csv_date", lang)])
    date = time.strftime("%Y-%m-%d %H:%M:%S")
    ecrivain.writerows((i, c, date) for i, c in enumerate(liste, 1))
    return tampon.getvalue()


def ecrire_csv(liste, chemin, lang=None):
    with open(chemin, "w", encoding="utf-8-sig", newline="") as fichier:
        fichier.write(csv_texte(liste, lang))
