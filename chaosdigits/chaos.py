# -*- coding: utf-8 -*-
import hashlib
import math
import secrets
import sys
import threading
import time

from .core import HmacDrbg, Tirage, code, codes
from .details import traduire_detail
from .i18n import texte
from .sensors_common import CATEGORIES, Contexte, executer_source, horloges_de_base

M64 = 0xFFFFFFFFFFFFFFFF
M32 = 0xFFFFFFFF
P61 = (1 << 61) - 1
OR64 = 0x9E3779B97F4A7C15


def rotl(x, r):
    r %= 64
    return ((x << r) | (x >> (64 - r))) & M64


def u64_vers_unite(x):
    return (x >> 11) / 9007199254740992.0


def frac_vers_u64(f):
    if not math.isfinite(f):
        return OR64
    f = f - math.floor(f)
    return (int(f * 9007199254740992.0) << 11) & M64


def f_splitmix64(x):
    x = (x + OR64) & M64
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & M64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & M64
    return x ^ (x >> 31)


def f_xorshift64(x):
    x ^= (x << 13) & M64
    x ^= x >> 7
    x ^= (x << 17) & M64
    return x


def f_xorshift_etoile(x):
    x ^= x >> 12
    x ^= (x << 25) & M64
    x ^= x >> 27
    return (x * 0x2545F4914F6CDD1D) & M64


def f_murmur_fmix(x):
    x ^= x >> 33
    x = (x * 0xFF51AFD7ED558CCD) & M64
    x ^= x >> 33
    x = (x * 0xC4CEB9FE1A85EC53) & M64
    return x ^ (x >> 33)


def f_fnv1a(x):
    h = 0xCBF29CE484222325
    for i in range(8):
        h ^= (x >> (8 * i)) & 0xFF
        h = (h * 0x100000001B3) & M64
    return h


def f_lcg_knuth(x):
    return (x * 6364136223846793005 + 1442695040888963407) & M64


def f_lehmer(x):
    return ((x % P61) * (6364136223846793005 % P61)) % P61


def f_rotations_xor(x):
    return x ^ rotl(x, 13) ^ rotl(x, 47)


def f_hachage_fibonacci(x):
    return (x * OR64) & M64


def f_suite_weyl(x):
    return (x + 0x6A09E667F3BCC909) & M64


def f_carre_median(x):
    return ((x * x) >> 32) & M64


def f_logistique(x):
    u = 0.0001 + 0.9998 * u64_vers_unite(x)
    for _ in range(3):
        u = 3.9999 * u * (1.0 - u)
    return frac_vers_u64(u)


def f_tente(x):
    u = 0.0001 + 0.9998 * u64_vers_unite(x)
    for _ in range(4):
        u = 1.99999 * u if u < 0.5 else 1.99999 * (1.0 - u)
    return frac_vers_u64(u)


def f_sinus(x):
    return frac_vers_u64(math.sin(u64_vers_unite(x) * 1e6) * 43758.5453123)


def f_cosinus(x):
    return frac_vers_u64(math.cos(u64_vers_unite(x) * 7e5 + 0.5) * 24634.6345)


def f_racine(x):
    return frac_vers_u64(math.sqrt(u64_vers_unite(x) * 1e6 + 2.0) * 1e3)


def f_logarithme(x):
    return frac_vers_u64(math.log(u64_vers_unite(x) * 1e9 + 1.5) * 1e6)


def f_arctangente(x):
    return frac_vers_u64(math.atan(u64_vers_unite(x) * 1e3 + 0.1) * 1e7)


def f_exponentiation_modulaire(x):
    return pow((x % P61) | 1, 65537, P61)


def f_inverse_modulaire(x):
    return pow((x % P61) + 1, P61 - 2, P61)


def f_inversion_bits(x):
    return int(format(x, "064b")[::-1], 2)


def f_code_gray(x):
    return x ^ (x >> 1)


def f_collatz(x):
    for _ in range(16):
        x = (x >> 1) if x % 2 == 0 else (3 * x + 1) & M64
    return x


def f_fibonacci(x):
    a, b = x, rotl(x, 32) ^ OR64
    for _ in range(24):
        a, b = b, (a + b) & M64
    return a


def f_chat_arnold(x):
    h, l = x >> 32, x & M32
    for _ in range(4):
        h, l = (h + l) & M32, (h + 2 * l) & M32
    return (h << 32) | l


def f_multiplication_repliee(x):
    p = (x ^ 0xE7037ED1A0B428DB) * 0xA0761D6478BD642F
    return (p ^ (p >> 64)) & M64


def f_popcount(x):
    pc = bin(x).count("1")
    return rotl(x ^ ((pc * OR64) & M64), pc)


