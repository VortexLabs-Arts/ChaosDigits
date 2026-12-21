# -*- coding: utf-8 -*-
import gc
import os
import socket
import sys
import tempfile
import threading
import time

M64 = 0xFFFFFFFFFFFFFFFF


class Contexte:

    def __init__(self, ps=None, souris=None, pos=None, molette=None, touches=None, racine="/"):
        self.ps = ps
        self.racine = racine
        self.souris = souris or []
        self.pos = pos
        self.molette = molette or []
        self.touches = touches or []


def lire_jitter(ctx, echantillons=1024):
    durees = []
    for _ in range(echantillons):
        t0 = time.perf_counter_ns()
        acc = 0
        for i in range(300):
            acc = (acc * 31 + i * i) & M64
        durees.append(time.perf_counter_ns() - t0)
    return durees, (f"{echantillons} mesures : min {min(durees)} ns, "
                    f"max {max(durees)} ns, moy {sum(durees) // len(durees)} ns")


def lire_collisions_threads(ctx):
    compteur, N, NB = [0], 20000, 6

    def travail():
        for _ in range(N):
            v = compteur[0]
            compteur[0] = v + 1

    ancien = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        threads = [threading.Thread(target=travail) for _ in range(NB)]
        t0 = time.perf_counter_ns()
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        duree = time.perf_counter_ns() - t0
    finally:
        sys.setswitchinterval(ancien)
    perdues = N * NB - compteur[0]
    return ([perdues, duree, compteur[0], threading.active_count()],
            f"{perdues} collisions sur {N * NB} incréments ({duree // 1000000} ms)")


def lire_pile_gc(ctx):
    cadres, threads = [], 0
    for tid, cadre in sys._current_frames().items():
        threads += 1
        niveau = 0
        while cadre is not None and niveau < 40:
            cadres += [tid, cadre.f_code.co_name, cadre.f_lineno, id(cadre)]
            cadre, niveau = cadre.f_back, niveau + 1
    t0 = time.perf_counter_ns()
    collectes = gc.collect()
    duree = time.perf_counter_ns() - t0
    valeurs = (cadres + list(gc.get_count()) + list(gc.get_threshold())
               + [repr(gc.get_stats()), len(gc.get_objects()), collectes, duree, sys.getrecursionlimit()])
    return valeurs, (f"{len(cadres) // 4} cadres sur {threads} threads ; GC : "
                     f"{len(gc.get_objects())} objets suivis, collecte en {duree // 1000} µs")


def lire_drift(ctx):
    base_t, base_p = time.time_ns(), time.perf_counter_ns()
    base_m = time.monotonic_ns()
    ecarts = []
    for _ in range(60):
        time.sleep(0.001)
        t, p, m = time.time_ns(), time.perf_counter_ns(), time.monotonic_ns()
        ecarts.append(((t - base_t) - (p - base_p), (m - base_m) - (p - base_p), time.process_time_ns()))
    plat = [x for e in ecarts for x in e]
    dmax = max(abs(e[0]) for e in ecarts)
    return plat, f"dérive time/perf max {dmax} ns sur {(time.perf_counter_ns() - base_p) // 1000000} ms"


def lire_souris(ctx):
    pos = ctx.pos
    if pos is None:
        if sys.platform != "win32":
            raise OSError("position de la souris inconnue sans fenêtre ouverte")
        from .sensors_windows import position_curseur
        pos = position_curseur()
    valeurs, prec = [pos[0], pos[1]], None
    for t, x, y in ctx.souris[-300:]:
        valeurs += [x, y, t, 0 if prec is None else t - prec]
        prec = t
    if ctx.souris:
        dist = sum(abs(b[1] - a[1]) + abs(b[2] - a[2]) for a, b in zip(ctx.souris, ctx.souris[1:]))
        return valeurs, f"{len(ctx.souris)} positions sur 5 s, {dist} px parcourus"
    return valeurs, "souris immobile (état passif : position actuelle)"


def lire_temp_fichiers(ctx):
    dossier = tempfile.gettempdir()
    nombre, recent, tailles = 0, 0, 0
    with os.scandir(dossier) as it:
        for e in it:
            nombre += 1
            if nombre <= 3000:
                try:
                    st = e.stat(follow_symlinks=False)
                    recent, tailles = max(recent, st.st_mtime_ns), tailles + st.st_size
                except OSError:
                    pass
    return [nombre, recent, tailles], f"{nombre} éléments dans le dossier Temp"


def lire_env_bruit(ctx):
    elements = sorted(f"{k}={v}" for k, v in os.environ.items())
    return elements, f"{len(elements)} variables, {sum(len(e) for e in elements)} caractères"


def lire_disque_latence(ctx):
    chemin = os.path.join(tempfile.gettempdir(), f"chaosdigits_{os.getpid()}_{time.perf_counter_ns()}.tmp")
    fd = os.open(chemin, os.O_CREAT | os.O_WRONLY | getattr(os, "O_BINARY", 0))
    durees = []
    try:
        bloc = bytes(range(256)) * 16
        for _ in range(16):
            t0 = time.perf_counter_ns()
            os.write(fd, bloc)
            os.fsync(fd)
            durees.append(time.perf_counter_ns() - t0)
    finally:
        os.close(fd)
        try:
            os.remove(chemin)
        except OSError:
            pass
    return durees, f"16 écritures forcées : min {min(durees) // 1000} µs, max {max(durees) // 1000} µs"


def _ip_locale():
    ip = None
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except OSError:
            pass
    finally:
        s.close()
    return ip


CAT_CPU = "cpu"
CAT_MEM = "mem"
CAT_HOR = "hor"
CAT_AFF = "aff"
CAT_PER = "per"
CAT_FIC = "fic"
CAT_RES = "res"
CATEGORIES = [CAT_CPU, CAT_MEM, CAT_HOR, CAT_AFF, CAT_PER, CAT_FIC, CAT_RES]


def executer_source(source, ctx):
    t0 = time.perf_counter()
    try:
        valeurs, resume = source[3](ctx)
        return "ok", valeurs, resume, (time.perf_counter() - t0) * 1000
    except Exception as e:
        return "echec", [], f"{type(e).__name__}: {e}"[:160], (time.perf_counter() - t0) * 1000


def horloges_de_base():
    return [time.perf_counter_ns(), time.time_ns(), time.process_time_ns(), id(object())]


SOURCE_SOURIS = ("souris", CAT_PER, "src_souris", lire_souris)
SOURCES_COMMUNES = [
    ("jitter", CAT_CPU, "src_jitter", lire_jitter),
    ("collisions_threads", CAT_MEM, "src_collisions_threads", lire_collisions_threads),
    ("pile_gc", CAT_MEM, "src_pile_gc", lire_pile_gc),
    ("drift", CAT_HOR, "src_drift", lire_drift),
    ("temp_fichiers", CAT_FIC, "src_temp_fichiers", lire_temp_fichiers),
    ("env_bruit", CAT_FIC, "src_env_bruit", lire_env_bruit),
    ("disque_latence", CAT_FIC, "src_disque_latence", lire_disque_latence),
]
