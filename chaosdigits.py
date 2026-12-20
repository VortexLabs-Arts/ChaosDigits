# -*- coding: utf-8 -*-
import argparse
import base64
import csv
import ctypes
import ctypes.wintypes as wt
import gc
import glob
import io
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

try:
    import winreg
except ImportError:
    winreg = None

__all__ = ["code", "codes"]

THEME = {
    "fond": "#070B14",
    "carte": "#0F1626",
    "bordure": "#1E2A44",
    "champ": "#0A1120",
    "primaire": "#22D3EE",
    "primaire_survol": "#67E8F9",
    "sur_primaire": "#04121A",
    "secondaire": "#8B5CF6",
    "orange": "#F59E0B",
    "bleu": "#3B82F6",
    "texte": "#E6EDF7",
    "texte_doux": "#8FA3C0",
    "succes": "#34D399",
    "erreur": "#F87171",
    "grille": "#111C31",
    "grille_forte": "#1A2A47",
    "bulle": "#67E8F9",
    "bulle_douce": "#2B6F7E",
}
EFFETS = ("complets", "legers", "aucun")
MAX_CODES_INTERFACE = 1000
PRESETS = [
    ("Chiffres", "X" * 16, "chiffres"),
    ("Code promo", "PROMO-XXXX", "alnum"),
    ("Clé de licence", "XXXXX-XXXXX-XXXXX-XXXXX", "alnum"),
    ("Code PIN", "XXXXXX", "chiffres"),
    ("Lettres + chiffres", "X" * 12, "alnum"),
]
POISSONS = {
    "bleu": (["#0B1E3F", "#102A5C", "#16397D", "#1E4FA8", "#16397D"],
             ["#3B82F6", "#60A5FA", "#93C5FD", "#DBEAFE", "#F8FAFC"]),
    "orange": (["#3A2206", "#5A3308", "#7C470B", "#A35E0F", "#7C470B"],
               ["#F59E0B", "#FBBF24", "#FCD34D", "#FEF3C7", "#FFFBEB"]),
}
GLYPHES_POISSON = "#%$&@SX8Z"

M64 = 0xFFFFFFFFFFFFFFFF
M32 = 0xFFFFFFFF
P61 = (1 << 61) - 1
OR64 = 0x9E3779B97F4A7C15
CREATE_NO_WINDOW = 0x08000000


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

    def symboles(self, alphabet, k):
        taille = len(alphabet)
        limite = 256 - 256 % taille
        sortie = []
        while len(sortie) < k:
            w = self.mot()
            for _ in range(8):
                b = w & 0xFF
                w >>= 8
                if b < limite:
                    sortie.append(alphabet[b % taille])
        return sortie[:k]

    def entier_sous(self, borne):
        bits = (borne - 1).bit_length()
        while True:
            x = 0
            for _ in range((bits + 63) // 64):
                x = (x << 64) | self.mot()
            x &= (1 << bits) - 1
            if x < borne:
                return x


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


def _win():
    if sys.platform != "win32":
        raise OSError("Windows requis")
    return ctypes.windll


class Contexte:

    def __init__(self, ps=None, souris=None, pos=None, molette=None, touches=None, racine="/"):
        self.ps = ps
        self.racine = racine
        self.souris = souris or []
        self.pos = pos
        self.molette = molette or []
        self.touches = touches or []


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


class MIB_IPNETROW(ctypes.Structure):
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


def lire_cpu_temp(ctx):
    temps = [float(x) for x in ctx.ps.obtenir("TEMP").split(",") if x.strip()]
    if not temps:
        raise OSError("aucune sonde")
    return temps, " / ".join(f"{t:.1f} °C" for t in temps)


def lire_interruptions(ctx):
    irq, dpc = (int(x) for x in ctx.ps.obtenir("IRQ").split(",")[:2])
    return [irq, dpc], f"{irq} interruptions cumulées, {dpc} DPC"


def lire_uptime(ctx):
    k = _win().kernel32
    k.GetTickCount64.restype = ctypes.c_uint64
    ms = k.GetTickCount64()
    jours, reste = divmod(ms // 1000, 86400)
    heures, reste = divmod(reste, 3600)
    return [ms, time.perf_counter_ns()], f"allumé depuis {jours} j {heures} h {reste // 60} min"


def lire_evenements(ctx):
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
        if not adv.ReadEventLogW(h, 0x0001 | 0x0008, 0, tampon, 65536,
                                 ctypes.byref(lus), ctypes.byref(besoin)):
            raise OSError("lecture du journal refusée")
        brut, pos, valeurs = tampon.raw[:lus.value], 0, [total.value, ancien.value]
        while pos + 24 <= len(brut) and len(valeurs) < 2 + 40 * 3:
            longueur = int.from_bytes(brut[pos:pos + 4], "little")
            if longueur < 56:
                break
            valeurs += [int.from_bytes(brut[pos + 8:pos + 12], "little"),
                        int.from_bytes(brut[pos + 12:pos + 16], "little"),
                        int.from_bytes(brut[pos + 20:pos + 24], "little")]
            pos += longueur
    finally:
        adv.CloseEventLog(h)
    return valeurs, f"{total.value} événements au total, {(len(valeurs) - 2) // 3} derniers lus"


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


def lire_systeme(ctx):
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


def lire_processus_threads(ctx):
    pi = PERFORMANCE_INFORMATION()
    pi.cb = ctypes.sizeof(pi)
    if not _win().psapi.GetPerformanceInfo(ctypes.byref(pi), pi.cb):
        raise OSError("GetPerformanceInfo a échoué")
    return ([pi.ProcessCount, pi.ThreadCount, pi.HandleCount, pi.CommitTotal,
             pi.KernelPaged, pi.KernelNonpaged],
            f"{pi.ProcessCount} processus, {pi.ThreadCount} threads, {pi.HandleCount} handles")


def lire_fautes_page(ctx):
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


def lire_hpet(ctx):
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


def lire_fenetres(ctx):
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
    cb = proto(rappel)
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
    u = _win().user32
    u.GetSysColor.restype = wt.DWORD
    couleurs = [u.GetSysColor(i) for i in range(31)]
    valeurs, resume = list(couleurs), []
    tampon = ctypes.create_unicode_buffer(260)
    if u.SystemParametersInfoW(0x0073, 260, tampon, 0):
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
    contraste = int((max(lum) - min(lum)) * 100)
    ombre = wt.BOOL(0)
    u.SystemParametersInfoW(0x101A, 0, ctypes.byref(ombre), 0)
    alpha = 255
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
    v = int(ctx.ps.obtenir("BRI").split(",")[0])
    return [v, time.perf_counter_ns()], f"luminosité {v} %"


def lire_souris(ctx):
    pos = ctx.pos
    if pos is None:
        if sys.platform != "win32":
            raise OSError("position de la souris inconnue sans fenêtre ouverte")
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
    u = _win().user32
    accel = (ctypes.c_int * 3)()
    if not u.SystemParametersInfoW(0x0003, 0, accel, 0):
        raise OSError("SPI_GETMOUSE a échoué")
    vitesse, lignes = ctypes.c_int(0), wt.UINT(0)
    u.SystemParametersInfoW(0x0070, 0, ctypes.byref(vitesse), 0)
    u.SystemParametersInfoW(0x0068, 0, ctypes.byref(lignes), 0)
    molette_presente = u.GetSystemMetrics(75)
    boutons = u.GetSystemMetrics(43)
    valeurs = list(accel) + [vitesse.value, lignes.value, molette_presente, boutons]
    for t, delta in ctx.molette[-50:]:
        valeurs += [t, delta]
    return valeurs, (f"précision (accélération) {accel[2]}, vitesse {vitesse.value}/20, "
                     f"molette {lignes.value} lignes/cran, {boutons} boutons")


def lire_usb(ctx):
    elements = [e for e in ctx.ps.obtenir("USB").split(";") if e]
    return elements, f"{len(elements)} périphériques USB"


def lire_bt_batterie(ctx):
    elements = [e for e in ctx.ps.obtenir("BT").split(";") if e]
    return elements, ", ".join(elements)[:120]


def lire_micro(ctx):
    mm = _win().winmm
    mm.waveInGetNumDevs.restype = wt.UINT
    if mm.waveInGetNumDevs() == 0:
        raise OSError("aucun micro")
    fmt = WAVEFORMATEX(1, 1, 8000, 16000, 2, 16, 0)
    hwi = ctypes.c_void_p()
    mm.waveInOpen.argtypes = [ctypes.POINTER(ctypes.c_void_p), wt.UINT, ctypes.POINTER(WAVEFORMATEX),
                              ctypes.c_size_t, ctypes.c_size_t, wt.DWORD]
    rc = mm.waveInOpen(ctypes.byref(hwi), 0xFFFFFFFF, ctypes.byref(fmt), 0, 0, 0)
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
        while not (hdr.dwFlags & 1) and time.perf_counter() < limite:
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
    bits = "".join(str(s & 1) for s in echantillons)
    rms = math.sqrt(sum(s * s for s in echantillons) / len(echantillons))
    passages = sum(1 for a, b in zip(echantillons, echantillons[1:]) if (a < 0) != (b < 0))
    return ([hex(int(bits, 2)), min(echantillons), max(echantillons), int(rms * 1000), passages],
            f"{len(echantillons)} échantillons, bruit RMS {rms:.1f} (son non conservé)")


def lire_audio(ctx):
    winmm = _win().winmm
    winmm.waveOutGetVolume.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
    vol = ctypes.c_uint32(0)
    if winmm.waveOutGetVolume(0, ctypes.byref(vol)) != 0:
        raise OSError("waveOutGetVolume a échoué")
    g, d = vol.value & 0xFFFF, vol.value >> 16
    return [vol.value], f"volume G {g * 100 // 65535} % / D {d * 100 // 65535} %"


def lire_presse_papier(ctx):
    u = _win().user32
    u.GetClipboardSequenceNumber.restype = wt.DWORD
    sequence = u.GetClipboardSequenceNumber()
    nb = u.CountClipboardFormats()
    presents = [int(bool(u.IsClipboardFormatAvailable(code))) for code in (1, 2, 13, 15)]
    return [sequence, nb] + presents, (f"séquence n°{sequence}, {nb} formats "
                                       f"(texte {presents[0] | presents[2]}, image {presents[1]}, fichiers {presents[3]})")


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


def _snapshot_reseau():
    iph = _win().iphlpapi
    iph.GetIfTable.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.ULONG), wt.BOOL]
    taille = wt.ULONG(0)
    iph.GetIfTable(None, ctypes.byref(taille), False)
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
    a = _snapshot_reseau()
    t1 = time.perf_counter_ns()
    time.sleep(0.06)
    b = _snapshot_reseau()
    t2 = time.perf_counter_ns()
    dr, de = (b["dwInOctets"] - a["dwInOctets"]) & M64, (b["dwOutOctets"] - a["dwOutOctets"]) & M64
    return ([b["dwInOctets"], b["dwOutOctets"], dr, de, t2 - t1],
            f"reçu {b['dwInOctets']} o, envoyé {b['dwOutOctets']} o, activité 60 ms : {dr} o ↓ / {de} o ↑")