FORMULES = [
    ("Splitmix64", f_splitmix64), ("Xorshift64", f_xorshift64),
    ("Xorshift64*", f_xorshift_etoile), ("Murmur3 finalizer", f_murmur_fmix),
    ("FNV-1a", f_fnv1a), ("Congruentiel (Knuth MMIX)", f_lcg_knuth),
    ("Lehmer mod 2^61-1", f_lehmer), ("Rotations + XOR", f_rotations_xor),
    ("Hachage de Fibonacci (nombre d'or)", f_hachage_fibonacci),
    ("Suite de Weyl", f_suite_weyl), ("Carré médian (von Neumann)", f_carre_median),
    ("Carte logistique", f_logistique), ("Carte en tente", f_tente),
    ("Sinus", f_sinus), ("Cosinus", f_cosinus), ("Racine carrée", f_racine),
    ("Logarithme", f_logarithme), ("Arctangente", f_arctangente),
    ("Exponentiation modulaire", f_exponentiation_modulaire),
    ("Inverse modulaire (Fermat)", f_inverse_modulaire),
    ("Inversion de bits", f_inversion_bits), ("Code de Gray", f_code_gray),
    ("Collatz", f_collatz), ("Fibonacci modulaire", f_fibonacci),
    ("Chat d'Arnold", f_chat_arnold),
    ("Multiplication repliée 128 bits", f_multiplication_repliee),
    ("Popcount + rotation", f_popcount),
]


