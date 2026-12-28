# -*- coding: utf-8 -*-
import io
import re

from .i18n import texte


_QR_M = {1: (10, ((1, 16),)), 2: (16, ((1, 28),)), 3: (26, ((1, 44),)), 4: (18, ((2, 32),)),
         5: (24, ((2, 43),)), 6: (16, ((4, 27),)), 7: (18, ((4, 31),)), 8: (22, ((2, 38), (2, 39))),
         9: (22, ((3, 36), (2, 37))), 10: (26, ((4, 43), (1, 44)))}
_QR_ALIGNEMENT = {1: (), 2: (6, 18), 3: (6, 22), 4: (6, 26), 5: (6, 30), 6: (6, 34), 7: (6, 22, 38),
                  8: (6, 24, 42), 9: (6, 26, 46), 10: (6, 28, 50)}
_GF_EXP, _GF_LOG = [0] * 512, [0] * 256


def _gf_init():
    x = 1
    for i in range(255):
        _GF_EXP[i] = x
        _GF_LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
    for i in range(255, 512):
        _GF_EXP[i] = _GF_EXP[i - 255]


_gf_init()


def _rs_reste(donnees, degre):
    generateur = [1]
    for i in range(degre):
        suivant = [0] * (len(generateur) + 1)
        for j, g in enumerate(generateur):
            suivant[j] ^= g
            if g:
                suivant[j + 1] ^= _GF_EXP[_GF_LOG[g] + i]
        generateur = suivant
    reste = [0] * degre
    for octet in donnees:
        facteur = octet ^ reste[0]
        reste = reste[1:] + [0]
        if facteur:
            lf = _GF_LOG[facteur]
            for j in range(degre):
                if generateur[j + 1]:
                    reste[j] ^= _GF_EXP[lf + _GF_LOG[generateur[j + 1]]]
    return reste