def lire_nic_meteo(ctx):
    s = _snapshot_reseau()
    return list(s.values()), (f"erreurs {s['dwInErrors']}↓/{s['dwOutErrors']}↑, "
                              f"perdus {s['dwInDiscards']}↓/{s['dwOutDiscards']}↑, file {s['dwOutQLen']}")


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


def lire_ip_arp(ctx):
    ip = _ip_locale()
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


def _chemin(ctx, chemin):
    return os.path.join(ctx.racine, chemin.lstrip("/"))


def _lire_fichier(chemin, limite=262144):
    with open(chemin, encoding="utf-8", errors="replace") as f:
        return f.read(limite)


def _lire(ctx, chemin):
    return _lire_fichier(_chemin(ctx, chemin))


def _champs(dossier, noms):
    infos = {}
    for nom in noms:
        try:
            valeur = _lire_fichier(os.path.join(dossier, nom)).strip()
        except OSError:
            continue
        if valeur:
            infos[nom] = valeur
    return infos


def _entiers(texte):
    return [int(x) for x in re.findall(r"-?\d+", texte)]


def lire_proc_stat(ctx):
    valeurs, infos = [], {}
    for ligne in _lire(ctx, "/proc/stat").splitlines():
        cle, _, reste = ligne.partition(" ")
        if cle.startswith("cpu") or cle in ("intr", "ctxt", "processes", "procs_running", "procs_blocked", "btime"):
            nombres = _entiers(reste)[:64]
            valeurs += nombres
            infos[cle] = nombres
    if not infos.get("ctxt"):
        raise OSError("format de /proc/stat inattendu")
    intr = infos.get("intr", [0])[0]
    return valeurs, (f"{infos['ctxt'][0]} changements de contexte, {intr} interruptions, "
                     f"{infos.get('processes', [0])[0]} processus créés")


def lire_proc_interrupts(ctx):
    totaux = []
    for ligne in _lire(ctx, "/proc/interrupts").splitlines()[1:]:
        _nom, sep, reste = ligne.partition(":")
        if sep:
            totaux.append(sum(int(x) for x in reste.split() if x.isdigit()))
    if not totaux:
        raise OSError("aucune interruption listée")
    return totaux, f"{len(totaux)} lignes d'interruptions, {sum(totaux)} au total"


def lire_meminfo(ctx):
    infos = {}
    for ligne in _lire(ctx, "/proc/meminfo").splitlines():
        cle, _, reste = ligne.partition(":")
        nombres = _entiers(reste)
        if nombres:
            infos[cle.strip()] = nombres[0]
    if "MemTotal" not in infos:
        raise OSError("format de /proc/meminfo inattendu")
    dispo = infos.get("MemAvailable", infos.get("MemFree", 0))
    return list(infos.values()), f"RAM disponible {dispo // 1024} Mo sur {infos['MemTotal'] // 1024} Mo"


def lire_vmstat(ctx):
    infos = {}
    for ligne in _lire(ctx, "/proc/vmstat").splitlines():
        morceaux = ligne.split()
        if len(morceaux) == 2 and morceaux[1].lstrip("-").isdigit():
            infos[morceaux[0]] = int(morceaux[1])
    if "pgfault" not in infos:
        raise OSError("format de /proc/vmstat inattendu")
    return list(infos.values()), f"{infos['pgfault']} fautes de page ({infos.get('pgmajfault', 0)} majeures)"


def lire_loadavg(ctx):
    morceaux = _lire(ctx, "/proc/loadavg").split()
    if len(morceaux) < 5 or "/" not in morceaux[3]:
        raise OSError("format de /proc/loadavg inattendu")
    charges = [float(x) for x in morceaux[:3]]
    return morceaux + [time.perf_counter_ns()], (f"charge {charges[0]:.2f} / {charges[1]:.2f} / {charges[2]:.2f}, "
                                                 f"{morceaux[3].split('/')[1]} tâches")


def lire_uptime_linux(ctx):
    morceaux = _lire(ctx, "/proc/uptime").split()
    allume, repos = float(morceaux[0]), float(morceaux[1])
    jours, reste = divmod(int(allume), 86400)
    heures, reste = divmod(reste, 3600)
    return [allume, repos, time.perf_counter_ns()], f"allumé depuis {jours} j {heures} h {reste // 60} min"


def lire_diskstats(ctx):
    disques = [l.split() for l in _lire(ctx, "/proc/diskstats").splitlines() if len(l.split()) >= 14]
    if not disques:
        raise OSError("aucun disque listé")
    lectures = sum(int(d[3]) for d in disques)
    ecritures = sum(int(d[7]) for d in disques)
    return [x for d in disques for x in d[2:14]], (f"{len(disques)} périphériques bloc, {lectures} lectures, "
                                                   f"{ecritures} écritures")


def lire_net_dev(ctx):
    interfaces = {}
    for ligne in _lire(ctx, "/proc/net/dev").splitlines()[2:]:
        nom, _, reste = ligne.partition(":")
        nombres = _entiers(reste)
        if len(nombres) >= 16:
            interfaces[nom.strip()] = nombres[:16]
    if not interfaces:
        raise OSError("aucune interface réseau")
    t = [sum(c) for c in zip(*interfaces.values())]
    return [x for n in interfaces.values() for x in n], (
        f"{len(interfaces)} interfaces : reçu {t[0]} o, envoyé {t[8]} o, "
        f"perdus {t[3]} reçus / {t[11]} envoyés, erreurs {t[2]} / {t[10]}")


def lire_arp_linux(ctx):
    entrees = [l.split() for l in _lire(ctx, "/proc/net/arp").splitlines()[1:] if len(l.split()) >= 6]
    ip = _ip_locale()
    return [ip or "inconnue"] + [x for e in entrees for x in e], (
        f"IP locale {'détectée' if ip else 'inconnue'}, {len(entrees)} entrées ARP")


def lire_entropie_noyau(ctx):
    dispo = int(_lire(ctx, "/proc/sys/kernel/random/entropy_avail").strip())
    try:
        taille = int(_lire(ctx, "/proc/sys/kernel/random/poolsize").strip())
    except (OSError, ValueError):
        taille = 0
    return [dispo, taille, time.perf_counter_ns()], f"{dispo} bits d'entropie disponibles dans le noyau"


def lire_schedstat(ctx):
    cpus = [l.split() for l in _lire(ctx, "/proc/schedstat").splitlines() if l.startswith("cpu")]
    if not cpus:
        raise OSError("aucun processeur listé")
    execution = sum(int(c[7]) for c in cpus if len(c) > 8 and c[7].isdigit())
    return [x for c in cpus for x in c[1:]], (f"{len(cpus)} processeurs, "
                                              f"{execution // 1000000} ms d'exécution cumulée")


def lire_pression(ctx):
    valeurs, morceaux = [], []
    for ressource in ("cpu", "memory", "io"):
        try:
            texte = _lire(ctx, "/proc/pressure/" + ressource)
        except OSError:
            continue
        totaux, moyennes = re.findall(r"total=(\d+)", texte), re.findall(r"avg10=([\d.]+)", texte)
        if totaux:
            valeurs += totaux + moyennes
            morceaux.append(f"{ressource} {moyennes[0] if moyennes else '?'} %")
    if not valeurs:
        raise OSError("informations de pression (PSI) indisponibles")
    return valeurs, "pression sur 10 s : " + ", ".join(morceaux)


