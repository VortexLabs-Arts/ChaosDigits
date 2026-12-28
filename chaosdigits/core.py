# -*- coding: utf-8 -*-
import base64
import contextlib
import hashlib
import hmac
import re
import secrets
import threading

from .i18n import langue, texte
from .words import EXEMPLE_MOTS, EXEMPLE_NOMBRE, MOTS

MODES = ("secure", "chaos")


ALPHABETS = {
    "chiffres": "0123456789",
    "lettres": "ABCDEFGHJKLMNPQRSTUVWXYZ",
    "alnum": "23456789ABCDEFGHJKLMNPQRSTUVWXYZ",
}
ALIAS_ALPHABETS = {"digits": "chiffres", "letters": "lettres"}
REMPLISSAGE = {"chiffres": "4821937560", "lettres": "KPMQRHTWNFCJVBZDLGSAYEXU",
               "alnum": "7K3P9QM4C2HXR6TWNF8JV5BZDLGSAYEU"}
SEPARATEURS = ("-", "", " ", "_", ".")
LONGUEURS = tuple(range(2, 25))


def _alphabet_valide(alphabet, lang):
    if isinstance(alphabet, str):
        alphabet = ALIAS_ALPHABETS.get(alphabet, alphabet)
        if alphabet in ALPHABETS:
            return alphabet
    raise ValueError(texte("err_alphabet", lang))


def _texte_valide(valeur, lang):
    if not isinstance(valeur, str):
        raise TypeError(texte("err_motif_type", lang))
    if any("\ud800" <= c <= "\udfff" for c in valeur):
        raise ValueError(texte("err_motif_type", lang))


def _nombre_valide(n, lang):
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError(texte("err_n_type", lang))
    if n < 1:
        raise ValueError(texte("err_n_min", lang))
    if n > 10000000:
        raise ValueError(texte("err_n_max", lang))


def _analyser(motif):
    modele, forme, nb_x, numero, i = [], [], 0, False, 0
    while i < len(motif):
        c = motif[i]
        if c == "\\" and motif[i + 1:i + 2] in ("X", "#", "\\"):
            c = motif[i + 1]
            modele.append(c)
            forme.append(c)
            i += 2
            continue
        if c == "X":
            modele.append("{%d}" % nb_x)
            forme.append("\x01")
            nb_x += 1
        elif c == "#":
            j = i
            while j < len(motif) and motif[j] == "#":
                j += 1
            modele.append("{N:0%dd}" % (j - i))
            forme.append("\x02" * (j - i))
            numero = True
            i = j
            continue
        else:
            modele.append("{{" if c == "{" else "}}" if c == "}" else c)
            forme.append(c)
        i += 1
    return "".join(modele), nb_x, numero, "".join(forme)


