# -*- coding: utf-8 -*-
"""
ChaosDigits v2 — Générateur de chiffres par entropie matérielle (Windows)
========================================================================

Une seule dépendance externe : customtkinter.
Tout le reste (33 sources de données, 27 formules mathématiques) est codé en
Python natif avec la bibliothèque standard (ctypes, shutil, subprocess, time,
math, os, socket, gc, threading, winreg...).

Principe général :
    1. RÉCOLTE    : 33 sources (processeur, mémoire, horloges, fenêtres,
                    périphériques, fichiers, réseau...) sont lues AUTOMATIQUEMENT.
                    L'utilisateur n'a rien à faire : il clique sur « Générer ».
    2. ASCII      : chaque donnée récoltée est convertie en octets ASCII (0-127)
                    avant d'entrer dans le moulin.
    3. MOULIN     : 27 formules mathématiques qui s'auto-sélectionnent.
    4. EXTRACTION : chiffres 0-9 sans biais (échantillonnage par rejet).

Règle d'or : une source qui échoue affiche « Échec » et le programme continue.

Mode diagnostic (sans interface, pour vérifier ton PC) :
    python main.py --diagnostic

⚠️  Projet expérimental et pédagogique. Pour de vrais mots de passe,
    utilise un gestionnaire reconnu (KeePass, Bitwarden) ou le module
    `secrets` de Python.
"""

import base64
import ctypes
import ctypes.wintypes as wt
import gc
import math
import os
import queue
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque

try:
    import winreg          # registre Windows (bibliothèque standard, Windows seulement)
except ImportError:
    winreg = None

import customtkinter as ctk

# ======================================================================
# 1. CONSTANTES ET PETITS OUTILS
# ======================================================================

M64 = 0xFFFFFFFFFFFFFFFF          # masque 64 bits (on simule des entiers 64 bits)
M32 = 0xFFFFFFFF                  # masque 32 bits
P61 = (1 << 61) - 1               # nombre premier de Mersenne 2^61 - 1
OR64 = 0x9E3779B97F4A7C15         # constante du "nombre d'or" en 64 bits
CREATE_NO_WINDOW = 0x08000000     # drapeau Windows : lancer un process sans fenêtre



def rotl(x, r):
    """Rotation de bits vers la gauche sur 64 bits."""
    r %= 64
    return ((x << r) | (x >> (64 - r))) & M64


def u64_vers_unite(x):
    """Entier 64 bits -> flottant dans [0, 1[ (53 bits utiles)."""
    return (x >> 11) / 9007199254740992.0  # 2^53


def frac_vers_u64(f):
    """Partie fractionnaire d'un flottant -> entier 64 bits."""
    if not math.isfinite(f):
        return OR64
    f = f - math.floor(f)
    return (int(f * 9007199254740992.0) << 11) & M64


# ======================================================================
# 2. LES 27 FORMULES MATHÉMATIQUES (bibliothèque du moulin)
#    Chaque formule prend un entier 64 bits et en renvoie un autre.
# ======================================================================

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
    return (x + 0x6A09E667F3BCC909) & M64          # décimales de racine de 2


def f_carre_median(x):
    return ((x * x) >> 32) & M64                    # von Neumann


def f_logistique(x):
    u = 0.0001 + 0.9998 * u64_vers_unite(x)
    for _ in range(3):
        u = 3.9999 * u * (1.0 - u)                  # carte logistique (chaos)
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
    return pow((x % P61) + 1, P61 - 2, P61)         # petit théorème de Fermat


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
    p = (x ^ 0xE7037ED1A0B428DB) * 0xA0761D6478BD642F   # produit sur 128 bits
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


# ======================================================================
# 3. LE MOULIN MATHÉMATIQUE
# ======================================================================

class MoulinMathematique:
    """Mélange la graine (mesures matérielles) et fabrique des chiffres."""

    def __init__(self, graine: bytes):
        # État interne : 4 mots de 64 bits (initialisés avec les décimales de pi)
        self.s = [0x243F6A8885A308D3, 0x13198A2E03707344,
                  0xA4093822299F31D0, 0x082EFA98EC4E6C89]
        self.compteur = 0
        self.derniere_formule = "—"
        self._absorber(graine)

    def _absorber(self, data: bytes):
        """Fait entrer toutes les mesures dans l'état interne."""
        data = data + len(data).to_bytes(8, "little") + b"\x80"
        while len(data) % 8:
            data += b"\x00"
        for i in range(0, len(data), 8):
            mot = int.from_bytes(data[i:i + 8], "little")
            k = (i // 8) % 4
            self.s[k] = f_splitmix64(self.s[k] ^ mot)
            j = (k + 1) % 4
            self.s[j] = (self.s[j] + rotl(self.s[k], 23)) & M64

    def injecter(self, valeur):
        """Ajoute un peu de chaos supplémentaire (ex. l'heure précise)."""
        k = valeur % 4
        self.s[k] = f_splitmix64(self.s[k] ^ (valeur & M64))

    def tour(self):
        """Un tour de moulin : l'état choisit LUI-MÊME la formule à appliquer."""
        s = self.s
        self.compteur = (self.compteur + OR64) & M64        # évite les points fixes
        idx = (s[0] ^ s[2] ^ (s[1] >> 7)) % len(FORMULES)   # auto-sélection
        nom, f = FORMULES[idx]
        self.derniere_formule = nom
        # le mot visé dépend de l'état ET du compteur de Weyl : aucun mot ne peut rester figé
        k = ((s[3] >> 5) + (self.compteur >> 62)) % 4
        y = f((s[k] ^ self.compteur) & M64) & M64
        y = f_murmur_fmix(y ^ rotl(s[(k + 1) % 4], 17))
        s[k] = y
        s[(k + 1) % 4] = (s[(k + 1) % 4] + rotl(y, 29)) & M64
        s[(k + 2) % 4] ^= rotl(y, 41)
        s[(k + 3) % 4] = (s[(k + 3) % 4] + rotl(y, 53) + self.compteur) & M64   # les 4 mots bougent à chaque tour

    def mot(self):
        """Sort un mot de 64 bits."""
        self.tour()
        s = self.s
        return f_murmur_fmix(((s[0] + rotl(s[1], 21)) & M64)
                             ^ rotl(s[2], 42) ^ ((s[3] * 3) & M64))

    def chiffres(self, n):
        """
        Produit n chiffres 0-9 SANS biais.
        Un octet vaut 0..255. On rejette 250..255 : il reste 250 valeurs,
        soit exactement 25 par chiffre -> probabilité identique pour chaque chiffre.
        """
        sortie = []
        while len(sortie) < n:
            w = self.mot()
            for i in range(8):
                b = (w >> (8 * i)) & 0xFF
                if b < 250:
                    sortie.append(b % 10)
                    if len(sortie) == n:
                        break
        return "".join(str(c) for c in sortie)


# ======================================================================
# 4. OUTILS COMMUNS : ASCII, Windows, contexte
# ======================================================================

def vers_ascii(valeur):
    """
    Convertit N'IMPORTE QUELLE donnée en octets ASCII (tous < 128).
    Un entier devient son écriture décimale, un texte garde ses caractères,
    et ce qui n'est pas ASCII (accents...) devient une séquence \\uXXXX.
    """
    if isinstance(valeur, (bytes, bytearray)):
        texte = bytes(valeur).decode("latin-1")
    elif isinstance(valeur, str):
        texte = valeur
    else:
        texte = repr(valeur)
    return texte.encode("ascii", "backslashreplace")


def donnees_ascii(valeurs):
    """Liste de valeurs -> un seul bloc d'octets ASCII séparés par des virgules."""
    return b",".join(vers_ascii(v) for v in valeurs)


def _win():
    """Renvoie ctypes.windll, ou lève une erreur claire hors Windows."""
    if sys.platform != "win32":
        raise OSError("Windows requis")
    return ctypes.windll


class Contexte:
    """Instantané passé à toutes les sources (pris AVANT le thread de lecture)."""

    def __init__(self, ps=None, souris=None, pos=None, molette=None, touches=None):
        self.ps = ps                       # cache PowerShell
        self.souris = souris or []         # [(t_ns, x, y)] des 5 dernières secondes
        self.pos = pos                     # position actuelle (x, y) ou None
        self.molette = molette or []       # [(t_ns, delta)] dans la fenêtre
        self.touches = touches or []       # [(t_ns, durée_ns)] dans la fenêtre


# ----------------------------------------------------------------------
# PowerShell : UN SEUL appel pour toutes les sources WMI/PnP (rapide)
# ----------------------------------------------------------------------
SCRIPT_POWERSHELL = r"""
$ProgressPreference = 'SilentlyContinue'
function S($k, $v) { if ($v -eq $null -or "$v" -eq '') { $v = 'ERR' }; Write-Output ("{0}|{1}" -f $k, $v) }
try { $t = @(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop | ForEach-Object { [math]::Round($_.CurrentTemperature / 10 - 273.15, 1) }); if ($t.Count -eq 0) { throw 'x' }; S 'TEMP' ($t -join ',') }
catch { try { $t = @(Get-CimInstance Win32_PerfFormattedData_Counters_ThermalZoneInformation -ErrorAction Stop | ForEach-Object { $_.Temperature - 273 }); if ($t.Count -eq 0) { throw 'x' }; S 'TEMP' ($t -join ',') } catch { S 'TEMP' 'ERR' } }
try { $p = Get-CimInstance Win32_PerfRawData_PerfOS_Processor -Filter "Name='_Total'" -ErrorAction Stop; S 'IRQ' ("{0},{1}" -f $p.InterruptsPersec, $p.DPCsQueuedPersec) } catch { S 'IRQ' 'ERR' }
try { $m = Get-CimInstance Win32_PerfRawData_PerfOS_Memory -ErrorAction Stop; S 'PF' ("{0},{1},{2}" -f $m.PageFaultsPersec, $m.PageReadsPersec, $m.PagesInputPersec) } catch { S 'PF' 'ERR' }
try { $b = Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness -ErrorAction Stop; S 'BRI' $b.CurrentBrightness } catch { S 'BRI' 'ERR' }
try { $u = @(Get-PnpDevice -Class USB -PresentOnly -ErrorAction Stop | ForEach-Object { $_.FriendlyName + '#' + $_.InstanceId }); S 'USB' ($u -join ';') } catch { S 'USB' 'ERR' }
try { $r = @(); Get-PnpDevice -Class Bluetooth -PresentOnly -ErrorAction Stop | ForEach-Object { $q = Get-PnpDeviceProperty -InstanceId $_.InstanceId -KeyName '{104EA319-6EE2-4701-BD47-8DDBF425BBE5} 2' -ErrorAction SilentlyContinue; if ($q -and $q.Data -ne $null) { $r += ("{0}={1}" -f $_.FriendlyName, $q.Data) } }; S 'BT' ($r -join ';') } catch { S 'BT' 'ERR' }
try { $h = @(); $h += ('DISK=' + ((Get-CimInstance Win32_DiskDrive -ErrorAction Stop | ForEach-Object { $_.Model }) -join '/')); $h += ('RAM=' + ((Get-CimInstance Win32_PhysicalMemory -ErrorAction Stop | ForEach-Object { ($_.Manufacturer + ' ' + $_.PartNumber).Trim() }) -join '/')); $h += ('GPU=' + ((Get-CimInstance Win32_VideoController -ErrorAction Stop | ForEach-Object { $_.Name }) -join '/')); S 'HW' ($h -join ';') } catch { S 'HW' 'ERR' }
"""


class PowerShellCache:
    """Lance PowerShell une seule fois (sans fenêtre) et mémorise les réponses."""

    def __init__(self):
        self.donnees, self.erreur, self._thread = {}, None, None

    def demarrer(self):
        self._thread = threading.Thread(target=self._executer, daemon=True)
        self._thread.start()

    def _executer(self):
        try:
            if sys.platform != "win32":
                raise OSError("Windows requis")
            encode = base64.b64encode(SCRIPT_POWERSHELL.encode("utf-16-le")).decode("ascii")
            r = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encode],
                capture_output=True, text=True, errors="replace", timeout=25,
                creationflags=CREATE_NO_WINDOW)
            for ligne in r.stdout.splitlines():
                if "|" in ligne:
                    cle, _, valeur = ligne.partition("|")
                    self.donnees[cle.strip()] = valeur.strip()
            if not self.donnees:
                raise OSError("PowerShell n'a rien renvoyé")
        except Exception as e:
            self.erreur = str(e) if isinstance(e, OSError) else f"{type(e).__name__}: {e}"

    def obtenir(self, cle):
        if self._thread is None:
            raise OSError("PowerShell non démarré")
        self._thread.join(timeout=30)
        if self.erreur:
            raise OSError(self.erreur)
        valeur = self.donnees.get(cle, "ERR")
        if valeur in ("ERR", ""):
            raise OSError("donnée indisponible sur ce PC")
        return valeur