def lire_thermique(ctx):
    sondes = []
    for zone in sorted(glob.glob(_chemin(ctx, "/sys/class/thermal/thermal_zone*"))):
        infos = _champs(zone, ("type", "temp"))
        if infos.get("temp", "").lstrip("-").isdigit():
            sondes.append((infos.get("type", "?"), int(infos["temp"])))
    if not sondes:
        raise OSError("aucune sonde thermique lisible")
    return [x for s in sondes for x in s], " / ".join(f"{t / 1000:.1f} °C ({nom})" for nom, t in sondes[:3])


def lire_alimentation(ctx):
    dossier = _chemin(ctx, "/sys/class/power_supply")
    valeurs, morceaux = [], []
    for nom in sorted(os.listdir(dossier)):
        infos = _champs(os.path.join(dossier, nom), ("type", "status", "capacity", "online", "energy_now",
                                                     "charge_now", "voltage_now", "current_now", "power_now"))
        if not infos:
            continue
        valeurs += [nom] + list(infos.values())
        if infos.get("type") == "Battery" and "capacity" in infos:
            morceaux.append(f"batterie {infos['capacity']} % ({infos.get('status', '?')})")
        elif infos.get("type") == "Mains":
            morceaux.append("secteur " + ("branché" if infos.get("online") == "1" else "débranché"))
    if not valeurs:
        raise OSError("aucune batterie ni alimentation déclarée")
    return valeurs, ", ".join(morceaux) or f"{len(valeurs)} valeurs d'alimentation"


def lire_usb_linux(ctx):
    valeurs, nombre = [], 0
    for dossier in sorted(glob.glob(_chemin(ctx, "/sys/bus/usb/devices/*"))):
        infos = _champs(dossier, ("idVendor", "idProduct", "manufacturer", "product", "busnum", "devnum", "speed"))
        if "idVendor" in infos:
            nombre += 1
            valeurs += [os.path.basename(dossier)] + list(infos.values())
    if not nombre:
        raise OSError("aucun périphérique USB visible")
    return valeurs, f"{nombre} périphériques USB"


def lire_materiel_linux(ctx):
    infos = []
    dmi = _champs(_chemin(ctx, "/sys/class/dmi/id"), ("sys_vendor", "product_name", "board_name",
                                                      "bios_vendor", "bios_version"))
    for cle, nom in (("sys_vendor", "PC"), ("product_name", "Modèle"), ("board_name", "Carte mère"),
                     ("bios_vendor", "BIOS"), ("bios_version", "Version BIOS")):
        if cle in dmi:
            infos.append((nom, dmi[cle]))
    frequences = []
    try:
        texte = _lire(ctx, "/proc/cpuinfo")
    except OSError:
        texte = ""
    modele = re.search(r"^(?:model name|Hardware|Processor|cpu model)\s*:\s*(.+)$", texte, re.M)
    if modele:
        infos.insert(0, ("CPU", modele.group(1).strip()))
    frequences = re.findall(r"^cpu MHz\s*:\s*([\d.]+)", texte, re.M)
    if not infos and not frequences:
        raise OSError("aucune information matérielle")
    return [f"{k}={v}" for k, v in infos] + frequences, " ; ".join(f"{k}: {v}" for k, v in infos)[:300] or (
        f"{len(frequences)} fréquences de cœurs")


CAT_CPU = "Processeur & Système"
CAT_MEM = "Processus & Mémoire"
CAT_HOR = "Horloges"
CAT_AFF = "Fenêtres & Affichage"
CAT_PER = "Clavier, Souris & Périphériques"
CAT_FIC = "Fichiers & Environnement"
CAT_RES = "Réseau & Matériel"
CATEGORIES = [CAT_CPU, CAT_MEM, CAT_HOR, CAT_AFF, CAT_PER, CAT_FIC, CAT_RES]

SOURCES = [
    ("cpu_temp", CAT_CPU, "Température du CPU", lire_cpu_temp),
    ("interruptions", CAT_CPU, "Interruptions matérielles", lire_interruptions),
    ("uptime", CAT_CPU, "Uptime Windows", lire_uptime),
    ("evenements", CAT_CPU, "Observateur d'événements", lire_evenements),
    ("jitter", CAT_CPU, "CPU Jitter", lire_jitter),
    ("systeme", CAT_CPU, "Disque/RAM/Batterie", lire_systeme),
    ("processus_threads", CAT_MEM, "Processus et threads actifs", lire_processus_threads),
    ("fautes_page", CAT_MEM, "Fautes de page (RAM)", lire_fautes_page),
    ("session_adresses", CAT_MEM, "ID de session + adresses Python", lire_session_adresses),
    ("collisions_threads", CAT_MEM, "Collisions de threads Python", lire_collisions_threads),
    ("pile_gc", CAT_MEM, "Pile d'appels + ramasse-miettes", lire_pile_gc),
    ("hpet", CAT_HOR, "Compteur haute fréquence (HPET)", lire_hpet),
    ("drift", CAT_HOR, "Dérive des horloges (Clock Drift)", lire_drift),
    ("fenetres", CAT_AFF, "Position/taille des fenêtres", lire_fenetres),
    ("couleurs_fond", CAT_AFF, "Couleurs système + fond d'écran", lire_couleurs_fond),
    ("pixel_curseur", CAT_AFF, "Pixels sous le curseur (ombre/transparence)", lire_pixel_curseur),
    ("pixels", CAT_AFF, "Pixels écran", lire_pixels),
    ("luminosite", CAT_AFF, "Luminosité", lire_luminosite),
    ("souris", CAT_PER, "Souris (historique 5 s)", lire_souris),
    ("clavier", CAT_PER, "Clavier (Verr Maj/Num, inactivité)", lire_clavier),
    ("precision_molette", CAT_PER, "Précision curseur + molette", lire_precision_molette),
    ("usb", CAT_PER, "Périphériques USB", lire_usb),
    ("bt_batterie", CAT_PER, "Batterie Bluetooth (souris/casque)", lire_bt_batterie),
    ("micro", CAT_PER, "Bruit électrique du micro", lire_micro),
    ("audio", CAT_PER, "Audio Windows", lire_audio),
    ("presse_papier", CAT_FIC, "Presse-papier (métadonnées seules)", lire_presse_papier),
    ("temp_fichiers", CAT_FIC, "Fichiers du dossier Temp", lire_temp_fichiers),
    ("env_bruit", CAT_FIC, "Variables d'environnement", lire_env_bruit),
    ("disque_latence", CAT_FIC, "Latence d'écriture du disque", lire_disque_latence),
    ("reseau", CAT_RES, "Réseau/Wi-Fi", lire_reseau),
    ("nic_meteo", CAT_RES, "Micro-météo carte réseau", lire_nic_meteo),
    ("ip_arp", CAT_RES, "IP locale + table ARP", lire_ip_arp),
    ("materiel", CAT_RES, "Marques et modèles du matériel", lire_materiel),
]
_PAR_CLE = {s[0]: s for s in SOURCES}
SOURCES_COMMUNES = [_PAR_CLE[c] for c in ("jitter", "collisions_threads", "pile_gc", "drift",
                                         "temp_fichiers", "env_bruit", "disque_latence")]
SOURCES_LINUX = [
    ("proc_stat", CAT_CPU, "Interruptions et contextes (/proc/stat)", lire_proc_stat),
    ("proc_interrupts", CAT_CPU, "Interruptions par ligne (/proc/interrupts)", lire_proc_interrupts),
    ("loadavg", CAT_CPU, "Charge moyenne (/proc/loadavg)", lire_loadavg),
    ("uptime_linux", CAT_CPU, "Temps allumé (/proc/uptime)", lire_uptime_linux),
    ("schedstat", CAT_CPU, "Ordonnanceur (/proc/schedstat)", lire_schedstat),
    ("pression", CAT_CPU, "Pression CPU/RAM/disque (/proc/pressure)", lire_pression),
    ("thermique", CAT_CPU, "Température (/sys/class/thermal)", lire_thermique),
    ("entropie_noyau", CAT_CPU, "Entropie du noyau (entropy_avail)", lire_entropie_noyau),
    ("meminfo", CAT_MEM, "Mémoire (/proc/meminfo)", lire_meminfo),
    ("vmstat", CAT_MEM, "Fautes de page (/proc/vmstat)", lire_vmstat),
    _PAR_CLE["souris"],
    ("usb_linux", CAT_PER, "Périphériques USB (/sys/bus/usb)", lire_usb_linux),
    ("alimentation", CAT_PER, "Batterie et secteur (/sys/class/power_supply)", lire_alimentation),
    ("diskstats", CAT_FIC, "Activité des disques (/proc/diskstats)", lire_diskstats),
    ("net_dev", CAT_RES, "Octets, pertes et erreurs réseau (/proc/net/dev)", lire_net_dev),
    ("arp_linux", CAT_RES, "IP locale + table ARP (/proc/net/arp)", lire_arp_linux),
    ("materiel_linux", CAT_RES, "Matériel (/sys/class/dmi/id, /proc/cpuinfo)", lire_materiel_linux),
]
SOURCES_PS = {"cpu_temp", "interruptions", "fautes_page", "luminosite", "usb", "bt_batterie", "materiel"}
PROFILS = {
    "windows": (["souris", "clavier", "pixels", "pixel_curseur", "jitter", "hpet", "drift", "reseau", "nic_meteo",
                 "interruptions", "fautes_page", "processus_threads", "collisions_threads", "pile_gc",
                 "session_adresses", "disque_latence", "fenetres", "systeme", "uptime"],
                ["jitter", "hpet", "uptime", "processus_threads", "session_adresses", "systeme", "fenetres",
                 "souris", "clavier"]),
    "linux": ([s[0] for s in SOURCES_COMMUNES + SOURCES_LINUX],
              ["jitter", "proc_stat", "meminfo", "vmstat", "uptime_linux", "loadavg", "schedstat", "net_dev",
               "diskstats", "entropie_noyau"]),
    "autre": ([s[0] for s in SOURCES_COMMUNES], ["jitter", "env_bruit"]),
}