def _qr_mots(octets, lang):
    for version in range(1, 11):
        ec, blocs = _QR_M[version]
        capacite = sum(nb * d for nb, d in blocs)
        bits_compte = 8 if version < 10 else 16
        if 4 + bits_compte + 8 * len(octets) <= capacite * 8:
            break
    else:
        raise ValueError(texte("err_qr_long", lang))
    bits = "0100" + format(len(octets), "0%db" % bits_compte) + "".join(format(o, "08b") for o in octets)
    bits += "0" * min(4, capacite * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    donnees = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    donnees += [0xEC, 0x11] * ((capacite - len(donnees)) // 2 + 1)
    donnees = donnees[:capacite]
    morceaux, corrections, i = [], [], 0
    for nb, taille in blocs:
        for _ in range(nb):
            morceaux.append(donnees[i:i + taille])
            corrections.append(_rs_reste(donnees[i:i + taille], ec))
            i += taille
    sortie = []
    for k in range(max(len(b) for b in morceaux)):
        sortie.extend(b[k] for b in morceaux if k < len(b))
    for k in range(ec):
        sortie.extend(b[k] for b in corrections)
    return version, sortie


def _qr_penalite(m):
    n, total = len(m), 0
    lignes = ["".join("1" if v else "0" for v in ligne) for ligne in m]
    colonnes = ["".join(ligne[x] for ligne in lignes) for x in range(n)]
    for chaine in lignes + colonnes:
        for serie in re.findall(r"0{5,}|1{5,}", chaine):
            total += len(serie) - 2
        total += 40 * (chaine.count("10111010000") + chaine.count("00001011101"))
    for y in range(n - 1):
        a, b = lignes[y], lignes[y + 1]
        for x in range(n - 1):
            if a[x] == a[x + 1] == b[x] == b[x + 1]:
                total += 3
    sombres = sum(ligne.count("1") for ligne in lignes)
    total += 10 * (abs(sombres * 20 - n * n * 10) // (n * n))
    return total


def qr_matrice(texte_code, lang=None):
    """Renvoie le QR code (niveau M, versions 1 à 10) sous forme de lignes de booléens, True = noir."""
    if not isinstance(texte_code, str):
        raise TypeError(texte("err_qr_text", lang))
    try:
        octets = texte_code.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(texte("err_qr_text", lang)) from None
    version, mots = _qr_mots(octets, lang)
    n = 17 + 4 * version
    m = [[False] * n for _ in range(n)]
    fonction = [[False] * n for _ in range(n)]

    def poser(x, y, sombre):
        m[y][x] = sombre
        fonction[y][x] = True

    for i in range(n):
        poser(6, i, i % 2 == 0)
        poser(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                if 0 <= cx + dx < n and 0 <= cy + dy < n:
                    poser(cx + dx, cy + dy, max(abs(dx), abs(dy)) not in (2, 4))
    positions = _QR_ALIGNEMENT[version]
    for ax in positions:
        for ay in positions:
            if (ax, ay) in ((6, 6), (6, positions[-1]), (positions[-1], 6)):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    poser(ax + dx, ay + dy, max(abs(dx), abs(dy)) != 1)

    def format_bits(masque):
        reste = masque
        for _ in range(10):
            reste = (reste << 1) ^ ((reste >> 9) * 0x537)
        bits = (masque << 10 | reste) ^ 0x5412
        for i in range(6):
            poser(8, i, bits >> i & 1)
        poser(8, 7, bits >> 6 & 1)
        poser(8, 8, bits >> 7 & 1)
        poser(7, 8, bits >> 8 & 1)
        for i in range(9, 15):
            poser(14 - i, 8, bits >> i & 1)
        for i in range(8):
            poser(n - 1 - i, 8, bits >> i & 1)
        for i in range(8, 15):
            poser(8, n - 15 + i, bits >> i & 1)
        poser(8, n - 8, True)

    format_bits(0)
    if version >= 7:
        reste = version
        for _ in range(12):
            reste = (reste << 1) ^ ((reste >> 11) * 0x1F25)
        bits = version << 12 | reste
        for i in range(18):
            a, b = n - 11 + i % 3, i // 3
            poser(a, b, bits >> i & 1)
            poser(b, a, bits >> i & 1)
    i, total_bits = 0, len(mots) * 8
    droite = n - 1
    while droite >= 1:
        if droite == 6:
            droite = 5
        for vert in range(n):
            for j in range(2):
                x = droite - j
                y = n - 1 - vert if (droite + 1) & 2 == 0 else vert
                if not fonction[y][x] and i < total_bits:
                    m[y][x] = bool(mots[i >> 3] >> (7 - (i & 7)) & 1)
                    i += 1
        droite -= 2
    conditions = (lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0,
                  lambda x, y: (x + y) % 3 == 0, lambda x, y: (x // 3 + y // 2) % 2 == 0,
                  lambda x, y: x * y % 2 + x * y % 3 == 0, lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
                  lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0)
    meilleur = None
    for numero, condition in enumerate(conditions):
        format_bits(numero)
        essai = [[m[y][x] ^ (not fonction[y][x] and condition(x, y)) for x in range(n)] for y in range(n)]
        score = _qr_penalite(essai)
        if meilleur is None or score < meilleur[0]:
            meilleur = (score, numero, essai)
    format_bits(meilleur[1])
    essai = meilleur[2]
    for y in range(n):
        for x in range(n):
            if fonction[y][x]:
                essai[y][x] = m[y][x]
    return essai


def png_noir_blanc(matrice, echelle=8, marge=4):
    import struct
    import zlib
    n = len(matrice)
    cote = (n + 2 * marge) * echelle
    lignes = bytearray()
    vide = [False] * marge
    for ligne in [[False] * (n + 2 * marge)] * marge + [vide + r + vide for r in matrice] + \
            [[False] * (n + 2 * marge)] * marge:
        bits = "".join("0" * echelle if v else "1" * echelle for v in ligne)
        bits += "1" * (-len(bits) % 8)
        octets = b"\x00" + int(bits, 2).to_bytes(len(bits) // 8, "big")
        lignes += octets * echelle

    def bloc(type_bloc, donnees):
        return (struct.pack(">I", len(donnees)) + type_bloc + donnees
                + struct.pack(">I", zlib.crc32(type_bloc + donnees) & 0xFFFFFFFF))
    return (b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", cote, cote, 1, 0, 0, 0, 0))
            + bloc(b"IDAT", zlib.compress(bytes(lignes), 9)) + bloc(b"IEND", b""))


def qr_png(texte_code, fichier=None, echelle=8, lang=None):
    """Make the PNG image of a text's QR code: qr_png("EKL-7K3P", "file.png"). Returns the PNG bytes."""
    donnees = png_noir_blanc(qr_matrice(texte_code, lang), echelle)
    if fichier is not None:
        with open(fichier, "wb") as f:
            f.write(donnees)
    return donnees


def nom_fichier_qr(texte_code, pris=None):
    nom = re.sub(r"[^A-Za-z0-9._-]+", "_", texte_code).strip("._") or "code"
    if pris is not None:
        base, i = nom, 2
        while nom.lower() in pris:
            nom, i = f"{base}-{i}", i + 1
        pris.add(nom.lower())
    return nom + ".png"


def qr_zip(liste, fichier=None, lang=None):
    import zipfile
    tampon = io.BytesIO()
    pris = set()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as archive:
        for c in liste:
            image = qr_png(c, lang=lang)
            archive.writestr(nom_fichier_qr(c, pris), image)
    donnees = tampon.getvalue()
    if fichier is not None:
        with open(fichier, "wb") as f:
            f.write(donnees)
    return donnees