# ----------------------------------------------------------------------
# Structures Windows (doivent suivre EXACTEMENT la doc Microsoft)
# ----------------------------------------------------------------------
class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                ("BatteryLifeTime", wt.DWORD), ("BatteryFullLifeTime", wt.DWORD)]


class MIB_IFROW(ctypes.Structure):
    _fields_ = [("wszName", ctypes.c_wchar * 256),
                ("dwIndex", wt.DWORD), ("dwType", wt.DWORD), ("dwMtu", wt.DWORD),
                ("dwSpeed", wt.DWORD), ("dwPhysAddrLen", wt.DWORD),
                ("bPhysAddr", ctypes.c_ubyte * 8),
                ("dwAdminStatus", wt.DWORD), ("dwOperStatus", wt.DWORD),
                ("dwLastChange", wt.DWORD),
                ("dwInOctets", wt.DWORD), ("dwInUcastPkts", wt.DWORD),
                ("dwInNUcastPkts", wt.DWORD), ("dwInDiscards", wt.DWORD),
                ("dwInErrors", wt.DWORD), ("dwInUnknownProtos", wt.DWORD),
                ("dwOutOctets", wt.DWORD), ("dwOutUcastPkts", wt.DWORD),
                ("dwOutNUcastPkts", wt.DWORD), ("dwOutDiscards", wt.DWORD),
                ("dwOutErrors", wt.DWORD), ("dwOutQLen", wt.DWORD),
                ("dwDescrLen", wt.DWORD), ("bDescr", ctypes.c_ubyte * 256)]


class MIB_IPNETROW(ctypes.Structure):          # une ligne de la table ARP
    _fields_ = [("dwIndex", wt.DWORD), ("dwPhysAddrLen", wt.DWORD),
                ("bPhysAddr", ctypes.c_ubyte * 8), ("dwAddr", wt.DWORD), ("dwType", wt.DWORD)]


