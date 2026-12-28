# -*- coding: utf-8 -*-
import itertools
import os
import string
import subprocess
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

import chaosdigits as cd  # noqa: E402
from chaosdigits import core, words  # noqa: E402

CHIFFRES, LETTRES = string.digits, string.ascii_uppercase


def cli(*args, env=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {}))
    return subprocess.run([sys.executable, "-m", "chaosdigits"] + list(args), capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=120, cwd=RACINE)


def confusions(alphabet, signes):
    etats = [core._reste_controle(c, alphabet) for c in cd.ALPHABETS[alphabet]]
    assert sorted(etats) == list(range(len(cd.ALPHABETS[alphabet])))
    fautes = set()
    for debut in cd.ALPHABETS[alphabet]:
        restes = {c: core._reste_controle(debut + c, alphabet) for c in signes}
        fautes |= {a + b for a, b in itertools.combinations(signes, 2) if restes[a] == restes[b]}
    return fautes


def echanges_manques(alphabet, signes):
    return {a + b for debut in cd.ALPHABETS[alphabet] for a, b in itertools.combinations(signes, 2)
            if core._reste_controle(debut + a + b, alphabet) == core._reste_controle(debut + b + a, alphabet)}


def test_controle_ne_neglige_aucun_signe():
    for alphabet in cd.ALPHABETS:
        for debut in cd.ALPHABETS[alphabet]:
            suites = {core._reste_controle(debut + c, alphabet) for c in CHIFFRES + LETTRES}
            assert len(suites) == len(cd.ALPHABETS[alphabet]), (alphabet, debut)
        for c in LETTRES:
            assert core._reste_controle(c.lower(), alphabet) == core._reste_controle(c, alphabet), c
        assert len({core._reste_controle("7" + c, alphabet) for c in "éüñ日한ह"}) > 1, alphabet


def test_controle_toutes_les_fautes_par_alphabet():
    for alphabet in cd.ALPHABETS:
        assert not confusions(alphabet, CHIFFRES) and not echanges_manques(alphabet, CHIFFRES), alphabet
    assert not confusions("alnum", LETTRES) and not echanges_manques("alnum", LETTRES)
    assert confusions("alnum", CHIFFRES + LETTRES) == {"0K", "1M", "5I", "7O"}
    assert confusions("lettres", LETTRES) == echanges_manques("lettres", LETTRES) == {"KO", "IM"}
    assert len(confusions("chiffres", LETTRES)) == len(echanges_manques("chiffres", LETTRES)) == 22
    chiffre_pour_lettre = [f[0] for f in confusions("chiffres", CHIFFRES + LETTRES) if f[0] in CHIFFRES]
    assert {chiffre_pour_lettre.count(c) for c in CHIFFRES} == {2, 3}
    assert confusions("lettres", CHIFFRES + LETTRES) - {"KO", "IM"} == {a + b for a, b in zip(CHIFFRES, "HNPRTUVWXY")}


def test_controle_lot_du_readme():
    for c in cd.codes("LOT-####-XXXX", 40, check=True):
        assert cd.verify(c) and cd.verify(c.lower()), c
        for i, ch in enumerate(c):
            famille = CHIFFRES if ch in CHIFFRES else LETTRES if ch in LETTRES else ""
            for autre in famille.replace(ch, ""):
                assert not cd.verify(c[:i] + autre + c[i + 1:]), (c, i, autre)
            if c[i + 1:i + 2] and ch != c[i + 1] and {ch, c[i + 1]} <= set(famille):
                assert not cd.verify(c[:i] + c[i + 1] + ch + c[i + 2:]), (c, i)
    c = cd.codes("LOT-####-XXXX", 1, check=True)[0]
    assert not cd.verify(c.replace("0001", "0010"))


def test_controle_mot_inconnu_refuse():
    for lang, nb, sep, prefixe in itertools.product(("en", "fr"), (2, 3), ("-", "", " ", "_", "."), (None, "VIP")):
        for c in cd.codes(prefixe, 5, memorable=True, words=nb, sep=sep, lang=lang, check=True):
            assert cd.verify(c, memorable=True, prefix=prefixe), c
            assert cd.verify(c.upper(), memorable=True, prefix=prefixe) and cd.verify(c, "chiffres"), c
            assert not prefixe or not cd.verify(c, memorable=True), c
    fin = cd.caractere_controle
    for debut in ("blue-tigrr-4821", "zzz-tiger-4821", "blue-4821", "blue-tiger-river-moon-4821", "blue-tigre-4821",
                  "bluf-blue-tiger-4821", "blue-tiger-482", "bluée-tiger-4821", "blue-tiger-river"):
        assert not cd.verify(debut + "-" + fin(debut, "chiffres"), memorable=True), debut
    assert not cd.verify(None, memorable=True) and not cd.verify("", memorable=True)


def test_controle_toutes_les_fautes_des_mots():
    listes = [words.MOTS[lang].split() for lang in ("en", "fr")]
    connus = set(itertools.chain(*listes))
    valeur = {c: core._reste_controle("0" + c, "chiffres") for c in string.ascii_lowercase}
    voisins = 0
    for mot in connus:
        for i, ch in enumerate(mot):
            for autre in string.ascii_lowercase:
                if autre != ch and mot[:i] + autre + mot[i + 1:] in connus:
                    voisins += 1
                    assert valeur[ch] != valeur[autre], (mot, ch, autre)
            if mot[i + 1:i + 2] not in ("", ch) and mot[:i] + mot[i + 1] + ch + mot[i + 2:] in connus:
                assert core._reste_controle(ch + mot[i + 1], "chiffres") != core._reste_controle(mot[i + 1] + ch,
                                                                                                 "chiffres"), mot
    assert voisins > 300
    for c in cd.codes(n=6, memorable=True, check=True) + cd.codes(n=6, memorable=True, check=True, words=3, lang="fr"):
        for i, ch in enumerate(c):
            famille = CHIFFRES if ch.isdigit() else string.ascii_lowercase if ch.isalpha() else ""
            for autre in famille.replace(ch, ""):
                assert not cd.verify(c[:i] + autre + c[i + 1:], memorable=True), (c, i, autre)
            if c[i + 1:i + 2] and ch != c[i + 1] and {ch, c[i + 1]} <= set(famille):
                assert not cd.verify(c[:i] + c[i + 1] + ch + c[i + 2:], memorable=True), (c, i)


if __name__ == "__main__":
    for nom, test in list(globals().items()):
        if nom.startswith("test_") and callable(test):
            test()
            print(f"OK  {nom}")
    print("TOUS LES TESTS SONT PASSÉS")