def famille(plateforme=None):
    p = plateforme or sys.platform
    return "windows" if p == "win32" else "linux" if p.startswith("linux") else "autre"


def sources_du_systeme(plateforme=None):
    liste = {"windows": SOURCES, "linux": SOURCES_COMMUNES + SOURCES_LINUX,
             "autre": SOURCES_COMMUNES}[famille(plateforme)]
    return sorted(liste, key=lambda s: CATEGORIES.index(s[1]))


def profil_recommande(plateforme=None):
    return list(PROFILS[famille(plateforme)][0])


def profil_rapide(plateforme=None):
    return list(PROFILS[famille(plateforme)][1])


def executer_source(source, ctx):
    t0 = time.perf_counter()
    try:
        valeurs, resume = source[3](ctx)
        return "ok", valeurs, resume, (time.perf_counter() - t0) * 1000
    except Exception as e:
        return "echec", [], f"{type(e).__name__}: {e}"[:160], (time.perf_counter() - t0) * 1000


def construire_graine(horloges, resultats):
    pool = bytearray()
    for v in horloges:
        pool += vers_ascii(v) + b";"
    for cle, (statut, valeurs, _resume, duree) in resultats.items():
        pool += vers_ascii(cle) + b"="
        pool += donnees_ascii(valeurs) if statut == "ok" else b"ECHEC"
        pool += b"@" + vers_ascii(int(duree * 1e6)) + b";"
    return bytes(pool)


def horloges_de_base():
    return [time.perf_counter_ns(), time.time_ns(), time.process_time_ns(), id(object())]


ALPHABETS = {
    "chiffres": "0123456789",
    "lettres": "ABCDEFGHJKLMNPQRSTUVWXYZ",
    "alnum": "23456789ABCDEFGHJKLMNPQRSTUVWXYZ",
}
TOURS_CHAUFFE = 1500


def recolter(cles=None, ctx=None, rappel=None):
    ctx = ctx or Contexte()
    cles = profil_recommande() if cles is None else cles
    selection = sorted((s for s in sources_du_systeme() if s[0] in cles), key=lambda s: s[0] in SOURCES_PS)
    if ctx.ps is None:
        ctx.ps = PowerShellCache()
        if any(s[0] in SOURCES_PS for s in selection):
            ctx.ps.demarrer()
    horloges = horloges_de_base()
    resultats = {}
    for s in selection:
        if rappel:
            rappel("debut", s[0], None)
        resultats[s[0]] = executer_source(s, ctx)
        if rappel:
            rappel("fin", s[0], resultats[s[0]])
    return construire_graine(horloges + horloges_de_base(), resultats), resultats


class Generateur:

    def __init__(self):
        self._verrou = threading.Lock()
        self._moulin = None

    def ensemencer(self, graine=b""):
        pool = (b"URANDOM=" + os.urandom(32).hex().encode("ascii") + b";"
                + donnees_ascii(horloges_de_base()) + b";" + graine)
        with self._verrou:
            if self._moulin is None:
                self._moulin = MoulinMathematique(pool)
            else:
                self._moulin.absorber(pool)
            for _ in range(TOURS_CHAUFFE):
                self._moulin.tour()

    def codes(self, motif, n, alphabet="alnum"):
        symboles, nb_x = _verifier(motif, n, alphabet)
        if self._moulin is None:
            self.ensemencer(recolter(profil_rapide())[0])
        modele = motif.replace("{", "{{").replace("}", "}}").replace("X", "{}")
        with self._verrou:
            m = self._moulin
            m.absorber(os.urandom(16).hex().encode("ascii") + vers_ascii(time.perf_counter_ns()))
            if 2 * n > len(symboles) ** nb_x:
                return [modele.format(*c) for c in _tirage_dense(m, symboles, nb_x, n)]
            vus, sortie = set(), []
            while len(sortie) < n:
                flux = m.symboles(symboles, (n - len(sortie)) * nb_x)
                for i in range(0, len(flux), nb_x):
                    c = modele.format(*flux[i:i + nb_x])
                    if c not in vus:
                        vus.add(c)
                        sortie.append(c)
            return sortie


def _verifier(motif, n, alphabet):
    if not isinstance(motif, str):
        raise TypeError('Le motif doit être un texte, par exemple "EKL-XXXX".')
    if alphabet not in ALPHABETS:
        raise ValueError('Alphabet inconnu : choisis "chiffres", "lettres" ou "alnum".')
    nb_x = motif.count("X")
    if nb_x == 0:
        raise ValueError("Motif sans X : ajoute au moins un X.")
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("Le nombre de codes doit être un entier, par exemple 50.")
    if n < 1:
        raise ValueError("Le nombre de codes doit être au moins 1.")
    symboles = ALPHABETS[alphabet]
    if n > len(symboles) ** nb_x:
        raise ValueError("Motif trop court pour autant de codes : ajoute des X.")
    return symboles, nb_x


def _tirage_dense(moulin, symboles, nb_x, n):
    total, base, permutes = len(symboles) ** nb_x, len(symboles), {}
    for i in range(n):
        j = i + moulin.entier_sous(total - i)
        permutes[i], permutes[j] = permutes.get(j, j), permutes.get(i, i)
        x, chiffres = permutes[i], []
        for _ in range(nb_x):
            x, r = divmod(x, base)
            chiffres.append(symboles[r])
        yield chiffres


_GENERATEUR = Generateur()


def code(motif, alphabet="alnum"):
    """Renvoie un code : chaque X du motif devient un caractère aléatoire.

    code("EKL-XXXX") -> "EKL-7K3P". alphabet : "chiffres", "lettres" ou "alnum" (défaut).
    """
    return _GENERATEUR.codes(motif, 1, alphabet)[0]


def codes(motif, n, alphabet="alnum"):
    """Renvoie une liste de n codes tous différents construits sur le motif.

    codes("EKL-XXXX", 50) -> 50 codes uniques. alphabet : "chiffres", "lettres" ou "alnum" (défaut).
    """
    return _GENERATEUR.codes(motif, n, alphabet)


def ensemencer(graine):
    _GENERATEUR.ensemencer(graine)


def effets_forces(sans_effets=False):
    valeur = os.environ.get("CHAOSDIGITS_EFFECTS", "").strip().lower()
    return "aucun" if sans_effets or valeur in ("off", "0", "non", "no", "none", "aucun", "false") else None


def diagnostic():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    ctx = Contexte(ps=PowerShellCache())
    ctx.ps.demarrer()
    sources = sources_du_systeme()
    systeme = {"windows": "Windows", "linux": "Linux", "autre": sys.platform}[famille()]
    resultats, t0 = {}, time.perf_counter()
    print(f"ChaosDigits — diagnostic des {len(sources)} sources ({systeme})\n")
    for cat in CATEGORIES:
        liste = [s for s in sources if s[1] == cat]
        if not liste:
            continue
        print(f"[{cat}]")
        for s in liste:
            res = executer_source(s, ctx)
            resultats[s[0]] = res
            marque = "OK    " if res[0] == "ok" else "ÉCHEC "
            print(f"  {marque} {s[2]:<50} {res[3]:7.0f} ms  {res[2][:90]}", flush=True)
    ok = sum(1 for r in resultats.values() if r[0] == "ok")
    graine = construire_graine(horloges_de_base(), resultats)
    ensemencer(graine)
    print(f"\nBilan : {ok} OK / {len(resultats) - ok} échec(s) sur {len(resultats)} sources "
          f"en {time.perf_counter() - t0:.1f} s (os.urandom est toujours ajouté)")
    print(f"Graine ASCII : {len(graine)} octets, tous < 128 : {all(b < 128 for b in graine)}")
    print(f"Exemples : {', '.join(codes('EKL-XXXX', 3))} ; {code('X' * 32, 'chiffres')}")