class PERFORMANCE_INFORMATION(ctypes.Structure):
    _fields_ = ([("cb", wt.DWORD)]
                + [(n, ctypes.c_size_t) for n in (
                    "CommitTotal", "CommitLimit", "CommitPeak", "PhysicalTotal",
                    "PhysicalAvailable", "SystemCache", "KernelTotal", "KernelPaged",
                    "KernelNonpaged", "PageSize")]
                + [("HandleCount", wt.DWORD), ("ProcessCount", wt.DWORD),
                   ("ThreadCount", wt.DWORD)])


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = ([("cb", wt.DWORD), ("PageFaultCount", wt.DWORD)]
                + [(n, ctypes.c_size_t) for n in (
                    "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                    "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")])


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]


class WAVEFORMATEX(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("wFormatTag", wt.WORD), ("nChannels", wt.WORD), ("nSamplesPerSec", wt.DWORD),
                ("nAvgBytesPerSec", wt.DWORD), ("nBlockAlign", wt.WORD),
                ("wBitsPerSample", wt.WORD), ("cbSize", wt.WORD)]


class WAVEHDR(ctypes.Structure):
    _fields_ = [("lpData", ctypes.c_void_p), ("dwBufferLength", wt.DWORD),
                ("dwBytesRecorded", wt.DWORD), ("dwUser", ctypes.c_size_t),
                ("dwFlags", wt.DWORD), ("dwLoops", wt.DWORD),
                ("lpNext", ctypes.c_void_p), ("reserved", ctypes.c_size_t)]


# ======================================================================
# 5. LES 33 SOURCES DE DONNÉES
#    Chaque lecteur : f(ctx) -> (liste_de_valeurs, résumé_lisible)
#    Il peut lever une exception : elle est attrapée plus haut -> « Échec ».
# ======================================================================

# ---------------------------- Processeur & Système --------------------

def lire_cpu_temp(ctx):
    """Température du CPU (zones thermiques ACPI via WMI ; souvent réservé à l'admin)."""
    temps = [float(x) for x in ctx.ps.obtenir("TEMP").split(",") if x.strip()]
    if not temps:
        raise OSError("aucune sonde")
    return temps, " / ".join(f"{t:.1f} °C" for t in temps)


def lire_interruptions(ctx):
    """Interruptions matérielles du processeur (compteur cumulé + DPC)."""
    irq, dpc = (int(x) for x in ctx.ps.obtenir("IRQ").split(",")[:2])
    return [irq, dpc], f"{irq} interruptions cumulées, {dpc} DPC"


def lire_uptime(ctx):
    """Temps écoulé depuis le démarrage de Windows (GetTickCount64)."""
    k = _win().kernel32
    k.GetTickCount64.restype = ctypes.c_uint64
    ms = k.GetTickCount64()
    jours, reste = divmod(ms // 1000, 86400)
    heures, reste = divmod(reste, 3600)
    return [ms, time.perf_counter_ns()], f"allumé depuis {jours} j {heures} h {reste // 60} min"


def lire_evenements(ctx):
    """Historique de l'Observateur d'événements (journal « System », lecture native)."""
    adv = _win().advapi32
    adv.OpenEventLogW.restype = ctypes.c_void_p
    adv.OpenEventLogW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
    adv.CloseEventLog.argtypes = [ctypes.c_void_p]
    adv.GetNumberOfEventLogRecords.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]
    adv.GetOldestEventLogRecord.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]
    adv.ReadEventLogW.argtypes = [ctypes.c_void_p, wt.DWORD, wt.DWORD, ctypes.c_void_p,
                                  wt.DWORD, ctypes.POINTER(wt.DWORD), ctypes.POINTER(wt.DWORD)]
    h = adv.OpenEventLogW(None, "System")
    if not h:
        raise OSError("journal System inaccessible")
    try:
        total, ancien = wt.DWORD(0), wt.DWORD(0)
        adv.GetNumberOfEventLogRecords(h, ctypes.byref(total))
        adv.GetOldestEventLogRecord(h, ctypes.byref(ancien))
        tampon = ctypes.create_string_buffer(65536)
        lus, besoin = wt.DWORD(0), wt.DWORD(0)
        # 0x0001 SEQUENTIAL_READ | 0x0008 BACKWARDS_READ : du plus récent au plus ancien
        if not adv.ReadEventLogW(h, 0x0001 | 0x0008, 0, tampon, 65536,
                                 ctypes.byref(lus), ctypes.byref(besoin)):
            raise OSError("lecture du journal refusée")
        brut, pos, valeurs = tampon.raw[:lus.value], 0, [total.value, ancien.value]
        while pos + 24 <= len(brut) and len(valeurs) < 2 + 40 * 3:
            longueur = int.from_bytes(brut[pos:pos + 4], "little")
            if longueur < 56:
                break
            valeurs += [int.from_bytes(brut[pos + 8:pos + 12], "little"),    # n° d'enregistrement
                        int.from_bytes(brut[pos + 12:pos + 16], "little"),   # heure
                        int.from_bytes(brut[pos + 20:pos + 24], "little")]   # ID d'événement
            pos += longueur
    finally:
        adv.CloseEventLog(h)
    return valeurs, f"{total.value} événements au total, {(len(valeurs) - 2) // 3} derniers lus"


def lire_jitter(ctx, echantillons=1024):
    """CPU Jitter : micro-variations de durée d'une petite boucle (en ns)."""
    durees = []
    for _ in range(echantillons):
        t0 = time.perf_counter_ns()
        acc = 0
        for i in range(300):
            acc = (acc * 31 + i * i) & M64
        durees.append(time.perf_counter_ns() - t0)
    return durees, (f"{echantillons} mesures : min {min(durees)} ns, "
                    f"max {max(durees)} ns, moy {sum(durees) // len(durees)} ns")


def lire_systeme(ctx):
    """Disque / RAM / Batterie (chaque sous-lecture est protégée)."""
    entiers, resume = [], []
    try:
        m = MEMORYSTATUSEX()
        m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if not _win().kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            raise OSError
        entiers += [m.ullAvailPhys, m.ullAvailPageFile, m.ullAvailVirtual, m.dwMemoryLoad]
        resume.append(f"RAM libre {m.ullAvailPhys // 1048576} Mo ({m.dwMemoryLoad} % utilisée)")
    except Exception:
        resume.append("RAM indisponible")
    try:
        p = SYSTEM_POWER_STATUS()
        if not _win().kernel32.GetSystemPowerStatus(ctypes.byref(p)):
            raise OSError
        entiers += [p.BatteryLifePercent, p.ACLineStatus, p.BatteryLifeTime]
        pct = "n/a (PC fixe ?)" if p.BatteryLifePercent == 255 else f"{p.BatteryLifePercent} %"
        resume.append(f"batterie {pct}")
    except Exception:
        resume.append("batterie indisponible")
    try:
        total, utilise, libre = shutil.disk_usage("C:\\")
        entiers += [libre, utilise, total]
        resume.append(f"disque C: libre {libre} octets")
    except Exception:
        resume.append("disque indisponible")
    if not entiers:
        raise OSError("rien de lisible")
    return entiers, " ; ".join(resume)


# ---------------------------- Processus & Mémoire ---------------------

def lire_processus_threads(ctx):
    """Nombre exact de processus, de threads et de handles (GetPerformanceInfo)."""
    pi = PERFORMANCE_INFORMATION()
    pi.cb = ctypes.sizeof(pi)
    if not _win().psapi.GetPerformanceInfo(ctypes.byref(pi), pi.cb):
        raise OSError("GetPerformanceInfo a échoué")
    return ([pi.ProcessCount, pi.ThreadCount, pi.HandleCount, pi.CommitTotal,
             pi.KernelPaged, pi.KernelNonpaged],
            f"{pi.ProcessCount} processus, {pi.ThreadCount} threads, {pi.HandleCount} handles")


def lire_fautes_page(ctx):
    """Fautes de page : celles de CE programme (psapi) + celles de tout Windows (WMI)."""
    valeurs, morceaux = [], []
    try:
        W = _win()
        W.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        W.psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p,
                                                 ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wt.DWORD]
        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(pmc)
        if W.psapi.GetProcessMemoryInfo(W.kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
            valeurs += [pmc.PageFaultCount, pmc.WorkingSetSize]
            morceaux.append(f"{pmc.PageFaultCount} fautes (ce programme)")
    except Exception:
        pass
    try:
        pf = [int(x) for x in ctx.ps.obtenir("PF").split(",")]
        valeurs += pf
        morceaux.append(f"{pf[0]} fautes (système)")
    except Exception:
        pass
    if not valeurs:
        raise OSError("aucune mesure de fautes de page")
    return valeurs, " ; ".join(morceaux)


def lire_session_adresses(ctx):
    """ID de session Windows + adresses mémoire (id) d'objets Python fraîchement créés."""
    objets = [object(), [], {}, (1, 2), lambda: 0, "chaos", 3.14159, bytearray(8)]
    adresses = [id(o) for o in objets] + [id(ctx), id(lire_session_adresses)]
    tampon = ctypes.create_string_buffer(64)
    adresses.append(ctypes.addressof(tampon))
    k = _win().kernel32
    session = wt.DWORD(0)
    if not k.ProcessIdToSessionId(os.getpid(), ctypes.byref(session)):
        raise OSError("ProcessIdToSessionId a échoué")
    k.WTSGetActiveConsoleSessionId.restype = wt.DWORD
    console = k.WTSGetActiveConsoleSessionId()
    return ([session.value, console, os.getpid(), threading.get_ident()] + adresses,
            f"session {session.value} (console {console}), {len(adresses)} adresses Python lues")


def lire_collisions_threads(ctx):
    """
    « Collisions » de threads Python : 6 threads incrémentent un compteur partagé
    SANS verrou. Chaque incrément perdu = une collision (dépend de l'ordonnanceur).
    """
    compteur, N, NB = [0], 20000, 6

    def travail():
        for _ in range(N):
            v = compteur[0]
            compteur[0] = v + 1

    ancien = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)                 # change de thread très souvent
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
    """État exact de la pile d'appels (tous les threads) et du ramasse-miettes."""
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


# ---------------------------- Horloges --------------------------------

def lire_hpet(ctx):
    """
    Compteur haute fréquence de Windows (QueryPerformanceCounter).
    Selon le PC il est adossé au HPET, au TSC ou à l'ACPI PM timer : Windows choisit.
    """
    k = _win().kernel32
    freq, cpt = ctypes.c_int64(0), ctypes.c_int64(0)
    if not k.QueryPerformanceFrequency(ctypes.byref(freq)):
        raise OSError("QueryPerformanceFrequency a échoué")
    lectures = []
    for _ in range(64):
        k.QueryPerformanceCounter(ctypes.byref(cpt))
        lectures.append(cpt.value)
    deltas = [b - a for a, b in zip(lectures, lectures[1:])]
    ajust, incr, desact = wt.DWORD(0), wt.DWORD(0), wt.BOOL(0)
    k.GetSystemTimeAdjustment(ctypes.byref(ajust), ctypes.byref(incr), ctypes.byref(desact))
    return ([freq.value, lectures[0], lectures[-1], ajust.value, incr.value] + deltas,
            f"fréquence {freq.value / 1e6:.3f} MHz, pas minimal {min(deltas)} ticks")


def lire_drift(ctx):
    """Clock Drift : les horloges internes dérivent légèrement les unes par rapport aux autres."""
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


# ---------------------------- Fenêtres & Affichage --------------------

