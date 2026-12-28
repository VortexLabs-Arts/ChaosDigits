import random
import sys
import time

sys.path.insert(0, sys.argv[1])
from chaosdigits.ui import fenetre  # noqa: E402

app = fenetre.App(effets="complets")
fin = time.time() + 1.5
while time.time() < fin:
    app.update()
    time.sleep(.01)
aquarium = app.aquarium
libres = aquarium.masque.count(0)
aquarium.arreter()


def mesurer(action, duree):
    debut, mur = time.process_time(), time.perf_counter()
    action()
    return round((time.process_time() - debut) * 1000 / duree, 2), round((time.perf_counter() - mur) * 1000 / duree, 2)


def images():
    for _ in range(1500):
        aquarium.rendu(1 / 15)
        app.update_idletasks()


def repos():
    fin = time.time() + 6
    while time.time() < fin:
        app.update()
        time.sleep(.005)


for graine in (1, 2):
    random.seed(graine)
    aquarium.poissons, aquarium.bulles = [], []
    aquarium.appliquer("aucun")
    aquarium.appliquer("complets")
    aquarium.arreter()
    print(sys.argv[1], "graine", graine, "ms par image (processeur, durée)", *mesurer(images, 1500),
          "poissons", len(aquarium.poissons), "cases libres", libres, "haut", aquarium.haut, "ch", aquarium.ch, flush=True)
aquarium.appliquer("aucun")
print(sys.argv[1], "repos, ms par seconde", *mesurer(repos, 6), flush=True)