PAGE_WEB = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><title>ChaosDigits</title>
<style>
/*THEME*/
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;background:var(--fond);color:var(--texte);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Ubuntu,sans-serif}
.mono,input.mono{font-family:ui-monospace,"Cascadia Mono",Consolas,"DejaVu Sans Mono",monospace}
#aquarium{position:fixed;inset:0;width:100%;height:100%;display:block;z-index:0}
main{position:relative;z-index:1;max-width:780px;margin:0 auto;padding:30px 16px 48px}
h1{font:700 30px/1.1 ui-monospace,"Cascadia Mono",Consolas,"DejaVu Sans Mono",monospace;margin:0 0 4px;letter-spacing:.5px}
h1 b{color:var(--primaire)}
.sous{color:var(--texte-doux);margin:0 0 18px}
.carte{background:var(--carte);border:1px solid var(--bordure);border-radius:14px;padding:16px;margin-bottom:14px}
.presets{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin-bottom:14px}
button{font:inherit;color:inherit;cursor:pointer}
.preset{background:var(--carte);border:1px solid var(--bordure);border-radius:12px;padding:14px 6px;font-weight:600;transition:transform .12s,border-color .12s,background .12s}
.preset:hover{transform:translateY(-2px);border-color:var(--primaire)}
.preset.actif{background:#0E2633;border-color:var(--primaire);color:var(--primaire-survol)}
.ligne{display:grid;grid-template-columns:110px 1fr;align-items:center;gap:10px;margin:8px 0}
.ligne>span{color:var(--texte-doux)}
input,select{background:var(--champ);border:1px solid var(--bordure);color:var(--texte);border-radius:9px;padding:9px 11px;font:inherit;min-width:0}
input:focus-visible,select:focus-visible,button:focus-visible{outline:2px solid var(--primaire);outline-offset:2px}
.motif{display:flex;gap:12px;align-items:center}
.motif input{flex:1;font-size:17px}
.apercu{min-width:190px;color:var(--texte-doux)}
.apercu.erreur{color:var(--erreur)}
.segments{display:inline-flex;border:1px solid var(--bordure);border-radius:9px;overflow:hidden;width:max-content}
.segments button{background:var(--champ);border:0;padding:8px 14px;transition:background .12s}
.segments button+button{border-left:1px solid var(--bordure)}
.segments button:hover{background:#16213A}
.segments button.actif{background:var(--secondaire);color:#fff}
.nombre{display:flex;gap:12px;align-items:center}
.nombre input[type=number]{width:90px;text-align:center}
.nombre input[type=range]{flex:1;accent-color:var(--primaire);padding:0;border:0;background:none}
#generer{position:relative;display:block;width:100%;height:62px;border:0;border-radius:12px;margin:4px 0 14px;background:var(--primaire);color:var(--sur-primaire);font-weight:800;font-size:21px;letter-spacing:.3px;transition:background .12s}
#generer::after{content:"";position:absolute;inset:-1px;border-radius:13px;border:2px solid var(--primaire);opacity:0;pointer-events:none;animation:pouls 2.6s ease-out infinite;will-change:transform,opacity}
#generer:hover{background:var(--primaire-survol)}
#generer:hover::after{animation-play-state:paused;opacity:0}
@keyframes pouls{0%{transform:scale(1,1);opacity:.55}70%,100%{transform:scale(1.02,1.16);opacity:0}}
.resultats-tete{display:flex;gap:8px;align-items:center;margin-bottom:10px;flex-wrap:wrap}
.resultats-tete .info{flex:1;color:var(--texte-doux);min-width:160px}
.bouton{background:var(--champ);border:1px solid var(--bordure);border-radius:9px;padding:8px 13px;transition:border-color .12s,color .12s}
.bouton:hover{border-color:var(--primaire);color:var(--primaire-survol)}
#codes{list-style:none;margin:0;padding:0;max-height:46vh;overflow:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:6px}
#codes button{width:100%;text-align:left;background:var(--champ);border:1px solid var(--bordure);border-radius:8px;padding:7px 10px;font-size:15px;transition:border-color .1s,color .1s}
#codes button:hover{border-color:var(--primaire)}
#codes button.copie{border-color:var(--succes);color:var(--succes)}
#codes li.cascade{animation:entree 90ms ease-out both}
@keyframes entree{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}
.vide{color:var(--texte-doux);padding:8px 2px}
#details{overflow:hidden;max-height:0;transition:max-height .15s ease-out;padding:0 16px;margin-top:-6px}
#details.ouvert{padding:6px 16px 16px}
#details:not(.ouvert){border-color:transparent;background:none}
#details h3{font-size:14px;margin:14px 0 6px;color:var(--texte-doux);font-weight:600}
#sources{width:100%;border-collapse:collapse;font-size:13px}
#sources td{padding:3px 6px;border-top:1px solid var(--bordure);vertical-align:top}
#sources td.ok{color:var(--succes);white-space:nowrap}#sources td.echec{color:var(--erreur);white-space:nowrap}
#sources td.cat{color:var(--secondaire);font-weight:600;padding-top:9px}
.note{color:var(--texte-doux);font-size:13px}
.toast{position:fixed;left:50%;bottom:22px;transform:translate(-50%,calc(100% + 40px));background:var(--carte);border:1px solid var(--succes);color:var(--succes);padding:9px 18px;border-radius:10px;z-index:5;transition:transform .15s ease-out;pointer-events:none}
.toast.visible{transform:translate(-50%,0)}
.toast.erreur{border-color:var(--erreur);color:var(--erreur)}
body.sans-effets *,body.sans-effets *::before,body.sans-effets *::after{animation:none!important;transition:none!important}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
@media (max-width:640px){.presets{grid-template-columns:repeat(2,1fr)}.ligne{grid-template-columns:1fr}.motif{flex-wrap:wrap}}
</style></head>
<body>
<canvas id="aquarium" aria-hidden="true"></canvas>
<main>
<h1>Chaos<b>Digits</b></h1>
<p class="sous">Des codes uniques, vraiment aléatoires. Tout reste sur cet ordinateur.</p>
<div class="presets" id="presets"></div>
<section class="carte">
<label class="ligne"><span>Motif</span><span class="motif"><input id="motif" class="mono" spellcheck="false" autocomplete="off"><span id="apercu" class="apercu mono"></span></span></label>
<div class="ligne"><span>Caractères</span><div class="segments" id="types"></div></div>
<label class="ligne"><span>Combien</span><span class="nombre"><input id="nombre" type="number" min="1" value="10"><input id="curseur" type="range" min="1" value="10" aria-label="Combien"></span></label>
</section>
<button id="generer">Générer</button>
<section class="carte">
<div class="resultats-tete"><span class="info" id="info">Clique sur Générer.</span>
<button class="bouton" id="tout">Tout copier</button><button class="bouton" id="enregistrer">Enregistrer .txt</button><button class="bouton" id="btn-details" aria-expanded="false">Détails ▸</button></div>
<ul id="codes"></ul>
</section>
<section class="carte" id="details" aria-hidden="true">
<h3>Effets</h3>
<div class="segments" id="effets"></div>
<p class="note" id="note-effets"></p>
<h3>Sources de hasard</h3>
<p class="note" id="bilan">Récolte en cours…</p>
<table id="sources"></table>
</section>
</main>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script>
"use strict";
const C = /*CONFIG*/null;
const $ = s => document.querySelector(s);
const TYPES = [["Chiffres", "chiffres"], ["Lettres", "lettres"], ["Lettres + chiffres", "alnum"]];
const NOMS_EFFETS = [["Complets", "complets"], ["Légers", "legers"], ["Aucun", "aucun"]];
let alphabet = "alnum", liste = [], minuteurApercu = 0, minuteurToast = 0, numeroApercu = 0;

function segments(conteneur, options, rappel) {
  conteneur.textContent = "";
  for (const [nom, valeur] of options) {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = nom; b.dataset.valeur = valeur;
    b.addEventListener("click", () => rappel(valeur));
    conteneur.appendChild(b);
  }
}
function activer(conteneur, valeur) {
  for (const b of conteneur.children) b.classList.toggle("actif", b.dataset.valeur === valeur);
}
function toast(texte, erreur) {
  const t = $("#toast");
  t.textContent = texte; t.classList.toggle("erreur", !!erreur); t.classList.add("visible");
  clearTimeout(minuteurToast);
  minuteurToast = setTimeout(() => t.classList.remove("visible"), erreur ? 3500 : 1500);
}
async function demander(n) {
  const r = await fetch("/api/codes", {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({motif: $("#motif").value, n: n, alphabet: alphabet})});
  const d = await r.json();
  if (!r.ok) throw new Error(d.erreur || "Erreur inconnue.");
  return d.codes;
}
function reglageChange() {
  const motif = $("#motif").value;
  for (const [i, b] of [...$("#presets").children].entries())
    b.classList.toggle("actif", C.presets[i][1] === motif && C.presets[i][2] === alphabet);
  activer($("#types"), alphabet);
  clearTimeout(minuteurApercu);
  minuteurApercu = setTimeout(async () => {
    const numero = ++numeroApercu, a = $("#apercu");
    try { const c = await demander(1); if (numero === numeroApercu) { a.textContent = "→ " + c[0]; a.classList.remove("erreur"); } }
    catch (e) { if (numero === numeroApercu) { a.textContent = e.message; a.classList.add("erreur"); } }
  }, 120);
}
function lireNombre() {
  const v = $("#nombre").value.trim();
  return /^\d+$/.test(v) && +v >= 1 && +v <= C.max ? +v : null;
}
async function copier(texte) {
  try { await navigator.clipboard.writeText(texte); return; } catch (e) { }
  const zone = document.createElement("textarea");
  zone.value = texte; zone.style.position = "fixed"; zone.style.opacity = "0";
  document.body.appendChild(zone); zone.select(); document.execCommand("copy"); zone.remove();
}
function afficher(codes) {
  const ul = $("#codes"), morceau = document.createDocumentFragment();
  const cascade = Aquarium.mode() !== "aucun";
  ul.textContent = "";
  codes.forEach((c, i) => {
    const li = document.createElement("li"), b = document.createElement("button");
    b.type = "button"; b.className = "mono"; b.textContent = c;
    if (cascade && i < 40) { li.className = "cascade"; li.style.animationDelay = Math.min(i, 15) * 3 + "ms"; }
    li.appendChild(b); morceau.appendChild(li);
  });
  ul.appendChild(morceau);
}
async function generer() {
  const n = lireNombre();
  if (n === null) { toast("Combien de codes : écris un nombre entre 1 et " + C.max + ".", true); return; }
  try { liste = await demander(n); } catch (e) { toast(e.message, true); return; }
  afficher(liste);
  $("#info").textContent = n + (n > 1 ? " codes prêts" : " code prêt") + ". Clique sur un code pour le copier.";
  if ($("#details").classList.contains("ouvert")) setTimeout(chargerEtat, 400);
}
function enregistrer() {
  if (!liste.length) { toast("Rien à enregistrer : clique d'abord sur Générer.", true); return; }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([liste.join("\n") + "\n"], {type: "text/plain"}));
  a.download = "codes.txt"; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  toast("Enregistré : codes.txt");
}
async function chargerEtat() {
  try {
    const d = await (await fetch("/api/etat")).json();
    if (!d.pret) { setTimeout(chargerEtat, 500); return; }
    $("#bilan").textContent = d.systeme + " : " + d.ok + " OK / " + (d.total - d.ok) + " échec(s) sur " + d.total +
      " sources, graine de " + d.octets + " octets ASCII + os.urandom.";
    const t = $("#sources"); t.textContent = ""; let cat = "";
    for (const [libelle, categorie, statut, resume] of d.sources) {
      if (categorie !== cat) { cat = categorie; const r = t.insertRow(), c = r.insertCell(); c.colSpan = 3; c.className = "cat"; c.textContent = cat; }
      const r = t.insertRow(), a = r.insertCell(), b = r.insertCell(), c = r.insertCell();
      a.textContent = libelle; b.textContent = statut === "ok" ? "OK" : "Échec"; b.className = statut; c.textContent = resume; c.className = "note";
    }
    if ($("#details").classList.contains("ouvert")) $("#details").style.maxHeight = $("#details").scrollHeight + "px";
  } catch (e) { $("#bilan").textContent = "Serveur arrêté : relance python chaosdigits.py --web."; }
}
function basculerDetails() {
  const d = $("#details"), ouvrir = !d.classList.contains("ouvert");
  d.classList.toggle("ouvert", ouvrir);
  d.style.maxHeight = ouvrir ? d.scrollHeight + "px" : "0";
  d.setAttribute("aria-hidden", String(!ouvrir));
  $("#btn-details").textContent = ouvrir ? "Détails ▾" : "Détails ▸";
  $("#btn-details").setAttribute("aria-expanded", String(ouvrir));
  if (ouvrir) chargerEtat();
}

const Aquarium = (() => {
  const toile = $("#aquarium"), g = toile.getContext("2d", {alpha: false}), T = C.theme;
  const POLICE = '14px ui-monospace,"Cascadia Mono",Consolas,"DejaVu Sans Mono",monospace', HC = 17;
  let cw = 8, k = 2, cols = 0, rows = 0, mode = "aucun", poissons = [], bulles = [], avant = new Map();
  let temps = 0, dernier = 0, actif = false, lents = 0, ident = 0;

  function fondCase(c, r) {
    if (c % 16 === 0 && r % 8 === 0) return ["+", T.grille_forte, T.fond];
    if (c % 4 === 0 && r % 2 === 0) return ["·", T.grille, T.fond];
    return ["", "", T.fond];
  }
  function peindre(c, r, glyphe, avantPlan, fond) {
    g.fillStyle = fond; g.fillRect(c * cw, r * HC, cw, HC);
    if (glyphe) { g.fillStyle = avantPlan; g.fillText(glyphe, c * cw + cw / 2, r * HC + HC / 2 + 1); }
  }
  function mesurer() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2), W = innerWidth, H = innerHeight;
    toile.width = Math.round(W * dpr); toile.height = Math.round(H * dpr);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.font = POLICE; cw = Math.max(6, Math.ceil(g.measureText("M").width)); k = HC / cw;
    g.textAlign = "center"; g.textBaseline = "middle";
    cols = Math.ceil(W / cw); rows = Math.ceil(H / HC);
    g.fillStyle = T.fond; g.fillRect(0, 0, W, H);
    for (let r = 0; r < rows; r += 2) for (let c = 0; c < cols; c += 4) peindre(c, r, ...fondCase(c, r));
    avant = new Map();
    for (const f of poissons) { f.x = Math.min(Math.max(f.x, 2), cols - 2); f.y = Math.min(Math.max(f.y, 2 * k), (rows - 2) * k); }
  }
  function nouveauPoisson(i) {
    const L = 13 + Math.random() * 7, a = (Math.random() < .5 ? 0 : Math.PI) + (Math.random() - .5) * .5;
    const x = 4 + Math.random() * Math.max(1, cols - 8), y = (2 + Math.random() * Math.max(1, rows - 4)) * k;
    const f = {x, y, a, av: 0, v: 2.2 + Math.random() * 2, L, T: 1.5 + Math.random() * 0.9,
      phi: Math.random() * 6.3, couleur: i % 2 ? "orange" : "bleu", virage: null, trace: []};
    for (let s = .5; s <= L + 2; s += .5) f.trace.push([x - Math.cos(a) * s, y - Math.sin(a) * s]);
    return f;
  }
  function largeur(u) {
    if (u < .2) return .35 + u * 3.2;
    if (u < .5) return 1;
    if (u < .78) return 1 - (u - .5) * 2.9;
    return .2 + (u - .78) * 6;
  }
  function diriger(f, dt) {
    const H = rows * k, haut = 2 * k, bas = H - 2 * k;
    if (!f.virage) {
      const gauche = f.x < 3 && Math.cos(f.a) < 0, droite = f.x > cols - 3 && Math.cos(f.a) > 0;
      if (gauche || droite || Math.random() < dt * .035) {
        const signe = (Math.cos(f.a) < 0) === (f.y > H / 2) ? 1 : -1;
        f.virage = {reste: Math.PI, signe};
      }
    }
    if (f.virage) {
      const pas = Math.min(f.virage.reste, 2.4 * dt);
      f.a += pas * f.virage.signe; f.virage.reste -= pas;
      if (f.virage.reste <= 1e-3) f.virage = null;
    } else {
      f.av = Math.max(-.8, Math.min(.8, (f.av + (Math.random() - .5) * 3 * dt) * Math.pow(.3, dt)));
      f.a += f.av * dt - Math.sin(2 * f.a) * .25 * dt;
    }
    const sens = Math.cos(f.a) >= 0 ? 1 : -1;
    if (f.y < haut && Math.sin(f.a) < 0) f.a += sens * 1.6 * dt;
    if (f.y > bas && Math.sin(f.a) > 0) f.a -= sens * 1.6 * dt;
    f.a = Math.atan2(Math.sin(f.a), Math.cos(f.a));
    const v = f.v * (.85 + .15 * Math.sin(temps * 1.3 + f.phi));
    f.x += Math.cos(f.a) * v * dt; f.y += Math.sin(f.a) * v * dt;
    const t0 = f.trace[0];
    if (Math.hypot(f.x - t0[0], f.y - t0[1]) >= .5) {
      f.trace.unshift([f.x, f.y]);
      if (f.trace.length > f.L * 2 + 4) f.trace.pop();
    }
  }
  function poser(cases, f) {
    const pts = [[f.x, f.y], ...f.trace];
    let seg = 0, d0 = 0, oeil = null;
    for (let s = 0; s <= f.L; s += .7) {
      while (seg < pts.length - 2 && d0 + Math.hypot(pts[seg + 1][0] - pts[seg][0], pts[seg + 1][1] - pts[seg][1]) < s) {
        d0 += Math.hypot(pts[seg + 1][0] - pts[seg][0], pts[seg + 1][1] - pts[seg][1]); seg++;
      }
      const A = pts[seg], B = pts[seg + 1], l = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1e-6, q = Math.min(1, (s - d0) / l);
      const nx = (B[1] - A[1]) / l, ny = -(B[0] - A[0]) / l, u = s / f.L;
      const ond = Math.sin(f.phi + temps * 7 - s * .8) * .72 * u;
      const cx = A[0] + (B[0] - A[0]) * q + nx * ond, cy = A[1] + (B[1] - A[1]) * q + ny * ond;
      const w = largeur(u) * f.T, m = Math.max(1, Math.floor(w / .35)), base = 3 - u * 1.2;
      for (let i = 0; i <= m; i++) {
        const o = -w + i * 2 * w / m;
        const c = Math.floor(cx + nx * o), r = Math.floor((cy + ny * o) / k);
        if (c < 0 || r < 0 || c >= cols || r >= rows) continue;
        const niveau = Math.max(0, Math.min(3, Math.round(base - Math.abs(o) * 2 / (w + .01))));
        const cle = r * cols + c, ancien = cases.get(cle);
        if (!ancien || ancien[0] < niveau) cases.set(cle, [niveau, f.couleur]);
      }
      if (oeil === null && u >= .12) {
        const cote = ny < 0 ? 1 : -1;
        oeil = [Math.floor(cx + nx * w * .45 * cote), Math.floor((cy + ny * w * .45 * cote) / k)];
      }
    }
    if (oeil && oeil[0] >= 0 && oeil[1] >= 0 && oeil[0] < cols && oeil[1] < rows) cases.set(oeil[1] * cols + oeil[0], [4, f.couleur]);
  }
  function rendu(dt) {
    temps += dt;
    const cases = new Map(), etats = new Map(), H = rows * k;
    for (const f of poissons) diriger(f, dt);
    if (mode === "complets") {
      for (const f of poissons) if (Math.random() < dt * .3) bulles.push({x: f.x, y: f.y, v: 1.4 + Math.random() * 1.4, age: 0, ph: Math.random() * 6});
      if (Math.random() < dt * .7) bulles.push({x: Math.random() * cols, y: H - .5, v: 1.4 + Math.random() * 1.4, age: 0, ph: Math.random() * 6});
      bulles = bulles.filter(b => {
        b.age += dt; b.y -= b.v * k * dt; b.x += Math.sin(b.age * 3 + b.ph) * .6 * dt;
        const c = Math.floor(b.x), r = Math.floor(b.y / k);
        if (r < 0) return false;
        if (c >= 0 && c < cols && r < rows) {
          const gl = b.age < 1.2 ? "·" : b.age < 2.6 ? "°" : "o";
          etats.set(r * cols + c, [gl, gl === "·" ? T.bulle_douce : T.bulle, T.fond]);
        }
        return true;
      });
    }
    for (const f of poissons) poser(cases, f);
    for (const [cle, [niveau, couleur]] of cases) {
      const [fonds, devants] = C.poissons[couleur], c = cle % cols, r = (cle - c) / cols;
      const gl = niveau === 4 ? "o" : C.glyphes[(c * 7 + r * 13) % C.glyphes.length];
      etats.set(cle, [gl, devants[niveau], fonds[niveau]]);
    }
    for (const [cle, e] of etats) {
      const a = avant.get(cle);
      if (!a || a[0] !== e[0] || a[1] !== e[1] || a[2] !== e[2]) { const c = cle % cols; peindre(c, (cle - c) / cols, e[0], e[1], e[2]); }
    }
    for (const cle of avant.keys()) if (!etats.has(cle)) { const c = cle % cols, r = (cle - c) / cols; peindre(c, r, ...fondCase(c, r)); }
    avant = etats;
  }
  function image() {
    if (!actif) return;
    const maintenant = performance.now(), periode = 1000 / (mode === "complets" ? 15 : 8);
    const dt = Math.min(.2, (maintenant - dernier) / 1000);
    dernier = maintenant;
    rendu(dt);
    const cout = performance.now() - maintenant;
    if (cout > 40) {
      if (++lents >= 3 && mode === "complets") { lents = 0; appliquer("legers"); toast("Effets passés en Légers pour rester fluide."); return; }
    } else lents = 0;
    ident = setTimeout(image, Math.max(1, periode - cout));
  }
  function demarrer() {
    if (actif || mode === "aucun" || document.hidden || !document.hasFocus()) return;
    actif = true; dernier = performance.now(); ident = setTimeout(image, 1000 / (mode === "complets" ? 15 : 8));
  }
  function arreter() { actif = false; clearTimeout(ident); }
  function appliquer(m) {
    arreter(); mode = m;
    document.body.classList.toggle("sans-effets", m === "aucun");
    activer($("#effets"), m);
    const n = m === "complets" ? 8 : m === "legers" ? 4 : 0;
    if (!cols) mesurer();
    poissons = poissons.slice(0, n);
    while (poissons.length < n) poissons.push(nouveauPoisson(poissons.length));
    bulles = []; mesurer();
    if (n) { rendu(0); demarrer(); }
  }
  addEventListener("blur", arreter);
  addEventListener("focus", demarrer);
  document.addEventListener("visibilitychange", () => document.hidden ? arreter() : demarrer());
  let minuteur = 0;
  addEventListener("resize", () => { clearTimeout(minuteur); minuteur = setTimeout(() => { mesurer(); if (mode !== "aucun") rendu(0); }, 120); });
  return {appliquer, mode: () => mode};
})();