def lire_fenetres(ctx):
    """Position et taille de toutes les fenêtres visibles (jamais leur titre ni leur contenu)."""
    u = _win().user32
    u.IsWindowVisible.argtypes = [wt.HWND]
    u.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
    rects = []

    def rappel(hwnd, _lparam):
        if u.IsWindowVisible(hwnd):
            r = wt.RECT()
            if u.GetWindowRect(hwnd, ctypes.byref(r)):
                rects.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True

    proto = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    cb = proto(rappel)                      # on garde la référence pendant l'appel
    if not u.EnumWindows(cb, 0):
        raise OSError("EnumWindows a échoué")
    if not rects:
        raise OSError("aucune fenêtre visible")
    plat = [v for r in rects for v in r]
    return plat, f"{len(rects)} fenêtres visibles (position + taille)"


def _reg(hive, chemin, nom):
    if winreg is None:
        raise OSError("winreg indisponible")
    with winreg.OpenKey(hive, chemin) as cle:
        return winreg.QueryValueEx(cle, nom)[0]


def lire_couleurs_fond(ctx):
    """Jeu de couleurs Windows (GetSysColor), thème clair/sombre, accent et fond d'écran actif."""
    u = _win().user32
    u.GetSysColor.restype = wt.DWORD
    couleurs = [u.GetSysColor(i) for i in range(31)]
    valeurs, resume = list(couleurs), []
    tampon = ctypes.create_unicode_buffer(260)
    if u.SystemParametersInfoW(0x0073, 260, tampon, 0):       # SPI_GETDESKWALLPAPER
        chemin = tampon.value
        if chemin and os.path.exists(chemin):
            st = os.stat(chemin)
            valeurs += [chemin, st.st_size, st.st_mtime_ns]
            resume.append(f"fond d'écran : image de {st.st_size // 1024} Ko")
        else:
            resume.append("fond d'écran : couleur unie")
    for nom, hive, chemin, cle in (
            ("thème applis", "HKCU", r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "AppsUseLightTheme"),
            ("thème système", "HKCU", r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "SystemUsesLightTheme"),
            ("accent", "HKCU", r"Software\Microsoft\Windows\DWM", "AccentColor")):
        try:
            v = _reg(winreg.HKEY_CURRENT_USER, chemin, cle)
            valeurs.append(v)
            resume.append(f"{nom} lu")
        except Exception:
            pass
    return valeurs, "31 couleurs système ; " + " ; ".join(resume)


def lire_pixel_curseur(ctx):
    """Pixels sous le curseur (zone 5x5), ombre du curseur et transparence de la fenêtre dessous."""
    W = _win()
    u, g = W.user32, W.gdi32
    u.GetDC.restype = ctypes.c_void_p
    u.GetDC.argtypes = [ctypes.c_void_p]
    u.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    g.GetPixel.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    g.GetPixel.restype = ctypes.c_uint32
    pt = wt.POINT()
    if not u.GetCursorPos(ctypes.byref(pt)):
        raise OSError("GetCursorPos a échoué")
    hdc = u.GetDC(0)
    if not hdc:
        raise OSError("GetDC a échoué")
    pixels = []
    try:
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                c = g.GetPixel(hdc, pt.x + dx * 3, pt.y + dy * 3)
                if c != 0xFFFFFFFF:
                    pixels.append(c)
    finally:
        u.ReleaseDC(0, hdc)
    if not pixels:
        raise OSError("aucun pixel lisible")
    lum = [(c & 255) * 0.299 + ((c >> 8) & 255) * 0.587 + ((c >> 16) & 255) * 0.114 for c in pixels]
    contraste = int((max(lum) - min(lum)) * 100)               # reflet d'une ombre / d'un bord
    ombre = wt.BOOL(0)
    u.SystemParametersInfoW(0x101A, 0, ctypes.byref(ombre), 0)  # SPI_GETCURSORSHADOW
    alpha = 255                                                # 255 = opaque
    try:
        u.WindowFromPoint.argtypes = [wt.POINT]
        u.WindowFromPoint.restype = wt.HWND
        u.GetLayeredWindowAttributes.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD),
                                                 ctypes.POINTER(ctypes.c_ubyte), ctypes.POINTER(wt.DWORD)]
        hwnd = u.WindowFromPoint(pt)
        cle, a, flags = wt.DWORD(0), ctypes.c_ubyte(255), wt.DWORD(0)
        if hwnd and u.GetLayeredWindowAttributes(hwnd, ctypes.byref(cle), ctypes.byref(a),
                                                 ctypes.byref(flags)) and (flags.value & 2):
            alpha = a.value
    except Exception:
        pass
    dwm = 0
    try:
        col, opaque = wt.DWORD(0), wt.BOOL(0)
        W.dwmapi.DwmGetColorizationColor(ctypes.byref(col), ctypes.byref(opaque))
        dwm = col.value
    except Exception:
        pass
    return (pixels + [pt.x, pt.y, ombre.value, alpha, dwm, contraste],
            f"{len(pixels)} pixels sous le curseur, ombre curseur {'oui' if ombre.value else 'non'}, "
            f"opacité fenêtre {alpha}/255")


def lire_pixels(ctx, nb=64):
    """Pixels écran : RGB de pixels aléatoires (gdi32.GetPixel)."""
    W = _win()
    user32, gdi32 = W.user32, W.gdi32
    user32.GetDC.restype = ctypes.c_void_p
    user32.GetDC.argtypes = [ctypes.c_void_p]
    user32.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi32.GetPixel.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    gdi32.GetPixel.restype = ctypes.c_uint32
    largeur, hauteur = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    hdc = user32.GetDC(0)
    if not hdc:
        raise OSError("GetDC a échoué")
    valeurs, dernier, etat = [], (0, 0, 0), time.perf_counter_ns()
    try:
        for _ in range(nb):
            etat = f_splitmix64(etat ^ time.perf_counter_ns())
            x, y = etat % largeur, (etat >> 32) % hauteur
            c = gdi32.GetPixel(hdc, x, y)
            if c == 0xFFFFFFFF:
                continue
            valeurs.append((x << 40) | (y << 24) | c)
            dernier = (c & 255, (c >> 8) & 255, (c >> 16) & 255)
    finally:
        user32.ReleaseDC(0, hdc)
    if not valeurs:
        raise OSError("aucun pixel lisible")
    return valeurs, f"{len(valeurs)} pixels lus (ex. RGB{dernier})"


def lire_luminosite(ctx):
    """Luminosité de l'écran (WMI : portables et écrans internes seulement)."""
    v = int(ctx.ps.obtenir("BRI").split(",")[0])
    return [v, time.perf_counter_ns()], f"luminosité {v} %"


# ---------------------------- Clavier, Souris & Périphériques ---------

def lire_souris(ctx):
    """Souris : historique des 5 dernières secondes, ou état passif (position actuelle)."""
    pos = ctx.pos
    if pos is None:
        pt = wt.POINT()
        if not _win().user32.GetCursorPos(ctypes.byref(pt)):
            raise OSError("GetCursorPos a échoué")
        pos = (pt.x, pt.y)
    valeurs, prec = [pos[0], pos[1]], None
    for t, x, y in ctx.souris[-300:]:
        valeurs += [x, y, t, 0 if prec is None else t - prec]
        prec = t
    if ctx.souris:
        dist = sum(abs(b[1] - a[1]) + abs(b[2] - a[2]) for a, b in zip(ctx.souris, ctx.souris[1:]))
        return valeurs, f"{len(ctx.souris)} positions sur 5 s, {dist} px parcourus"
    return valeurs, "souris immobile (état passif : position actuelle)"


def lire_clavier(ctx):
    """Verr Maj, Verr Num, temps d'inactivité Windows et frappes récentes (timing seulement)."""
    u = _win().user32
    u.GetKeyState.restype = ctypes.c_short
    maj = u.GetKeyState(0x14) & 1
    num = u.GetKeyState(0x90) & 1
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if not u.GetLastInputInfo(ctypes.byref(info)):
        raise OSError("GetLastInputInfo a échoué")
    k = _win().kernel32
    k.GetTickCount64.restype = ctypes.c_uint64
    inactivite = ((k.GetTickCount64() & 0xFFFFFFFF) - info.dwTime) & 0xFFFFFFFF
    valeurs = [maj, num, inactivite, info.dwTime]
    for t, d in ctx.touches[-50:]:
        valeurs += [t, d]
    return valeurs, (f"Verr Maj {'ON' if maj else 'OFF'}, Verr Num {'ON' if num else 'OFF'}, "
                     f"inactif depuis {inactivite} ms, {len(ctx.touches)} frappes récentes")