def motif_simple(prefixe="", separateur="-", longueur=5, lang=None):
    """Build a pattern from the 3 simple fields: motif_simple("PROMO", "-", 5) -> "PROMO-XXXXX"."""
    _texte_valide(prefixe, lang)
    _texte_valide(separateur, lang)
    if isinstance(longueur, bool) or not isinstance(longueur, int) or longueur < 1:
        raise ValueError(texte("err_length", lang))
    if longueur <= 6 or not separateur:
        taille = longueur
    else:
        taille = next((t for t in (5, 4, 3) if longueur % t == 0), 5)
    groupes = [taille] * (longueur // taille) + ([longueur % taille] if longueur % taille else [])
    corps = separateur.join("X" * g for g in groupes)
    prefixe = prefixe.replace("\\", "\\\\").replace("X", "\\X").replace("#", "\\#")
    return prefixe + separateur + corps if prefixe else corps


def _separateur_controle(motif):
    for c in reversed(motif):
        if not c.isalnum() and c not in "#\\":
            return c
    return "-"


def _remplissage(alphabet, nb_x):
    modele = REMPLISSAGE[alphabet]
    return (modele * (nb_x // len(modele) + 1))[:nb_x]


_DAMM10 = ("0317598642", "7092154863", "4206871359", "1750983426", "6123045978",
           "3674209581", "5869720134", "8945362017", "9438617205", "2581436790")
_TABLES = {}


def _fois_deux(x, bits, poly):
    x <<= 1
    return x ^ poly if x >> bits else x


def _table_controle(alphabet):
    table = _TABLES.get(alphabet)
    if table is None:
        if alphabet == "chiffres":
            table = [[int(c) for c in ligne] for ligne in _DAMM10]
        elif alphabet == "alnum":
            table = [[_fois_deux(x ^ y, 5, 0b100101) for y in range(32)] for x in range(32)]
        else:
            table = [[_fois_deux((x // 3) ^ (y // 3), 3, 0b1011) * 3 + (2 * (x % 3 - y % 3)) % 3
                      for y in range(24)] for x in range(24)]
        _TABLES[alphabet] = table
    return table


_EQUIVALENTS = {
    "chiffres": ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "29215859637068312374404105"),
    "lettres": ("0123456789OI", "HNPRTUVWXYKM"),
    "alnum": ("01OI", "KM75"),
}
_INDEX = {nom: dict(zip(s + _EQUIVALENTS[nom][0], map(s.index, s + _EQUIVALENTS[nom][1])))
          for nom, s in ALPHABETS.items()}


def _reste_controle(texte_code, alphabet):
    table, index, r = _table_controle(alphabet), _INDEX[alphabet], 0
    for c in texte_code.upper():
        if c in index:
            r = table[r][index[c]]
        elif c.isalnum():
            r = table[r][ord(c) % len(table)]
    return r


def caractere_controle(texte_code, alphabet="alnum"):
    alphabet = _alphabet_valide(alphabet, None)
    return ALPHABETS[alphabet][_reste_controle(texte_code, alphabet)]


_FORME_MEMORABLE = re.compile(r"[\W_]*([a-z]+(?:[\W_]+[a-z]+)*)[\W_]*[0-9]{4}[\W_]*[0-9]")


def _mots_connus(code_memorable, prefixe):
    prefixe = prefixe.strip().lower()
    code_memorable = code_memorable.lower()
    forme = _FORME_MEMORABLE.fullmatch(code_memorable[len(prefixe):])
    if forme is None or not code_memorable.startswith(prefixe):
        return False
    mots = re.split(r"[\W_]+", forme.group(1))
    for liste in MOTS.values():
        liste = set(liste.split())
        if 2 <= len(mots) <= 3 and liste.issuperset(mots):
            return True
        if len(mots) == 1 and re.fullmatch("(?:%s){2,3}" % "|".join(liste), mots[0]):
            return True
    return False


def verify(code_a_verifier, alphabet="alnum", *, memorable=False, prefix=None):
    """Check the check character of a code: verify("EKL-7K3P-F") -> True or False.

    alphabet: the one used to create the code ("alnum" by default). Upper and lower case count as the same letter.
    memorable=True: for codes made with memorable=True (prefix is their prefix): every word must be in the word lists.
    """
    alphabet = "chiffres" if memorable else _alphabet_valide(alphabet, None)
    if not isinstance(code_a_verifier, str):
        return False
    code_a_verifier = code_a_verifier.strip()
    return (sum(map(str.isalnum, code_a_verifier)) >= 2 and _reste_controle(code_a_verifier, alphabet) == 0
            and (not memorable or _mots_connus(code_a_verifier, prefix or "")))


_MOTS_GENANTS = (
    "QU5VUyxBUlNDSCxBUlNFLEFTUyxBU1NIT0xFLEJBU1RBUkQsQklUQ0gsQklURSxCT0xMT0NLUyxCT09CUyxCT1VHTk9VTCxCUkFOTEUsQlJB"
    "TkxFVVIsQ0FCUk9OLENBWlpPLENIQVRURSxDSElOR0FEQSxDSElOR0FSLENPQ0ssQ09HTElPTkUsQ09KT05FUyxDT04sQ09OTkFSRCxDT05O"
    "QVNTRSxDT05ORSxDT05PLENSQVAsQ1VMLENVTE8sQ1VNLENVTlQsRElDSyxESUxETyxFTkNVTEUsRU5DVUxFUixGQUcsRkFHR09ULEZJQ0ss"
    "RklDS0VOLEZJR0EsRk9UWkUsRk9VVFJFLEZST0NJTyxGVUNLLEZVQ0tFUixGVUNLSU5HLEdJTElQT0xMQVMsSElUTEVSLEhVUkUsSklaWixK"
    "T0RFUixKT0RJRE8sS0tLLE1BUklDT04sTUVSREEsTUVSREUsTUlFUkRBLE1JTkNISUEsTU9FU0UsTU9USEVSRlVDS0VSLE5BWkksTkVHUkUs"
    "TklHR0EsTklHR0VSLE5JUVVFLE5JUVVFUixOVVRURSxQRURFLFBFRE8sUEVOREVKTyxQRU5JUyxQSU1NRUwsUElOQ0hFLFBJU1MsUE9MTEEs"
    "UE9STixQVVNTWSxQVVRBLFBVVEFJTixQVVRFLFBVVE8sUFVUVEFOQSxSQVBFLFJBUElTVCxSRVRBUkQsU0FMQVVELFNBTE9QRSxTQ0hFSVNT"
    "LFNDSEVJU1NFLFNDSExBTVBFLFNDSFdVQ0hURUwsU0VYLFNFWFksU0hJVCxTTFVULFNQRVJNLFNUUk9OWk8sU1VDSyxUQVBFVFRFLFRFVFRF"
    "LFRFVUIsVElUUyxUUk9JQSxUV0FULFZBRkZBTkNVTE8sVkVSR0EsV0FOSyxXQU5LRVIsV0hPUkUsV0lDSFNFUixaT0IsWk9SUkE="
)
_LEET = str.maketrans("01345", "OIEAS")
_NON_ALNUM = re.compile(r"[^A-Z0-9]+")
_FILTRE = []


def mots_genants():
    return base64.b64decode(_MOTS_GENANTS).decode("ascii").split(",")


def _regex_trie(mots):
    arbre = {}
    for mot in mots:
        noeud = arbre
        for c in mot:
            noeud = noeud.setdefault(c, {})
        noeud[""] = {}

    def motif(noeud):
        branches = [re.escape(c) + motif(suite) for c, suite in sorted(noeud.items()) if c]
        if "" in noeud:
            return "(?:" + "|".join(branches) + ")?" if branches else ""
        return branches[0] if len(branches) == 1 else "(?:" + "|".join(branches) + ")"
    return motif(arbre)


def _filtre():
    if not _FILTRE:
        _FILTRE.append(re.compile("(?=(" + _regex_trie(mots_genants()) + "))"))
    return _FILTRE[0]


def _masque(forme):
    return [c == "\x01" for c in forme.upper() if c in "\x01\x02" or ("A" <= c <= "Z" or "0" <= c <= "9")]


def contient_mot_genant(texte_code, masque=None):
    brut = _NON_ALNUM.sub("", texte_code.upper())
    if brut.isdigit():
        return False
    if masque is not None and len(masque) != len(brut):
        masque = None
    for m in _filtre().finditer(brut.translate(_LEET)):
        if masque is None or any(masque[m.start():m.start() + len(m.group(1))]):
            return True
    return False


class Tirage:

    def __init__(self, octets):
        self.octets = octets

    def symboles(self, alphabet, k):
        taille = len(alphabet)
        limite = 256 - 256 % taille
        sortie = []
        while len(sortie) < k:
            for b in self.octets(2 * (k - len(sortie)) + 8):
                if b < limite:
                    sortie.append(alphabet[b % taille])
                    if len(sortie) == k:
                        break
        return sortie

    def entier_sous(self, borne):
        if borne <= 1:
            return 0
        bits = (borne - 1).bit_length()
        while True:
            x = int.from_bytes(self.octets((bits + 7) // 8), "big") & ((1 << bits) - 1)
            if x < borne:
                return x


class HmacDrbg:

    MAX_DEMANDE = 1 << 16
    MAX_REENSEMENCEMENT = 1 << 48

    def __init__(self, entropie, nonce=b"", personnalisation=b""):
        if len(entropie) < 32:
            raise ValueError("HMAC-DRBG needs at least 32 bytes of entropy.")
        self._k, self._v = b"\x00" * 32, b"\x01" * 32
        self._maj(bytes(entropie) + bytes(nonce) + bytes(personnalisation))
        self._compteur = 1

    def _maj(self, donnees=b""):
        self._k = hmac.new(self._k, self._v + b"\x00" + donnees, hashlib.sha256).digest()
        self._v = hmac.new(self._k, self._v, hashlib.sha256).digest()
        if donnees:
            self._k = hmac.new(self._k, self._v + b"\x01" + donnees, hashlib.sha256).digest()
            self._v = hmac.new(self._k, self._v, hashlib.sha256).digest()

    def reensemencer(self, entropie, additionnel=b""):
        self._maj(bytes(entropie) + bytes(additionnel))
        self._compteur = 1

    def generer(self, n, additionnel=b""):
        if not 0 <= n <= self.MAX_DEMANDE:
            raise ValueError("HMAC-DRBG request too large.")
        if self._compteur > self.MAX_REENSEMENCEMENT:
            raise RuntimeError("HMAC-DRBG must be reseeded.")
        if additionnel:
            self._maj(additionnel)
        sortie = bytearray()
        while len(sortie) < n:
            self._v = hmac.new(self._k, self._v, hashlib.sha256).digest()
            sortie += self._v
        self._maj(additionnel)
        self._compteur += 1
        return bytes(sortie[:n])

    def octets(self, n):
        morceaux = []
        while n > 0:
            morceaux.append(self.generer(min(n, self.MAX_DEMANDE)))
            n -= self.MAX_DEMANDE
        return b"".join(morceaux)


TIRAGE_SUR = Tirage(secrets.token_bytes)
_VERROU = threading.Lock()


def _verifier_options(motif, n, alphabet, check, start, memorable, words, sep, mode, lang):
    _nombre_valide(n, lang)
    if mode not in MODES:
        raise ValueError(texte("err_mode", lang))
    if isinstance(start, bool) or not isinstance(start, int) or start < 0:
        raise ValueError(texte("err_start", lang))
    if memorable:
        if not isinstance(words, int) or words not in (2, 3):
            raise ValueError(texte("err_words", lang))
        _texte_valide("" if motif is None else motif, lang)
        _texte_valide(sep, lang)
        if check and any(map(str.isalnum, sep)):
            raise ValueError(texte("err_sep", lang))
        return None
    alphabet = _alphabet_valide(alphabet, lang)
    _texte_valide(motif, lang)
    modele, nb_x, numero, forme = _analyser(motif)
    if nb_x == 0:
        raise ValueError(texte("err_no_x", lang))
    total = len(ALPHABETS[alphabet]) ** nb_x
    if not numero and n > total - 1:
        raise ValueError(texte("err_short", lang))
    return alphabet, modele, nb_x, numero, forme, total


def _generer(motif, n, alphabet, safe, check, registre, start, memorable, mots, sep, lang, mode):
    lang = langue(lang) if lang is not None else "en"
    analyse = _verifier_options(motif, n, alphabet, check, start, memorable, mots, sep, mode, lang)
    if mode == "chaos":
        from . import chaos
        tirage = chaos.tirage()
    else:
        tirage = TIRAGE_SUR
    if registre in (None, False):
        contexte = contextlib.nullcontext()
    else:
        from .registry import ouvrir_registre
        contexte = ouvrir_registre(registre, lang)
    with contexte as base, _VERROU:
        if memorable:
            cle = "memorable:" + (motif or "") + sep + str(mots) + (":C" if check else "")
            sortie = _memorables(tirage, motif, n, mots, sep, check, base, lang)
        else:
            alphabet, modele, nb_x, numero, forme, total = analyse
            cle = alphabet + ":" + motif + (":C" if check else "")
            if numero:
                sortie = _numerotes(tirage, modele, nb_x, forme, motif, n, alphabet, safe, check, base,
                                    start, lang)
            else:
                utilises = base.compter(cle) if base else 0
                if n > total - 1 - utilises:
                    raise ValueError(texte("err_full", lang))
                sortie = _uniques(tirage, modele, nb_x, forme, motif, n, alphabet, safe, check, base, total,
                                  utilises, lang)
        if base:
            base.ajouter(sortie, cle)
    return sortie


def _uniques(m, modele, nb_x, forme, motif, n, alphabet, safe, check, base, total, utilises, lang):
    symboles = ALPHABETS[alphabet]
    interdit = _remplissage(alphabet, nb_x)
    sep_c = _separateur_controle(motif) if check else ""
    masque = _masque(forme + sep_c + "\x01" if check else forme) if safe else None

    def aleatoire():
        while True:
            flux = m.symboles(symboles, max(16, n) * nb_x)
            for i in range(0, len(flux), nb_x):
                yield flux[i:i + nb_x]

    dense = 2 * (n + utilises + 1) > total
    source = _tirage_dense(m, symboles, nb_x, total) if dense else aleatoire()
    sortie, vus, attente, essais = [], set(), [], 0
    while len(sortie) < n:
        try:
            chars = next(source)
        except StopIteration:
            raise ValueError(texte("err_full" if utilises or safe else "err_short", lang)) from None
        essais += 1
        if not dense and essais > 50 * n + 20000:
            dense, essais = True, 0
            source = _tirage_dense(m, symboles, nb_x, total)
            continue
        if "".join(chars) == interdit:
            continue
        c = modele.format(*chars)
        if check:
            c += sep_c + symboles[_reste_controle(c, alphabet)]
        if c in vus:
            continue
        vus.add(c)
        if safe and contient_mot_genant(c, masque):
            continue
        if base is None:
            sortie.append(c)
            continue
        attente.append(c)
        if len(attente) >= n - len(sortie) or dense:
            deja = base.deja_donnes(attente)
            sortie.extend(x for x in attente if x not in deja)
            attente = []
    return sortie[:n]


def _numerotes(m, modele, nb_x, forme, motif, n, alphabet, safe, check, base, start, lang):
    symboles = ALPHABETS[alphabet]
    interdit = list(_remplissage(alphabet, nb_x))
    sep_c = _separateur_controle(motif) if check else ""
    masque = _masque(forme + sep_c + "\x01" if check else forme) if safe else None
    sortie = []
    for i in range(n):
        for _ in range(2000):
            chars = m.symboles(symboles, nb_x)
            if chars == interdit:
                continue
            c = modele.format(*chars, N=start + i)
            if check:
                c += sep_c + symboles[_reste_controle(c, alphabet)]
            if safe and contient_mot_genant(c, masque):
                continue
            if base is not None and base.deja_donnes([c]):
                continue
            sortie.append(c)
            break
        else:
            raise ValueError(texte("err_full", lang))
    return sortie


def _memorables(m, prefixe, n, mots, sep, check, base, lang):
    liste = MOTS.get(lang, MOTS["en"]).split()
    exemple_interdit = exemple(prefixe, memorable=True, words=mots, sep=sep, check=check, lang=lang)
    debut = prefixe + sep if prefixe else ""
    sep_c = sep or "-"
    sortie, vus = [], set()
    while len(sortie) < n:
        attente = []
        for _ in range(n - len(sortie)):
            morceaux = [liste[m.entier_sous(len(liste))] for _ in range(mots)]
            c = debut + sep.join(morceaux + ["%04d" % m.entier_sous(10000)])
            if check:
                c += sep_c + ALPHABETS["chiffres"][_reste_controle(c, "chiffres")]
            if c in vus or c == exemple_interdit:
                continue
            vus.add(c)
            attente.append(c)
        deja = base.deja_donnes(attente) if base is not None else ()
        sortie.extend(c for c in attente if c not in deja)
    return sortie


def _tirage_dense(tirage, symboles, nb_x, n):
    total, base, permutes = len(symboles) ** nb_x, len(symboles), {}
    for i in range(n):
        j = i + tirage.entier_sous(total - i)
        permutes[i], permutes[j] = permutes.get(j, j), permutes.get(i, i)
        x, chiffres = permutes[i], []
        for _ in range(nb_x):
            x, r = divmod(x, base)
            chiffres.append(symboles[r])
        yield chiffres


def code(motif, alphabet="alnum", **options):
    """Return one code: every X of the pattern becomes a random character.

    code("EKL-XXXX") -> "EKL-7K3P". Same options as codes().
    """
    return codes(motif, 1, alphabet, **options)[0]


def codes(motif=None, n=1, alphabet="alnum", *, safe=True, check=False, registry=None, start=1, memorable=False,
          words=2, sep="-", lang=None, mode="secure"):
    """Return a list of n different codes built on the pattern.

    codes("EKL-XXXX", 50) -> 50 unique codes. alphabet: "digits", "letters" or "alnum" (default).
    # becomes a running number (start=1). safe=True skips embarrassing words, check=True adds a Damm
    check character (see verify), registry="codes.db" never returns a code already given,
    memorable=True gives codes like blue-tiger-4821 (words=2 or 3, pattern = prefix).
    mode="secure" (default) draws from os.urandom through the secrets module; mode="chaos" also
    reads the computer's sensors and mixes them with os.urandom(32) (blake2b, then HMAC-DRBG).
    lang chooses the language of error messages and memorable words ("en" by default).
    """
    return _generer(motif, n, alphabet, safe, check, registry, start, memorable, words, sep, lang, mode)


def exemple(motif=None, alphabet="alnum", *, check=False, start=1, memorable=False, words=2, sep="-", lang=None):
    """Return the example code, always the same for a pattern: codes() never returns it."""
    lang = langue(lang) if lang is not None else "en"
    analyse = _verifier_options(motif, 1, alphabet, check, start, memorable, words, sep, "secure", lang)
    if memorable:
        mots = EXEMPLE_MOTS.get(lang, EXEMPLE_MOTS["en"])[:words]
        c = (motif + sep if motif else "") + sep.join(list(mots) + [EXEMPLE_NOMBRE])
        return c + (sep or "-") + caractere_controle(c, "chiffres") if check else c
    alphabet, modele, nb_x = analyse[:3]
    c = modele.format(*_remplissage(alphabet, nb_x), N=start)
    return c + _separateur_controle(motif) + caractere_controle(c, alphabet) if check else c
