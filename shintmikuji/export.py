# -*- coding: utf-8 -*-
import csv
import io
import re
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


_XLSX_NS = "http://schemas.openxmlformats.org"
_XLSX_FIXES = {
    "[Content_Types].xml":
        f'<Types xmlns="{_XLSX_NS}/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        + "".join(f'<Override PartName="/xl/{partie}.xml" ContentType="application/'
                  f'vnd.openxmlformats-officedocument.spreadsheetml.{genre}+xml"/>'
                  for partie, genre in (("workbook", "sheet.main"), ("styles", "styles"),
                                        ("worksheets/sheet1", "worksheet"))) + "</Types>",
    "_rels/.rels":
        f'<Relationships xmlns="{_XLSX_NS}/package/2006/relationships"><Relationship Id="rId1" '
        f'Type="{_XLSX_NS}/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>",
    "xl/workbook.xml":
        f'<workbook xmlns="{_XLSX_NS}/spreadsheetml/2006/main" '
        f'xmlns:r="{_XLSX_NS}/officeDocument/2006/relationships">'
        '<sheets><sheet name="ShintMikuji" sheetId="1" r:id="rId1"/></sheets></workbook>',
    "xl/_rels/workbook.xml.rels":
        f'<Relationships xmlns="{_XLSX_NS}/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{_XLSX_NS}/officeDocument/2006/relationships/worksheet" '
        f'Target="worksheets/sheet1.xml"/><Relationship Id="rId2" '
        f'Type="{_XLSX_NS}/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>',
    "xl/styles.xml":
        f'<styleSheet xmlns="{_XLSX_NS}/spreadsheetml/2006/main">'
        '<numFmts count="1"><numFmt numFmtId="164" formatCode="yyyy\\-mm\\-dd\\ hh:mm:ss"/></numFmts>'
        '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="2"><fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="3">'
        + "".join(f'<xf numFmtId="{n}" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
                  for n in (0, 49, 164))
        + '</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>',
}
_XLSX_A_CODER = re.compile("_(?=x[0-9A-Fa-f]{4}_)|[\x00-\x08\x0b-\x1f\ud800-\udfff\ufffe\uffff]")
XLSX_LIGNES, XLSX_CARACTERES = 1048575, 32767


def _cellule_texte(reference, valeur):
    from html import escape
    valeur = escape(_XLSX_A_CODER.sub(lambda m: "_x%04X_" % ord(m.group()), valeur))
    return f'<c r="{reference}" s="1" t="inlineStr"><is><t xml:space="preserve">{valeur}</t></is></c>'


def verifier_taille_xlsx(nombre, longueur, lang=None):
    if nombre > XLSX_LIGNES or longueur > XLSX_CARACTERES:
        raise ValueError(texte("err_xlsx_limit", lang))


def xlsx_octets(liste, lang=None):
    """Return an Excel file (.xlsx) with the columns number, code, date and time: every code is stored as text."""
    import zipfile
    liste = list(liste)
    if not all(isinstance(c, str) for c in liste):
        raise TypeError(texte("err_codes_type", lang))
    verifier_taille_xlsx(len(liste), max(map(len, liste), default=0), lang)
    entetes = (texte(cle, lang) for cle in ("csv_numero", "csv_code", "csv_date"))
    date = (time.time() + time.localtime().tm_gmtoff) / 86400 + 25569
    largeur = min(60, max([12] + [len(c) + 4 for c in liste]))
    lignes = ['<row r="1">%s</row>' % "".join(map(_cellule_texte, ("A1", "B1", "C1"), entetes))]
    lignes += [f'<row r="{i + 1}"><c r="A{i + 1}"><v>{i}</v></c>{_cellule_texte(f"B{i + 1}", c)}'
               f'<c r="C{i + 1}" s="2"><v>{date:.6f}</v></c></row>' for i, c in enumerate(liste, 1)]
    feuille = (f'<worksheet xmlns="{_XLSX_NS}/spreadsheetml/2006/main"><cols>'
               f'<col min="1" max="1" width="10" customWidth="1"/><col min="2" max="2" width="{largeur}" '
               'customWidth="1"/><col min="3" max="3" width="22" customWidth="1"/></cols><sheetData>'
               + "".join(lignes) + f'</sheetData><ignoredErrors><ignoredError sqref="B1:B{len(liste) + 1}" '
               'numberStoredAsText="1"/></ignoredErrors></worksheet>')
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as archive:
        for nom, contenu in {**_XLSX_FIXES, "xl/worksheets/sheet1.xml": feuille}.items():
            archive.writestr(nom, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + contenu)
    return tampon.getvalue()


def ecrire_xlsx(liste, chemin, lang=None):
    donnees = xlsx_octets(liste, lang)
    with open(chemin, "wb") as fichier:
        fichier.write(donnees)


def ecrire_csv(liste, chemin, lang=None):
    try:
        donnees = csv_texte(liste, lang).encode("utf-8-sig")
    except UnicodeEncodeError:
        raise ValueError(texte("err_codes_type", lang)) from None
    with open(chemin, "wb") as fichier:
        fichier.write(donnees)