def lire_precision_molette(ctx):
    """Précision du curseur, vitesse de la souris et molette (réglages Windows + événements)."""
    u = _win().user32
    accel = (ctypes.c_int * 3)()
    if not u.SystemParametersInfoW(0x0003, 0, accel, 0):                # SPI_GETMOUSE
        raise OSError("SPI_GETMOUSE a échoué")
    vitesse, lignes = ctypes.c_int(0), wt.UINT(0)
    u.SystemParametersInfoW(0x0070, 0, ctypes.byref(vitesse), 0)       # SPI_GETMOUSESPEED
    u.SystemParametersInfoW(0x0068, 0, ctypes.byref(lignes), 0)        # SPI_GETWHEELSCROLLLINES
    molette_presente = u.GetSystemMetrics(75)
    boutons = u.GetSystemMetrics(43)
    valeurs = list(accel) + [vitesse.value, lignes.value, molette_presente, boutons]
    for t, delta in ctx.molette[-50:]:
        valeurs += [t, delta]
    return valeurs, (f"précision (accélération) {accel[2]}, vitesse {vitesse.value}/20, "
                     f"molette {lignes.value} lignes/cran, {boutons} boutons")


def lire_usb(ctx):
    """Liste des périphériques USB branchés (PnP)."""
    elements = [e for e in ctx.ps.obtenir("USB").split(";") if e]
    return elements, f"{len(elements)} périphériques USB"


def lire_bt_batterie(ctx):
    """Niveau de batterie des périphériques Bluetooth (souris, casque...) quand ils le déclarent."""
    elements = [e for e in ctx.ps.obtenir("BT").split(";") if e]
    return elements, ", ".join(elements)[:120]


def lire_micro(ctx):
    """
    Écho électrique du micro : on enregistre ~0,2 s via winmm (waveIn) et on ne garde
    QUE le bruit : bits de poids faible + statistiques. Le son lui-même est jeté.
    """
    mm = _win().winmm
    mm.waveInGetNumDevs.restype = wt.UINT
    if mm.waveInGetNumDevs() == 0:
        raise OSError("aucun micro")
    fmt = WAVEFORMATEX(1, 1, 8000, 16000, 2, 16, 0)             # PCM, mono, 8 kHz, 16 bits
    hwi = ctypes.c_void_p()
    mm.waveInOpen.argtypes = [ctypes.POINTER(ctypes.c_void_p), wt.UINT, ctypes.POINTER(WAVEFORMATEX),
                              ctypes.c_size_t, ctypes.c_size_t, wt.DWORD]
    rc = mm.waveInOpen(ctypes.byref(hwi), 0xFFFFFFFF, ctypes.byref(fmt), 0, 0, 0)  # WAVE_MAPPER
    if rc != 0:
        raise OSError(f"waveInOpen code {rc}")
    for nom in ("waveInPrepareHeader", "waveInUnprepareHeader", "waveInAddBuffer"):
        getattr(mm, nom).argtypes = [ctypes.c_void_p, ctypes.POINTER(WAVEHDR), wt.UINT]
    tampon = ctypes.create_string_buffer(3200)
    hdr = WAVEHDR()
    hdr.lpData, hdr.dwBufferLength = ctypes.addressof(tampon), 3200
    prepare = False
    try:
        if mm.waveInPrepareHeader(hwi, ctypes.byref(hdr), ctypes.sizeof(hdr)) != 0:
            raise OSError("waveInPrepareHeader a échoué")
        prepare = True
        if mm.waveInAddBuffer(hwi, ctypes.byref(hdr), ctypes.sizeof(hdr)) != 0:
            raise OSError("waveInAddBuffer a échoué")
        if mm.waveInStart(hwi) != 0:
            raise OSError("waveInStart a échoué")
        limite = time.perf_counter() + 1.5
        while not (hdr.dwFlags & 1) and time.perf_counter() < limite:    # WHDR_DONE
            time.sleep(0.01)
        mm.waveInStop(hwi)
        mm.waveInReset(hwi)
        if not (hdr.dwFlags & 1):
            raise TimeoutError("le micro n'a rien renvoyé")
        brut = tampon.raw[:hdr.dwBytesRecorded]
    finally:
        if prepare:
            mm.waveInUnprepareHeader(hwi, ctypes.byref(hdr), ctypes.sizeof(hdr))
        mm.waveInClose(hwi)
    echantillons = [int.from_bytes(brut[i:i + 2], "little", signed=True) for i in range(0, len(brut) - 1, 2)]
    if not echantillons or not any(echantillons):
        raise OSError("silence total (micro absent ou bloqué par la confidentialité Windows)")
    bits = "".join(str(s & 1) for s in echantillons)                   # bruit thermique = bits faibles
    rms = math.sqrt(sum(s * s for s in echantillons) / len(echantillons))
    passages = sum(1 for a, b in zip(echantillons, echantillons[1:]) if (a < 0) != (b < 0))
    return ([hex(int(bits, 2)), min(echantillons), max(echantillons), int(rms * 1000), passages],
            f"{len(echantillons)} échantillons, bruit RMS {rms:.1f} (son non conservé)")


def lire_audio(ctx):
    """Audio Windows : volume lu par waveOutGetVolume."""
    winmm = _win().winmm
    winmm.waveOutGetVolume.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    vol = ctypes.c_uint32(0)
    if winmm.waveOutGetVolume(0, ctypes.byref(vol)) != 0:
        raise OSError("waveOutGetVolume a échoué")
    g, d = vol.value & 0xFFFF, vol.value >> 16
    return [vol.value], f"volume G {g * 100 // 65535} % / D {d * 100 // 65535} %"


# ---------------------------- Fichiers & Environnement ----------------

def lire_presse_papier(ctx):
    """
    Presse-papier : UNIQUEMENT des métadonnées (numéro de séquence, formats présents).
    Le contenu n'est JAMAIS ouvert : ni OpenClipboard ni GetClipboardData.
    """
    u = _win().user32
    u.GetClipboardSequenceNumber.restype = wt.DWORD
    sequence = u.GetClipboardSequenceNumber()
    nb = u.CountClipboardFormats()
    presents = [int(bool(u.IsClipboardFormatAvailable(code))) for code in (1, 2, 13, 15)]  # texte, image, unicode, fichiers
    return [sequence, nb] + presents, (f"séquence n°{sequence}, {nb} formats "
                                       f"(texte {presents[0] | presents[2]}, image {presents[1]}, fichiers {presents[3]})")


def lire_temp_fichiers(ctx):
    """Nombre de fichiers du dossier Temp (+ date du plus récent), sans lire leur contenu."""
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
    """Le « bruit » des variables d'environnement (leurs valeurs ne sont jamais affichées)."""
    elements = sorted(f"{k}={v}" for k, v in os.environ.items())
    return elements, f"{len(elements)} variables, {sum(len(e) for e in elements)} caractères"


def lire_disque_latence(ctx):
    """Inertie du disque : micro-latence d'écriture forcée (fsync) d'un petit fichier temporaire."""
    chemin = os.path.join(tempfile.gettempdir(), f"chaosdigits_{os.getpid()}_{time.perf_counter_ns()}.tmp")
    fd = os.open(chemin, os.O_CREAT | os.O_WRONLY | getattr(os, "O_BINARY", 0))
    durees = []
    try:
        bloc = bytes(range(256)) * 16                                  # 4 Ko
        for _ in range(16):
            t0 = time.perf_counter_ns()
            os.write(fd, bloc)
            os.fsync(fd)                                               # attend le vrai disque
            durees.append(time.perf_counter_ns() - t0)
    finally:
        os.close(fd)
        try:
            os.remove(chemin)
        except OSError:
            pass
    return durees, f"16 écritures forcées : min {min(durees) // 1000} µs, max {max(durees) // 1000} µs"


# ---------------------------- Réseau & Matériel -----------------------

def _snapshot_reseau():
    """Somme des compteurs de toutes les interfaces réseau (iphlpapi.GetIfTable)."""
    iph = _win().iphlpapi
    iph.GetIfTable.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.ULONG), wt.BOOL]
    taille = wt.ULONG(0)
    iph.GetIfTable(None, ctypes.byref(taille), False)            # 1er appel : demande la taille
    if taille.value == 0:
        raise OSError("table réseau vide")
    tampon = ctypes.create_string_buffer(taille.value)
    if iph.GetIfTable(tampon, ctypes.byref(taille), False) != 0:
        raise OSError("GetIfTable a échoué")
    n = ctypes.c_uint32.from_buffer(tampon).value
    lignes = (MIB_IFROW * n).from_buffer(tampon, 4)
    champs = ("dwInOctets", "dwOutOctets", "dwInUcastPkts", "dwOutUcastPkts", "dwInDiscards",
              "dwOutDiscards", "dwInErrors", "dwOutErrors", "dwInUnknownProtos", "dwOutQLen")
    return {c: sum(getattr(l, c) for l in lignes) for c in champs}


def lire_reseau(ctx):
    """Réseau/Wi-Fi : octets envoyés/reçus et activité sur 60 ms."""
    a = _snapshot_reseau()
    t1 = time.perf_counter_ns()
    time.sleep(0.06)
    b = _snapshot_reseau()
    t2 = time.perf_counter_ns()
    dr, de = (b["dwInOctets"] - a["dwInOctets"]) & M64, (b["dwOutOctets"] - a["dwOutOctets"]) & M64
    return ([b["dwInOctets"], b["dwOutOctets"], dr, de, t2 - t1],
            f"reçu {b['dwInOctets']} o, envoyé {b['dwOutOctets']} o, activité 60 ms : {dr} o ↓ / {de} o ↑")