class MoulinMathematique:

    def __init__(self, graine: bytes):
        self.s = [0x243F6A8885A308D3, 0x13198A2E03707344,
                  0xA4093822299F31D0, 0x082EFA98EC4E6C89]
        self.compteur = 0
        self.absorber(graine)

    def absorber(self, data: bytes):
        data = data + len(data).to_bytes(8, "little") + b"\x80"
        while len(data) % 8:
            data += b"\x00"
        for i in range(0, len(data), 8):
            mot = int.from_bytes(data[i:i + 8], "little")
            k = (i // 8) % 4
            self.s[k] = f_splitmix64(self.s[k] ^ mot)
            j = (k + 1) % 4
            self.s[j] = (self.s[j] + rotl(self.s[k], 23)) & M64

    def tour(self):
        s = self.s
        self.compteur = (self.compteur + OR64) & M64
        f = FORMULES[(s[0] ^ s[2] ^ (s[1] >> 7)) % len(FORMULES)][1]
        k = ((s[3] >> 5) + (self.compteur >> 62)) % 4
        y = f((s[k] ^ self.compteur) & M64) & M64
        y = f_murmur_fmix(y ^ rotl(s[(k + 1) % 4], 17))
        s[k] = y
        s[(k + 1) % 4] = (s[(k + 1) % 4] + rotl(y, 29)) & M64
        s[(k + 2) % 4] ^= rotl(y, 41)
        s[(k + 3) % 4] = (s[(k + 3) % 4] + rotl(y, 53) + self.compteur) & M64

    def mot(self):
        self.tour()
        s = self.s
        return f_murmur_fmix(((s[0] + rotl(s[1], 21)) & M64)
                             ^ rotl(s[2], 42) ^ ((s[3] * 3) & M64))


def vers_ascii(valeur):
    if isinstance(valeur, (bytes, bytearray)):
        texte = bytes(valeur).decode("latin-1")
    elif isinstance(valeur, str):
        texte = valeur
    else:
        texte = repr(valeur)
    return texte.encode("ascii", "backslashreplace")


def donnees_ascii(valeurs):
    return b",".join(vers_ascii(v) for v in valeurs)


PROFILS = {
    "windows": (["souris", "clavier", "pixels", "pixel_curseur", "jitter", "hpet", "drift", "reseau", "nic_meteo",
                 "interruptions", "fautes_page", "processus_threads", "collisions_threads", "pile_gc",
                 "session_adresses", "disque_latence", "fenetres", "systeme", "uptime"],
                ["jitter", "hpet", "uptime", "processus_threads", "session_adresses", "systeme", "fenetres",
                 "souris", "clavier"]),
    "linux": (None,
              ["jitter", "proc_stat", "meminfo", "vmstat", "uptime_linux", "loadavg", "schedstat", "net_dev",
               "diskstats", "entropie_noyau"]),
    "autre": (None, ["jitter", "env_bruit"]),
}


def famille(plateforme=None):
    p = plateforme or sys.platform
    return "windows" if p == "win32" else "linux" if p.startswith("linux") else "autre"


def sources_du_systeme(plateforme=None):
    from .sensors_common import SOURCES_COMMUNES
    systeme = famille(plateforme)
    if systeme == "windows":
        from .sensors_windows import SOURCES as liste
    elif systeme == "linux":
        from .sensors_linux import SOURCES_LINUX
        liste = SOURCES_COMMUNES + SOURCES_LINUX
    else:
        liste = SOURCES_COMMUNES
    return sorted(liste, key=lambda s: CATEGORIES.index(s[1]))


def profil_recommande(plateforme=None):
    cles = PROFILS[famille(plateforme)][0]
    return [s[0] for s in sources_du_systeme(plateforme)] if cles is None else list(cles)


def profil_rapide(plateforme=None):
    return list(PROFILS[famille(plateforme)][1])


def construire_graine(horloges, resultats):
    pool = bytearray()
    for v in horloges:
        pool += vers_ascii(v) + b";"
    for cle, (statut, valeurs, _resume, duree) in resultats.items():
        pool += vers_ascii(cle) + b"="
        pool += donnees_ascii(valeurs) if statut == "ok" else b"ECHEC"
        pool += b"@" + vers_ascii(int(duree * 1e6)) + b";"
    return bytes(pool)


def _cache_powershell(selection):
    if famille() != "windows":
        return None
    from .sensors_windows import SOURCES_PS, PowerShellCache
    ps = PowerShellCache()
    if any(s[0] in SOURCES_PS for s in selection):
        ps.demarrer()
    return ps


def recolter(cles=None, ctx=None, rappel=None):
    ctx = ctx or Contexte()
    cles = profil_recommande() if cles is None else cles
    selection = [s for s in sources_du_systeme() if s[0] in cles]
    if famille() == "windows":
        from .sensors_windows import SOURCES_PS
        selection.sort(key=lambda s: s[0] in SOURCES_PS)
    if ctx.ps is None:
        ctx.ps = _cache_powershell(selection)
    horloges = horloges_de_base()
    resultats = {}
    for s in selection:
        if rappel:
            rappel("debut", s[0], None)
        resultats[s[0]] = executer_source(s, ctx)
        if rappel:
            rappel("fin", s[0], resultats[s[0]])
    return construire_graine(horloges + horloges_de_base(), resultats), resultats


TOURS_CHAUFFE = 1500
PERSONNALISATION = b"ChaosDigits Chaos mode"


def melange(graine):
    moulin = MoulinMathematique(graine)
    for _ in range(TOURS_CHAUFFE):
        moulin.tour()
    sortie_moulin = b"".join(moulin.mot().to_bytes(8, "little") for _ in range(8))
    return hashlib.blake2b(secrets.token_bytes(32) + graine + sortie_moulin, digest_size=64,
                           person=b"ChaosDigits v5").digest()


class _Etat:

    def __init__(self):
        self.verrou = threading.Lock()
        self.drbg = None

    def ensemencer(self, graine):
        drbg = HmacDrbg(melange(graine), secrets.token_bytes(16), PERSONNALISATION)
        with self.verrou:
            self.drbg = drbg

    def octets(self, n):
        with self.verrou:
            return self.drbg.octets(n)

    def tirage(self):
        if self.drbg is None:
            self.ensemencer(recolter(profil_rapide())[0])
        with self.verrou:
            self.drbg.reensemencer(secrets.token_bytes(32))
        return Tirage(self.octets)


_ETAT = _Etat()


def ensemencer(graine):
    _ETAT.ensemencer(graine)


def tirage():
    return _ETAT.tirage()


def diagnostic(lang=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding=None if sys.stdout.isatty() else "utf-8", errors="replace")
    sources = sources_du_systeme()
    ctx = Contexte(ps=_cache_powershell(sources))
    systeme = {"windows": "Windows", "linux": "Linux", "autre": sys.platform}[famille()]
    resultats, t0 = {}, time.perf_counter()
    print(texte("diag_title", lang, n=len(sources), system=systeme) + "\n")
    for cat in CATEGORIES:
        liste = [s for s in sources if s[1] == cat]
        if not liste:
            continue
        print(f"[{texte('cat_' + cat, lang)}]")
        for s in liste:
            res = executer_source(s, ctx)
            resultats[s[0]] = res
            marque = texte("status_ok", lang) if res[0] == "ok" else texte("diag_failed", lang)
            print(f"  {marque:<7}{texte(s[2], lang):<50} {res[3]:7.0f} ms  {traduire_detail(res[2], lang or 'en')[:90]}", flush=True)
    ok = sum(1 for r in resultats.values() if r[0] == "ok")
    graine = construire_graine(horloges_de_base(), resultats)
    ensemencer(graine)
    oui = texte("yes" if all(b < 128 for b in graine) else "no", lang)
    print("\n" + texte("diag_summary", lang, ok=ok, fail=len(resultats) - ok, total=len(resultats),
                       s=f"{time.perf_counter() - t0:.1f}"))
    print(texte("diag_seed", lang, n=len(graine), ascii=oui))
    print(texte("diag_mix", lang))
    exemples = codes("EKL-XXXX", 3, mode="chaos") + [code("X" * 32, "digits", mode="chaos")]
    print(texte("diag_examples", lang), ", ".join(exemples[:3]) + " ; " + exemples[3])