segments($("#types"), TYPES, v => { alphabet = v; reglageChange(); });
for (const p of C.presets) {
  const b = document.createElement("button");
  b.type = "button"; b.className = "preset"; b.textContent = p[0];
  b.addEventListener("click", () => { $("#motif").value = p[1]; alphabet = p[2]; reglageChange(); });
  $("#presets").appendChild(b);
}
segments($("#effets"), NOMS_EFFETS, v => { try { localStorage.setItem("chaosdigits.effets", v); } catch (e) { } Aquarium.appliquer(v); });
$("#nombre").max = $("#curseur").max = C.max;
$("#motif").addEventListener("input", reglageChange);
$("#nombre").addEventListener("input", () => { const n = lireNombre(); if (n) $("#curseur").value = n; });
$("#curseur").addEventListener("input", () => { $("#nombre").value = $("#curseur").value; });
for (const id of ["#motif", "#nombre"]) $(id).addEventListener("keydown", e => { if (e.key === "Enter") generer(); });
$("#generer").addEventListener("click", generer);
$("#codes").addEventListener("click", async e => {
  const b = e.target.closest("button"); if (!b) return;
  await copier(b.textContent);
  for (const x of document.querySelectorAll("#codes .copie")) x.classList.remove("copie");
  b.classList.add("copie"); toast("Copié ! " + b.textContent);
});
$("#tout").addEventListener("click", async () => {
  if (!liste.length) { toast("Rien à copier : clique d'abord sur Générer.", true); return; }
  await copier(liste.join("\n")); toast("Copié ! (" + liste.length + " codes)");
});
$("#enregistrer").addEventListener("click", enregistrer);
$("#btn-details").addEventListener("click", basculerDetails);
$("#motif").value = C.presets[1][1]; alphabet = C.presets[1][2];
reglageChange();
let choix = null;
try { choix = localStorage.getItem("chaosdigits.effets"); } catch (e) { }
const reduit = matchMedia("(prefers-reduced-motion: reduce)").matches;
if (C.effets === "aucun") {
  $("#note-effets").textContent = "Désactivés par --no-effects ou CHAOSDIGITS_EFFECTS=off.";
  for (const b of $("#effets").children) b.disabled = true;
}
Aquarium.appliquer(C.effets || (C.effets_valides.includes(choix) ? choix : reduit ? "aucun" : "complets"));
if (reduit && !choix) $("#note-effets").textContent = "Animations réduites : ton système demande moins de mouvement.";
</script>
</body></html>
"""


def page_web(effets=None):
    css = ":root{" + "".join(f"--{k.replace('_', '-')}:{v};" for k, v in THEME.items()) + "}"
    config = {"theme": THEME, "presets": PRESETS, "max": MAX_CODES_INTERFACE, "effets": effets,
              "effets_valides": list(EFFETS), "poissons": POISSONS, "glyphes": GLYPHES_POISSON}
    donnees = json.dumps(config, ensure_ascii=False).replace("</", "<\\/")
    return PAGE_WEB.replace("/*THEME*/", css).replace("/*CONFIG*/null", donnees).encode("utf-8")


HOTES_LOCAUX = ("127.0.0.1", "localhost", "::1")


def _est_ip(hote):
    for famille_ip in (socket.AF_INET, socket.AF_INET6):
        try:
            socket.inet_pton(famille_ip, hote)
            return True
        except (OSError, ValueError):
            pass
    return False


def _hote_local(hote):
    return hote in HOTES_LOCAUX or hote.startswith("127.")


class EtatWeb:

    def __init__(self):
        self.verrou = threading.Lock()
        self.en_cours = False
        self.resume = {"pret": False}

    def recolter(self):
        with self.verrou:
            if self.en_cours:
                return
            self.en_cours = True
        threading.Thread(target=self._travail, daemon=True).start()

    def _travail(self):
        try:
            graine, resultats = recolter()
            ensemencer(graine)
            par_cle = {s[0]: s for s in sources_du_systeme()}
            self.resume = {
                "pret": True,
                "systeme": {"windows": "Windows", "linux": "Linux", "autre": sys.platform}[famille()],
                "ok": sum(1 for r in resultats.values() if r[0] == "ok"),
                "total": len(resultats),
                "octets": len(graine),
                "sources": [[par_cle[c][2], par_cle[c][1], r[0], r[2][:120]]
                            for c, r in sorted(resultats.items(), key=lambda e: CATEGORIES.index(par_cle[e[0]][1]))],
            }
        except Exception:
            self.resume = dict(self.resume, pret=True)
        finally:
            self.en_cours = False


def _gestionnaire(page, etat, local):
    from http.server import BaseHTTPRequestHandler

    class Gestionnaire(BaseHTTPRequestHandler):
        server_version = "ChaosDigits"
        sys_version = ""

        def log_message(self, *_args):
            pass

        def _envoyer(self, statut, corps, type_contenu="application/json; charset=utf-8"):
            if not isinstance(corps, bytes):
                corps = json.dumps(corps, ensure_ascii=False).encode("utf-8")
            self.send_response(statut)
            self.send_header("Content-Type", type_contenu)
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' blob:; "
                             "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(corps)

        def _hote_accepte(self):
            hote = (self.headers.get("Host") or "").strip().lower()
            hote = hote[1:hote.find("]")] if hote.startswith("[") else hote.rsplit(":", 1)[0]
            ok = _hote_local(hote) if local else (hote == "localhost" or _est_ip(hote))
            if not ok:
                self._envoyer(421, {"erreur": "Adresse refusée : ouvre ChaosDigits avec l'adresse affichée."})
            return ok

        def do_GET(self):
            if not self._hote_accepte():
                return
            chemin = self.path.split("?", 1)[0]
            if chemin in ("/", "/index.html"):
                self._envoyer(200, page, "text/html; charset=utf-8")
            elif chemin == "/api/etat":
                self._envoyer(200, etat.resume)
            elif chemin == "/favicon.ico":
                self._envoyer(204, b"", "image/x-icon")
            else:
                self._envoyer(404, {"erreur": "Page introuvable."})

        do_HEAD = do_GET

        def do_POST(self):
            if not self._hote_accepte():
                return
            if self.path.split("?", 1)[0] != "/api/codes":
                return self._envoyer(404, {"erreur": "Page introuvable."})
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self._envoyer(415, {"erreur": "Envoie du JSON (Content-Type: application/json)."})
            try:
                taille = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                taille = -1
            if not 0 < taille <= 4096:
                return self._envoyer(413, {"erreur": "Requête vide ou trop grande."})
            try:
                demande = json.loads(self.rfile.read(taille).decode("utf-8"))
                if not isinstance(demande, dict):
                    raise ValueError
            except ValueError:
                return self._envoyer(400, {"erreur": "JSON invalide."})
            n = demande.get("n", 1)
            if isinstance(n, int) and not isinstance(n, bool) and n > MAX_CODES_INTERFACE:
                return self._envoyer(400, {"erreur": f"Au maximum {MAX_CODES_INTERFACE} codes à la fois ici "
                                                    "(la ligne de commande n'a pas de limite)."})
            try:
                liste = codes(demande.get("motif"), n, demande.get("alphabet", "alnum"))
            except (TypeError, ValueError) as e:
                return self._envoyer(400, {"erreur": str(e)})
            self._envoyer(200, {"codes": liste})
            if n > 1:
                etat.recolter()

    return Gestionnaire


def _ecran_disponible():
    return sys.platform in ("win32", "darwin") or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def servir_web(hote="127.0.0.1", port=None, navigateur=True, effets=None, sortie=None):
    import socketserver
    from http.server import ThreadingHTTPServer
    sortie = sortie or sys.stdout
    local = _hote_local(hote)

    class Serveur(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = sys.platform != "win32"
        address_family = socket.AF_INET6 if ":" in hote else socket.AF_INET

        def server_bind(self):
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            socketserver.TCPServer.server_bind(self)
            self.server_name, self.server_port = "chaosdigits", self.server_address[1]

    etat = EtatWeb()
    gestionnaire = _gestionnaire(page_web(effets), etat, local)
    serveur = None
    for essai in ([port] if port is not None else [8765, 0]):
        try:
            serveur = Serveur((hote, essai), gestionnaire)
            break
        except OSError as e:
            erreur = e
    if serveur is None:
        raise ValueError(f"Impossible d'écouter sur {hote}:{port} ({erreur.strerror or erreur}) : "
                         "choisis un autre port avec --port.")
    etat.recolter()
    port_reel = serveur.server_address[1]
    affiche = "127.0.0.1" if hote in ("", "0.0.0.0") else "[::1]" if hote == "::" else (
        f"[{hote}]" if ":" in hote else hote)
    url = f"http://{affiche}:{port_reel}/"
    print(f"ChaosDigits Web : {url}", file=sortie)
    ouvert = False
    if navigateur and _ecran_disponible():
        import webbrowser
        try:
            ouvert = webbrowser.open(url)
        except Exception:
            ouvert = False
    print("Navigateur ouvert. " if ouvert else "Copie cette adresse dans ton navigateur. ", end="", file=sortie)
    print("Ctrl+C pour arrêter.", file=sortie, flush=True)
    try:
        serveur.serve_forever(poll_interval=0.3)
    except KeyboardInterrupt:
        print("\nServeur arrêté.", file=sortie)
    finally:
        serveur.server_close()
    return 0


AIDE = """Exemples :
  chaosdigits "EKL-XXXX" -n 50
  chaosdigits "XXXXXX" -n 10 --alphabet chiffres
  chaosdigits "PROMO-XXXX-XXXX" -n 1000 --json -o codes.json
  chaosdigits --web                 page locale dans le navigateur (127.0.0.1)
  chaosdigits --diagnostic          état de chaque source de hasard