def lire_nic_meteo(ctx):
    """Micro-météo de la carte réseau : paquets perdus (discards) et erreurs."""
    s = _snapshot_reseau()
    return list(s.values()), (f"erreurs {s['dwInErrors']}↓/{s['dwOutErrors']}↑, "
                              f"perdus {s['dwInDiscards']}↓/{s['dwOutDiscards']}↑, file {s['dwOutQLen']}")


def lire_ip_arp(ctx):
    """Adresse IP locale (sans envoyer de paquet) + table ARP active (GetIpNetTable)."""
    ip = None
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))            # UDP : choisit la route, n'envoie RIEN
        ip = s.getsockname()[0]
    except OSError:
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except OSError:
            pass
    finally:
        s.close()
    iph = _win().iphlpapi
    iph.GetIpNetTable.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.ULONG), wt.BOOL]
    taille = wt.ULONG(0)
    iph.GetIpNetTable(None, ctypes.byref(taille), False)
    if taille.value < 4:
        raise OSError("table ARP vide")
    tampon = ctypes.create_string_buffer(taille.value)
    if iph.GetIpNetTable(tampon, ctypes.byref(taille), False) != 0:
        raise OSError("GetIpNetTable a échoué")
    n = ctypes.c_uint32.from_buffer(tampon).value
    lignes = (MIB_IPNETROW * n).from_buffer(tampon, 4)
    valeurs = [ip or "inconnue"]
    for l in lignes:
        valeurs += [l.dwAddr, bytes(l.bPhysAddr[:l.dwPhysAddrLen]).hex(), l.dwType]
    return valeurs, f"IP locale {'détectée' if ip else 'inconnue'}, {n} entrées ARP"


