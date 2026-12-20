# -*- coding: utf-8 -*-
"""
Tests du moulin mathématique (sans interface, sans Windows) :
    python tests/test_moulin.py
Vérifie : 27 formules, uniformité (chi-deux), absence de corrélation,
avalanche, conversion ASCII, et qu'aucun mot de l'état ne reste figé.
"""
import math
import os
import sys
import types

# customtkinter n'est pas nécessaire pour tester le moulin : on le remplace par un faux module
faux = types.ModuleType("customtkinter")
faux.__getattr__ = lambda nom: object
sys.modules["customtkinter"] = faux
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import main as m  # noqa: E402

assert len(m.FORMULES) == 27 and len(m.SOURCES) == 33

# 1) chaque formule renvoie un entier 64 bits, même sur les cas limites
for nom, f in m.FORMULES:
    for x in (0, 1, m.M64, 0x8000000000000000, int.from_bytes(os.urandom(8), "little")):
        y = f(x)
        assert isinstance(y, int) and 0 <= y <= m.M64, (nom, x)

# 2) conversion ASCII : tout < 128
for v in (123, -5, 3.14, "héllo ° é", b"\xff\x00", (1, "à"), None):
    assert all(b < 128 for b in m.vers_ascii(v)), v

# 3) aucun mot de l'état ne reste figé (défaut corrigé en v2)
mo = m.MoulinMathematique(b"test")
for _ in range(500):
    mo.tour()
avant = list(mo.s)
for _ in range(50):
    mo.tour()
assert all(a != b for a, b in zip(avant, mo.s)), "un mot de l'état est figé"

# 4) statistiques sur 200 000 chiffres (graines pauvres et riches)
chiffres = []
for i in range(200):
    graine = (b"ECHEC;" + str(i).encode()) if i % 3 == 0 else os.urandom(24).hex().encode()
    mo = m.MoulinMathematique(graine)
    for _ in range(1500):
        mo.tour()
    chiffres += [int(c) for c in mo.chiffres(1000)]
N = len(chiffres)
chi = sum((chiffres.count(d) - N / 10) ** 2 / (N / 10) for d in range(10))
moy = sum(chiffres) / N
auto = (sum((chiffres[i] - moy) * (chiffres[i + 1] - moy) for i in range(N - 1))
        / sum((x - moy) ** 2 for x in chiffres))
print(f"chi2 = {chi:.1f} (< 21.7 attendu, 9 ddl) ; autocorrélation = {auto:+.4f}")
assert chi < 21.7 and abs(auto) < 4 / math.sqrt(N)

# 5) avalanche : deux graines proches -> sorties différentes
a, b = m.MoulinMathematique(b"graine-A"), m.MoulinMathematique(b"graine-B")
for _ in range(100):
    a.tour(); b.tour()
da, db = a.chiffres(200), b.chiffres(200)
assert sum(x == y for x, y in zip(da, db)) < 50
print("TOUS LES TESTS SONT PASSÉS")