Sans installation : python chaosdigits.py au lieu de chaosdigits."""


class _Analyseur(argparse.ArgumentParser):

    def error(self, message):
        self.exit(1, f"Erreur : {message}\nAide : chaosdigits --help\n")


def _nombre(texte):
    try:
        return int(texte)
    except ValueError:
        raise argparse.ArgumentTypeError(f"« {texte} » n'est pas un nombre entier") from None


def _port(texte):
    valeur = _nombre(texte)
    if not 0 <= valeur <= 65535:
        raise argparse.ArgumentTypeError(f"port « {texte} » invalide, choisis entre 1 et 65535")
    return valeur


def _alphabet(texte):
    if texte not in ALPHABETS:
        raise argparse.ArgumentTypeError(f"alphabet « {texte} » inconnu, choisis chiffres, lettres ou alnum")
    return texte


def _ecrire(texte, flux):
    try:
        flux.write(texte)
        flux.flush()
    except UnicodeEncodeError:
        flux.buffer.write(texte.encode("utf-8"))
        flux.flush()
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), flux.fileno())


def main(argv=None):
    try:
        return _principal(argv)
    except KeyboardInterrupt:
        return 130


def _principal(argv):
    p = _Analyseur(prog="chaosdigits", add_help=False, formatter_class=argparse.RawDescriptionHelpFormatter,
                   usage='chaosdigits "MOTIF" [-n NOMBRE] [--alphabet chiffres|lettres|alnum] '
                         '[--json | --csv] [-o FICHIER]\n       chaosdigits --web [--port PORT] [--host ADRESSE] '
                         '[--no-browser] [--no-effects]\n       chaosdigits --diagnostic',
                   description="Génère des codes uniques : chaque X du motif devient un caractère aléatoire.",
                   epilog=AIDE)
    p.add_argument("motif", nargs="?", help='motif, par exemple "EKL-XXXX"')
    p.add_argument("-n", "--nombre", type=_nombre, default=1, help="nombre de codes (défaut : 1)")
    p.add_argument("--alphabet", type=_alphabet, default="alnum", help="chiffres, lettres ou alnum (défaut : alnum)")
    f = p.add_mutually_exclusive_group()
    f.add_argument("--json", action="store_true", help="sortie en liste JSON")
    f.add_argument("--csv", action="store_true", help="sortie en CSV (colonne « code »)")
    p.add_argument("-o", "--sortie", metavar="FICHIER", help="écrit dans un fichier au lieu de l'écran")
    p.add_argument("--web", action="store_true", help="ouvre l'interface dans le navigateur (serveur local)")
    p.add_argument("--port", type=_port, help="port du mode --web (défaut : 8765 ou un port libre)")
    p.add_argument("--host", default="127.0.0.1", metavar="ADRESSE",
                   help="adresse d'écoute du mode --web (défaut : 127.0.0.1, cet ordinateur seulement)")
    p.add_argument("--no-browser", action="store_true", help="n'ouvre pas le navigateur, affiche seulement l'adresse")
    p.add_argument("--no-effects", action="store_true", help="sans animation (comme CHAOSDIGITS_EFFECTS=off)")
    p.add_argument("--diagnostic", action="store_true", help="teste chaque source de hasard et affiche le bilan")
    p.add_argument("-h", "--help", action="help", help="affiche cette aide")
    args = p.parse_args(argv)
    if args.diagnostic:
        diagnostic()
        return 0
    if args.web:
        if not _hote_local(args.host):
            print(f"Attention : avec --host {args.host}, n'importe quelle machine du réseau peut ouvrir cette page "
                  "et générer des codes, sans mot de passe. Utilise-le seulement sur un réseau de confiance.",
                  file=sys.stderr, flush=True)
        try:
            return servir_web(args.host, args.port, not args.no_browser, effets_forces(args.no_effects))
        except ValueError as e:
            print(f"Erreur : {e}", file=sys.stderr)
            return 1
    if args.motif is None:
        p.error('motif manquant, par exemple : chaosdigits "EKL-XXXX" -n 10')
    try:
        liste = codes(args.motif, args.nombre, args.alphabet)
    except (TypeError, ValueError) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 1
    if args.json:
        texte = json.dumps(liste, ensure_ascii=False) + "\n"
    elif args.csv:
        tampon = io.StringIO()
        ecrivain = csv.writer(tampon, lineterminator="\n")
        ecrivain.writerow(["code"])
        ecrivain.writerows([c] for c in liste)
        texte = tampon.getvalue()
    else:
        texte = "\n".join(liste) + "\n"
    if args.sortie:
        try:
            with open(args.sortie, "w", encoding="utf-8") as fichier:
                fichier.write(texte)
        except OSError as e:
            print(f"Erreur : impossible d'écrire {args.sortie} ({e.strerror}).", file=sys.stderr)
            return 1
        return 0
    _ecrire(texte, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