def lire_materiel(ctx):
    """Marques et modèles : processeur, BIOS, carte mère (registre) + disque, RAM, GPU (WMI)."""
    infos = []

    def reg(label, chemin, nom):
        try:
            infos.append((label, str(_reg(winreg.HKEY_LOCAL_MACHINE, chemin, nom)).strip()))
        except Exception:
            pass

    reg("CPU", r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString")
    reg("PC", r"HARDWARE\DESCRIPTION\System\BIOS", "SystemManufacturer")
    reg("Modèle", r"HARDWARE\DESCRIPTION\System\BIOS", "SystemProductName")
    reg("Carte mère", r"HARDWARE\DESCRIPTION\System\BIOS", "BaseBoardProduct")
    reg("BIOS", r"HARDWARE\DESCRIPTION\System\BIOS", "BIOSVendor")
    try:
        for morceau in ctx.ps.obtenir("HW").split(";"):
            if "=" in morceau:
                k, _, v = morceau.partition("=")
                if v.strip():
                    infos.append((k, v.strip()))
    except Exception:
        pass
    if not infos:
        raise OSError("aucune information matérielle")
    return [f"{k}={v}" for k, v in infos], " ; ".join(f"{k}: {v}" for k, v in infos)[:300]


# ======================================================================
# 6. TABLE DES SOURCES
# ======================================================================

CAT_CPU = "Processeur & Système"
CAT_MEM = "Processus & Mémoire"
CAT_HOR = "Horloges"
CAT_AFF = "Fenêtres & Affichage"
CAT_PER = "Clavier, Souris & Périphériques"
CAT_FIC = "Fichiers & Environnement"
CAT_RES = "Réseau & Matériel"
CATEGORIES = [CAT_CPU, CAT_MEM, CAT_HOR, CAT_AFF, CAT_PER, CAT_FIC, CAT_RES]

# (clé, catégorie, libellé, poids d'entropie estimé, fonction)
SOURCES = [
    ("cpu_temp", CAT_CPU, "Température du CPU", 6, lire_cpu_temp),
    ("interruptions", CAT_CPU, "Interruptions matérielles", 15, lire_interruptions),
    ("uptime", CAT_CPU, "Uptime Windows", 2, lire_uptime),
    ("evenements", CAT_CPU, "Observateur d'événements", 8, lire_evenements),
    ("jitter", CAT_CPU, "CPU Jitter", 30, lire_jitter),
    ("systeme", CAT_CPU, "Disque/RAM/Batterie", 8, lire_systeme),
    ("processus_threads", CAT_MEM, "Processus et threads actifs", 10, lire_processus_threads),
    ("fautes_page", CAT_MEM, "Fautes de page (RAM)", 12, lire_fautes_page),
    ("session_adresses", CAT_MEM, "ID de session + adresses Python", 8, lire_session_adresses),
    ("collisions_threads", CAT_MEM, "Collisions de threads Python", 25, lire_collisions_threads),
    ("pile_gc", CAT_MEM, "Pile d'appels + ramasse-miettes", 10, lire_pile_gc),
    ("hpet", CAT_HOR, "Compteur haute fréquence (HPET)", 20, lire_hpet),
    ("drift", CAT_HOR, "Dérive des horloges (Clock Drift)", 25, lire_drift),
    ("fenetres", CAT_AFF, "Position/taille des fenêtres", 12, lire_fenetres),
    ("couleurs_fond", CAT_AFF, "Couleurs système + fond d'écran", 3, lire_couleurs_fond),
    ("pixel_curseur", CAT_AFF, "Pixels sous le curseur (ombre/transparence)", 10, lire_pixel_curseur),
    ("pixels", CAT_AFF, "Pixels écran", 20, lire_pixels),
    ("luminosite", CAT_AFF, "Luminosité", 2, lire_luminosite),
    ("souris", CAT_PER, "Souris (historique 5 s)", 40, lire_souris),
    ("clavier", CAT_PER, "Clavier (Verr Maj/Num, inactivité)", 15, lire_clavier),
    ("precision_molette", CAT_PER, "Précision curseur + molette", 6, lire_precision_molette),
    ("usb", CAT_PER, "Périphériques USB", 3, lire_usb),
    ("bt_batterie", CAT_PER, "Batterie Bluetooth (souris/casque)", 3, lire_bt_batterie),
    ("micro", CAT_PER, "Bruit électrique du micro", 35, lire_micro),
    ("audio", CAT_PER, "Audio Windows", 3, lire_audio),
    ("presse_papier", CAT_FIC, "Presse-papier (métadonnées seules)", 3, lire_presse_papier),
    ("temp_fichiers", CAT_FIC, "Fichiers du dossier Temp", 5, lire_temp_fichiers),
    ("env_bruit", CAT_FIC, "Variables d'environnement", 3, lire_env_bruit),
    ("disque_latence", CAT_FIC, "Latence d'écriture du disque", 25, lire_disque_latence),
    ("reseau", CAT_RES, "Réseau/Wi-Fi", 12, lire_reseau),
    ("nic_meteo", CAT_RES, "Micro-météo carte réseau", 6, lire_nic_meteo),
    ("ip_arp", CAT_RES, "IP locale + table ARP", 8, lire_ip_arp),
    ("materiel", CAT_RES, "Marques et modèles du matériel", 2, lire_materiel),
]
SOURCES_PS = {"cpu_temp", "interruptions", "fautes_page", "luminosite", "usb", "bt_batterie", "materiel"}
PROFIL_RECOMMANDE = ["souris", "clavier", "pixels", "pixel_curseur", "jitter", "hpet", "drift",
                     "reseau", "nic_meteo", "interruptions", "fautes_page", "processus_threads",
                     "collisions_threads", "pile_gc", "session_adresses", "disque_latence",
                     "fenetres", "systeme", "uptime"]


def executer_source(source, ctx):
    """Lance UNE source. Ne plante jamais : renvoie ('ok'|'echec', valeurs, résumé, durée_ms)."""
    t0 = time.perf_counter()
    try:
        valeurs, resume = source[4](ctx)
        return "ok", valeurs, resume, (time.perf_counter() - t0) * 1000
    except Exception as e:
        return "echec", [], f"{type(e).__name__}: {e}"[:160], (time.perf_counter() - t0) * 1000


def construire_graine(horloges, resultats):
    """
    Assemble le « pool » d'entropie. TOUT est converti en ASCII : cle=val1,val2,...;
    `resultats` : {cle: (statut, valeurs, resume, duree)}
    """
    pool = bytearray()
    for v in horloges:
        pool += vers_ascii(v) + b";"
    for cle, (statut, valeurs, _resume, duree) in resultats.items():
        pool += vers_ascii(cle) + b"="
        pool += donnees_ascii(valeurs) if statut == "ok" else b"ECHEC"
        pool += b"@" + vers_ascii(int(duree * 1e6)) + b";"     # la durée de lecture ajoute du chaos
    return bytes(pool)


def horloges_de_base():
    return [time.perf_counter_ns(), time.time_ns(), time.process_time_ns(), id(object())]


# ======================================================================
# 7. L'INTERFACE
# ======================================================================

COULEURS = {"attente": "gray55", "cours": "#f1c40f", "ok": "#2ecc71", "echec": "#e74c3c", "off": "gray40"}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title("ChaosDigits — chaos matériel → chiffres")
        self.geometry("920x1000")
        self.minsize(760, 700)

        self.vars = {s[0]: ctk.BooleanVar(value=True) for s in SOURCES}
        self.statuts = {}
        self.occupe = False
        self.hist_souris, self.hist_molette, self.hist_touches = deque(), deque(), deque()
        self._derniere_pos, self._appuyees = None, {}
        self.file = queue.Queue()
        self.dernier_resultat = ""

        self._construire()
        self.bind_all("<KeyPress>", self._touche_pressee, add="+")
        self.bind_all("<KeyRelease>", self._touche_relachee, add="+")
        self.bind_all("<MouseWheel>", self._molette, add="+")
        self._suivi_passif()               # enregistre en continu les 5 dernières secondes
        self._maj_jauge()

    # ---------------------------------------------------------------- UI
    def _construire(self):
        corps = ctk.CTkScrollableFrame(self, fg_color="transparent")
        corps.pack(fill="both", expand=True, padx=10, pady=10)
        corps.grid_columnconfigure(0, weight=1)
        r = 0
        ctk.CTkLabel(corps, text="🎲 ChaosDigits", font=ctk.CTkFont(size=30, weight="bold")
                     ).grid(row=r, column=0, pady=(6, 0)); r += 1
        ctk.CTkLabel(corps, text="Clique sur « Générer » et attends : tout est lu automatiquement",
                     text_color="gray70").grid(row=r, column=0, pady=(0, 10)); r += 1
        if sys.platform != "win32":
            ctk.CTkLabel(corps, text="⚠️ Windows requis : la plupart des sources afficheront « Échec ».",
                         text_color="#e67e22").grid(row=r, column=0); r += 1

        # --- longueur
        f = ctk.CTkFrame(corps)
        f.grid(row=r, column=0, sticky="ew", pady=6); r += 1
        f.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(f, text="Longueur (1 – 1000 chiffres)").grid(row=0, column=0, columnspan=2,
                                                                 sticky="w", padx=12, pady=(8, 0))
        self.curseur = ctk.CTkSlider(f, from_=1, to=1000, number_of_steps=999, command=self._curseur_change)
        self.curseur.set(16)
        self.curseur.grid(row=1, column=0, sticky="ew", padx=12, pady=10)
        self.entree = ctk.CTkEntry(f, width=80, justify="center")
        self.entree.insert(0, "16")
        self.entree.grid(row=1, column=1, padx=12)
        self.entree.bind("<KeyRelease>", self._entree_change)
        self.entree.bind("<FocusOut>", self._entree_valide)

        # --- boutons de sélection
        b = ctk.CTkFrame(corps, fg_color="transparent")
        b.grid(row=r, column=0, pady=4); r += 1
        ctk.CTkButton(b, text="Tout cocher", width=130, command=self._tout_cocher).pack(side="left", padx=5)
        ctk.CTkButton(b, text="Profil Recommandé", width=160, fg_color="#2d8f5a", hover_color="#237149",
                      command=self._profil_recommande).pack(side="left", padx=5)
        ctk.CTkButton(b, text="Tout décocher", width=130, fg_color="gray35",
                      command=self._tout_decocher).pack(side="left", padx=5)

        # --- sources par catégorie, avec leur statut
        for cat in CATEGORIES:
            cadre = ctk.CTkFrame(corps)
            cadre.grid(row=r, column=0, sticky="ew", pady=5); r += 1
            cadre.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(cadre, text=cat, font=ctk.CTkFont(size=14, weight="bold")
                         ).grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(8, 2))
            for i, s in enumerate([s for s in SOURCES if s[1] == cat]):
                ctk.CTkCheckBox(cadre, text=s[2], variable=self.vars[s[0]], command=self._maj_jauge
                                ).grid(row=1 + i, column=0, sticky="w", padx=16, pady=3)
                lbl = ctk.CTkLabel(cadre, text="· en attente", text_color=COULEURS["attente"], width=110, anchor="e")
                lbl.grid(row=1 + i, column=1, sticky="e", padx=14)
                self.statuts[s[0]] = lbl

        # --- jauge d'entropie
        f = ctk.CTkFrame(corps)
        f.grid(row=r, column=0, sticky="ew", pady=6); r += 1
        f.grid_columnconfigure(0, weight=1)
        self.jauge_texte = ctk.CTkLabel(f, text="", font=ctk.CTkFont(size=15, weight="bold"))
        self.jauge_texte.grid(row=0, column=0, pady=(10, 4))
        self.jauge_barre = ctk.CTkProgressBar(f, height=14)
        self.jauge_barre.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))

        self.bouton = ctk.CTkButton(corps, text="🎲  Générer", height=48,
                                    font=ctk.CTkFont(size=17, weight="bold"), command=self.lancer)
        self.bouton.grid(row=r, column=0, sticky="ew", pady=10); r += 1

        # --- progression
        self.zone_calcul = ctk.CTkFrame(corps)
        self.zone_calcul.grid(row=r, column=0, sticky="ew", pady=6); r += 1
        self.zone_calcul.grid_columnconfigure(0, weight=1)
        self.lbl_calcul = ctk.CTkLabel(self.zone_calcul, text="")
        self.lbl_calcul.grid(row=0, column=0, pady=(10, 4))
        self.barre_calcul = ctk.CTkProgressBar(self.zone_calcul)
        self.barre_calcul.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.zone_calcul.grid_remove()

        # --- résultat
        self.zone_res = ctk.CTkFrame(corps)
        self.zone_res.grid(row=r, column=0, sticky="ew", pady=6)
        self.zone_res.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self.zone_res, text="Résultat", font=ctk.CTkFont(size=15, weight="bold")
                     ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 2))
        self.txt_res = ctk.CTkTextbox(self.zone_res, height=140, wrap="char",
                                      font=ctk.CTkFont(family="Consolas", size=17))
        self.txt_res.grid(row=1, column=0, sticky="ew", padx=12, pady=4)
        self.btn_copier = ctk.CTkButton(self.zone_res, text="📋 Copier", width=140, command=self._copier)
        self.btn_copier.grid(row=2, column=0, pady=6)
        ctk.CTkLabel(self.zone_res, text="Bilan des sources et valeurs capturées",
                     text_color="gray70").grid(row=3, column=0, sticky="w", padx=12)
        self.txt_resume = ctk.CTkTextbox(self.zone_res, height=420, wrap="word")
        self.txt_resume.grid(row=4, column=0, sticky="ew", padx=12, pady=(2, 12))
        self.zone_res.grid_remove()

    # ------------------------------------------- longueur (curseur <-> case)
    def longueur(self):
        try:
            return min(1000, max(1, int(self.entree.get().strip())))
        except ValueError:
            return 16

    def _curseur_change(self, valeur):
        self.entree.delete(0, "end")
        self.entree.insert(0, str(int(round(valeur))))
        self._maj_jauge()

    def _entree_change(self, _evt=None):
        txt = self.entree.get().strip()
        if txt.isdigit():
            self.curseur.set(min(1000, max(1, int(txt))))
            self._maj_jauge()

    def _entree_valide(self, _evt=None):
        n = self.longueur()
        self.entree.delete(0, "end")
        self.entree.insert(0, str(n))
        self.curseur.set(n)
        self._maj_jauge()

    # ------------------------------------------------------ cases et jauge
    def _tout_cocher(self):
        for v in self.vars.values():
            v.set(True)
        self._maj_jauge()

    def _tout_decocher(self):
        for v in self.vars.values():
            v.set(False)
        self._maj_jauge()

    def _profil_recommande(self):
        for cle, v in self.vars.items():
            v.set(cle in PROFIL_RECOMMANDE)
        self._maj_jauge()

    def _maj_jauge(self):
        score = sum(s[3] for s in SOURCES if self.vars[s[0]].get())
        besoin = 80 + 0.12 * self.longueur()
        ratio = score / besoin
        if ratio < 1:
            niveau, couleur = "Trop faible", "#e74c3c"
        elif ratio < 1.6:
            niveau, couleur = "Recommandée", "#2ecc71"
        else:
            niveau, couleur = "Chaos Maximum", "#a569ff"
        nb = sum(1 for s in SOURCES if self.vars[s[0]].get())
        self.jauge_barre.set(min(1.0, ratio / 2))
        self.jauge_barre.configure(progress_color=couleur)
        self.jauge_texte.configure(text=f"Entropie : {niveau}  ({nb}/{len(SOURCES)} sources)", text_color=couleur)

    # --------------------------------- suivi passif (aucune action demandée)
    def _position_souris(self):
        try:
            pt = wt.POINT()
            if ctypes.windll.user32.GetCursorPos(ctypes.byref(pt)):
                return pt.x, pt.y
        except Exception:
            pass
        try:
            return self.winfo_pointerxy()
        except Exception:
            return None

    def _suivi_passif(self):
        """Tourne en tâche de fond dès l'ouverture : garde 6 s d'historique de la souris."""
        t = time.perf_counter_ns()
        pos = self._position_souris()
        if pos is not None and pos != self._derniere_pos:
            self._derniere_pos = pos
            self.hist_souris.append((t, pos[0], pos[1]))
        limite = t - 6_000_000_000
        for h in (self.hist_souris, self.hist_molette, self.hist_touches):
            while h and h[0][0] < limite:
                h.popleft()
        self.after(10, self._suivi_passif)

    def _touche_pressee(self, evt):
        if evt.keycode not in self._appuyees:
            self._appuyees[evt.keycode] = time.perf_counter_ns()

    def _touche_relachee(self, evt):
        t0 = self._appuyees.pop(evt.keycode, None)
        if t0 is not None:
            self.hist_touches.append((t0, time.perf_counter_ns() - t0))   # timing seulement, pas la touche

    def _molette(self, evt):
        self.hist_molette.append((time.perf_counter_ns(), evt.delta))

    # ------------------------------------------------------------ pipeline
    def _instantane(self):
        """Photo des 5 dernières secondes d'activité (souris, molette, frappes)."""
        limite = time.perf_counter_ns() - 5_000_000_000
        return Contexte(
            souris=[e for e in self.hist_souris if e[0] >= limite],
            pos=self._position_souris(),
            molette=[e for e in self.hist_molette if e[0] >= limite],
            touches=[e for e in self.hist_touches if e[0] >= limite])

    def lancer(self):
        if self.occupe:
            return
        selection = [s for s in SOURCES if self.vars[s[0]].get()]
        if not selection:
            self.jauge_texte.configure(text="Coche au moins une source !", text_color="#e74c3c")
            return
        self.occupe = True
        self.bouton.configure(state="disabled")
        self.zone_res.grid_remove()
        for s in SOURCES:
            actif = self.vars[s[0]].get()
            self.statuts[s[0]].configure(text="· en attente" if actif else "— désactivée",
                                         text_color=COULEURS["attente" if actif else "off"])
        ctx = self._instantane()
        ctx.ps = PowerShellCache()
        if any(s[0] in SOURCES_PS for s in selection):
            ctx.ps.demarrer()                                  # PowerShell travaille en parallèle
        self.horloges = horloges_de_base()
        self.resultats = {}
        self._total = len(selection)
        selection.sort(key=lambda s: s[0] in SOURCES_PS)       # sources PowerShell en dernier
        self.zone_calcul.grid()
        self.barre_calcul.set(0)
        self.lbl_calcul.configure(text="📡 Lecture des sources…")
        threading.Thread(target=self._travail, args=(selection, ctx), daemon=True).start()
        self._poll_travail()

    def _travail(self, selection, ctx):
        """Thread : lit chaque source ; une source qui échoue n'arrête rien."""
        for s in selection:
            self.file.put(("debut", s[0]))
            self.file.put(("fin", s[0], executer_source(s, ctx)))
        self.file.put(("tout",))

    def _poll_travail(self):
        try:
            while True:
                msg = self.file.get_nowait()
                if msg[0] == "debut":
                    self.statuts[msg[1]].configure(text="⏳ lecture…", text_color=COULEURS["cours"])
                elif msg[0] == "fin":
                    cle, (statut, valeurs, resume, duree) = msg[1], msg[2]
                    self.resultats[cle] = (statut, valeurs, resume, duree)
                    if statut == "ok":
                        self.statuts[cle].configure(text="✅ OK", text_color=COULEURS["ok"])
                    else:
                        self.statuts[cle].configure(text="❌ Échec", text_color=COULEURS["echec"])
                    self.barre_calcul.set(len(self.resultats) / self._total * 0.5)
                    self.lbl_calcul.configure(text=f"📡 Sources lues : {len(self.resultats)}/{self._total}")
                elif msg[0] == "tout":
                    self._demarrer_calcul()
                    return
        except queue.Empty:
            pass
        self.after(30, self._poll_travail)

    def _demarrer_calcul(self):
        n = self.longueur()
        self.pool = construire_graine(self.horloges + horloges_de_base(), self.resultats)
        self.moulin = MoulinMathematique(self.pool)
        self._duree = 0.5 + min(n, 500) / 500 * 1.0          # ~0,5 s pour 5 chiffres, ~1,5 s dès 500
        self._tours_total = 1500 + 12 * n
        self._tours_faits = 0
        self._t0 = time.perf_counter()
        self._tick_calcul()

    def _tick_calcul(self):
        p = min(1.0, (time.perf_counter() - self._t0) / self._duree)
        cible = int(p * self._tours_total)
        while self._tours_faits < cible:
            self.moulin.tour()
            self._tours_faits += 1
        self.moulin.injecter(time.perf_counter_ns())
        self.barre_calcul.set(0.5 + p * 0.5)
        self.lbl_calcul.configure(text=f"⚙️ Moulin : {self.moulin.derniere_formule}")
        if p < 1.0:
            self.after(30, self._tick_calcul)
        else:
            self._terminer()

    def _terminer(self):
        n = self.longueur()
        self.dernier_resultat = self.moulin.chiffres(n)
        self.zone_calcul.grid_remove()
        self.txt_res.configure(state="normal")
        self.txt_res.delete("1.0", "end")
        self.txt_res.insert("1.0", self.dernier_resultat)
        self.txt_res.configure(state="disabled")

        ok = sum(1 for r in self.resultats.values() if r[0] == "ok")
        ko = len(self.resultats) - ok
        lignes = [f"Bilan : {ok} réussies ✅ / {ko} en échec ❌ / {len(SOURCES) - len(self.resultats)} désactivées", ""]
        for cat in CATEGORIES:
            lignes.append(f"[{cat}]")
            for s in SOURCES:
                if s[1] == cat and s[0] in self.resultats:
                    statut, _v, resume, duree = self.resultats[s[0]]
                    if statut == "ok":
                        lignes.append(f"  ✅ {s[2]} — {resume} ({duree:.0f} ms)")
                    else:
                        lignes.append(f"  ❌ {s[2]} — Échec ({resume})")
            lignes.append("")
        ascii_ok = all(b < 128 for b in self.pool)
        repart = " ".join(f"{d}:{self.dernier_resultat.count(str(d))}" for d in range(10))
        lignes.append(f"Octets ASCII injectés : {len(self.pool)} (tous < 128 : {'oui' if ascii_ok else 'NON'}) ; "
                      f"début : {list(self.pool[:12])}")
        lignes.append(f"Répartition des chiffres : {repart}")
        self.txt_resume.configure(state="normal")
        self.txt_resume.delete("1.0", "end")
        self.txt_resume.insert("1.0", "\n".join(lignes))
        self.txt_resume.configure(state="disabled")
        self.zone_res.grid()
        self.occupe = False
        self.bouton.configure(state="normal")

    def _copier(self):
        self.clipboard_clear()
        self.clipboard_append(self.dernier_resultat)       # chiffres purs, sans espace
        self.btn_copier.configure(text="✅ Copié !")
        self.after(1500, lambda: self.btn_copier.configure(text="📋 Copier"))


# ======================================================================
# 8. MODE DIAGNOSTIC (sans interface) : python main.py --diagnostic
# ======================================================================

def diagnostic():
    """Teste les 33 sources une par une et affiche OK / Échec dans le terminal."""
    ctx = Contexte(ps=PowerShellCache())
    ctx.ps.demarrer()
    resultats, t0 = {}, time.perf_counter()
    print(f"ChaosDigits — diagnostic des {len(SOURCES)} sources\n")
    for cat in CATEGORIES:
        print(f"[{cat}]")
        for s in [s for s in SOURCES if s[1] == cat]:
            res = executer_source(s, ctx)
            resultats[s[0]] = res
            marque = "OK    " if res[0] == "ok" else "ÉCHEC "
            print(f"  {marque} {s[2]:<46} {res[3]:7.0f} ms  {res[2][:90]}")
    ok = sum(1 for r in resultats.values() if r[0] == "ok")
    graine = construire_graine(horloges_de_base(), resultats)
    chiffres = MoulinMathematique(graine).chiffres(32)
    print(f"\nBilan : {ok} OK / {len(resultats) - ok} échec(s) sur {len(resultats)} sources "
          f"en {time.perf_counter() - t0:.1f} s")
    print(f"Graine ASCII : {len(graine)} octets, tous < 128 : {all(b < 128 for b in graine)}")
    print(f"Exemple de 32 chiffres : {chiffres}")


def main():
    if "--diagnostic" in sys.argv:
        diagnostic()
    else:
        App().mainloop()


if __name__ == "__main__":
    main()
