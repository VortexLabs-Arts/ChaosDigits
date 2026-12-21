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

__all__ = ["code", "codes", "verify", "qr_png", "exemple", "motif_simple"]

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
    ("digits", "", "", 16, "chiffres", "simple"),
    ("promo", "PROMO", "-", 5, "alnum", "simple"),
    ("licence", "", "-", 20, "alnum", "simple"),
    ("pin", "", "", 6, "chiffres", "simple"),
    ("alnum", "", "", 12, "alnum", "simple"),
    ("memorable", "", "-", 2, "chiffres", "memorable"),
    ("ticket", "TICKET", "-", 10, "alnum", "ticket"),
]
PRESET_DEFAUT = 1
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


CAT_CPU = "cpu"
CAT_MEM = "mem"
CAT_HOR = "hor"
CAT_AFF = "aff"
CAT_PER = "per"
CAT_FIC = "fic"
CAT_RES = "res"
CATEGORIES = [CAT_CPU, CAT_MEM, CAT_HOR, CAT_AFF, CAT_PER, CAT_FIC, CAT_RES]

SOURCES = [
    ("cpu_temp", CAT_CPU, "src_cpu_temp", lire_cpu_temp),
    ("interruptions", CAT_CPU, "src_interruptions", lire_interruptions),
    ("uptime", CAT_CPU, "src_uptime", lire_uptime),
    ("evenements", CAT_CPU, "src_evenements", lire_evenements),
    ("jitter", CAT_CPU, "src_jitter", lire_jitter),
    ("systeme", CAT_CPU, "src_systeme", lire_systeme),
    ("processus_threads", CAT_MEM, "src_processus_threads", lire_processus_threads),
    ("fautes_page", CAT_MEM, "src_fautes_page", lire_fautes_page),
    ("session_adresses", CAT_MEM, "src_session_adresses", lire_session_adresses),
    ("collisions_threads", CAT_MEM, "src_collisions_threads", lire_collisions_threads),
    ("pile_gc", CAT_MEM, "src_pile_gc", lire_pile_gc),
    ("hpet", CAT_HOR, "src_hpet", lire_hpet),
    ("drift", CAT_HOR, "src_drift", lire_drift),
    ("fenetres", CAT_AFF, "src_fenetres", lire_fenetres),
    ("couleurs_fond", CAT_AFF, "src_couleurs_fond", lire_couleurs_fond),
    ("pixel_curseur", CAT_AFF, "src_pixel_curseur", lire_pixel_curseur),
    ("pixels", CAT_AFF, "src_pixels", lire_pixels),
    ("luminosite", CAT_AFF, "src_luminosite", lire_luminosite),
    ("souris", CAT_PER, "src_souris", lire_souris),
    ("clavier", CAT_PER, "src_clavier", lire_clavier),
    ("precision_molette", CAT_PER, "src_precision_molette", lire_precision_molette),
    ("usb", CAT_PER, "src_usb", lire_usb),
    ("bt_batterie", CAT_PER, "src_bt_batterie", lire_bt_batterie),
    ("micro", CAT_PER, "src_micro", lire_micro),
    ("audio", CAT_PER, "src_audio", lire_audio),
    ("presse_papier", CAT_FIC, "src_presse_papier", lire_presse_papier),
    ("temp_fichiers", CAT_FIC, "src_temp_fichiers", lire_temp_fichiers),
    ("env_bruit", CAT_FIC, "src_env_bruit", lire_env_bruit),
    ("disque_latence", CAT_FIC, "src_disque_latence", lire_disque_latence),
    ("reseau", CAT_RES, "src_reseau", lire_reseau),
    ("nic_meteo", CAT_RES, "src_nic_meteo", lire_nic_meteo),
    ("ip_arp", CAT_RES, "src_ip_arp", lire_ip_arp),
    ("materiel", CAT_RES, "src_materiel", lire_materiel),
]
_PAR_CLE = {s[0]: s for s in SOURCES}
SOURCES_COMMUNES = [_PAR_CLE[c] for c in ("jitter", "collisions_threads", "pile_gc", "drift",
                                         "temp_fichiers", "env_bruit", "disque_latence")]
SOURCES_LINUX = [
    ("proc_stat", CAT_CPU, "src_proc_stat", lire_proc_stat),
    ("proc_interrupts", CAT_CPU, "src_proc_interrupts", lire_proc_interrupts),
    ("loadavg", CAT_CPU, "src_loadavg", lire_loadavg),
    ("uptime_linux", CAT_CPU, "src_uptime_linux", lire_uptime_linux),
    ("schedstat", CAT_CPU, "src_schedstat", lire_schedstat),
    ("pression", CAT_CPU, "src_pression", lire_pression),
    ("thermique", CAT_CPU, "src_thermique", lire_thermique),
    ("entropie_noyau", CAT_CPU, "src_entropie_noyau", lire_entropie_noyau),
    ("meminfo", CAT_MEM, "src_meminfo", lire_meminfo),
    ("vmstat", CAT_MEM, "src_vmstat", lire_vmstat),
    _PAR_CLE["souris"],
    ("usb_linux", CAT_PER, "src_usb_linux", lire_usb_linux),
    ("alimentation", CAT_PER, "src_alimentation", lire_alimentation),
    ("diskstats", CAT_FIC, "src_diskstats", lire_diskstats),
    ("net_dev", CAT_RES, "src_net_dev", lire_net_dev),
    ("arp_linux", CAT_RES, "src_arp_linux", lire_arp_linux),
    ("materiel_linux", CAT_RES, "src_materiel_linux", lire_materiel_linux),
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
ALIAS_ALPHABETS = {"digits": "chiffres", "letters": "lettres"}
REMPLISSAGE = {"chiffres": "4821937560", "lettres": "KPMQRHTWNFCJVBZDLGSAYEXU",
               "alnum": "7K3P9QM4C2HXR6TWNF8JV5BZDLGSAYEU"}
SEPARATEURS = ("-", "", " ", "_", ".")
LONGUEURS = tuple(range(2, 25))
EXEMPLE_MOTS = {"en": ("blue", "tiger", "river"), "fr": ("bleu", "tigre", "riviere")}
EXEMPLE_NOMBRE = "4821"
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


def langue(lang=None):
    if lang is None:
        return "en"
    if not isinstance(lang, str) or lang.lower() not in LANGUES:
        raise ValueError(texte("err_lang", "en", langues=", ".join(LANGUES)))
    return lang.lower()


def texte(cle, lang=None, **valeurs):
    table = TEXTES.get(lang) or TEXTES["en"]
    modele = table.get(cle)
    if modele is None:
        modele = TEXTES["en"][cle]
    return modele.format(**valeurs) if valeurs else modele


def langue_systeme():
    force = os.environ.get("CHAOSDIGITS_LANG", "").strip().lower()
    if force in LANGUES:
        return force
    if sys.platform == "win32":
        try:
            ident = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            return CODES_WINDOWS.get(ident, "en")
        except (AttributeError, OSError):
            return "en"
    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        for morceau in os.environ.get(variable, "").split(":"):
            code_langue = morceau[:2].lower()
            if code_langue in TEXTES:
                return code_langue
    if sys.platform == "darwin":
        try:
            sortie = subprocess.run(["defaults", "read", "-g", "AppleLocale"], capture_output=True, text=True,
                                    timeout=2).stdout
            if sortie[:2].lower() in TEXTES:
                return sortie[:2].lower()
        except (OSError, subprocess.SubprocessError):
            pass
    return "en"


def _alphabet_valide(alphabet, lang):
    if isinstance(alphabet, str):
        alphabet = ALIAS_ALPHABETS.get(alphabet, alphabet)
        if alphabet in ALPHABETS:
            return alphabet
    raise ValueError(texte("err_alphabet", lang))


def _nombre_valide(n, lang):
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError(texte("err_n_type", lang))
    if n < 1:
        raise ValueError(texte("err_n_min", lang))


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


def motif_simple(prefixe="", separateur="-", longueur=5):
    """Construit un motif à partir des 3 champs simples : motif_simple("PROMO", "-", 5) -> "PROMO-XXXXX"."""
    if longueur <= 6 or not separateur:
        taille = max(1, longueur)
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


def _reste_controle(texte_code, alphabet):
    table, index, r = _table_controle(alphabet), _INDEX[alphabet], 0
    for c in texte_code:
        i = index.get(c)
        if i is not None:
            r = table[r][i]
    return r


_INDEX = {nom: {c: i for i, c in enumerate(s)} for nom, s in ALPHABETS.items()}


def caractere_controle(texte_code, alphabet="alnum"):
    alphabet = _alphabet_valide(alphabet, None)
    return ALPHABETS[alphabet][_reste_controle(texte_code, alphabet)]


def verify(code_a_verifier, alphabet="alnum"):
    """Vérifie le caractère de contrôle d'un code : verify("EKL-7K3P-Q") -> True ou False.

    alphabet : celui utilisé pour créer le code ("alnum" par défaut, "chiffres" pour les codes mémorisables).
    """
    alphabet = _alphabet_valide(alphabet, None)
    if not isinstance(code_a_verifier, str):
        return False
    code_a_verifier = code_a_verifier.strip()
    utiles = sum(1 for c in code_a_verifier if c in _INDEX[alphabet])
    return utiles >= 2 and _reste_controle(code_a_verifier, alphabet) == 0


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
    return [c in "\x01\x02" for c in forme.upper() if c in "\x01\x02" or ("A" <= c <= "Z" or "0" <= c <= "9")]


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


def dossier_donnees():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ChaosDigits")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/ChaosDigits")
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "chaosdigits")


def registre_par_defaut():
    return os.path.join(dossier_donnees(), "registre.db")


class Registre:

    def __init__(self, chemin=None):
        import sqlite3
        self.chemin = os.fspath(chemin) if chemin not in (None, True) else registre_par_defaut()
        dossier = os.path.dirname(os.path.abspath(self.chemin))
        os.makedirs(dossier, exist_ok=True)
        self.base = sqlite3.connect(self.chemin, timeout=10)
        self.base.execute("CREATE TABLE IF NOT EXISTS codes (code TEXT PRIMARY KEY, motif TEXT, date TEXT)")
        self.base.execute("CREATE INDEX IF NOT EXISTS codes_motif ON codes (motif)")

    def compter(self, motif=None):
        if motif is None:
            return self.base.execute("SELECT COUNT(*) FROM codes").fetchone()[0]
        return self.base.execute("SELECT COUNT(*) FROM codes WHERE motif = ?", (motif,)).fetchone()[0]

    def deja_donnes(self, liste):
        trouves = set()
        for i in range(0, len(liste), 500):
            lot = liste[i:i + 500]
            requete = "SELECT code FROM codes WHERE code IN (%s)" % ",".join("?" * len(lot))
            trouves.update(r[0] for r in self.base.execute(requete, lot))
        return trouves

    def ajouter(self, liste, motif):
        date = time.strftime("%Y-%m-%d %H:%M:%S")
        with self.base:
            self.base.executemany("INSERT OR IGNORE INTO codes VALUES (?, ?, ?)", [(c, motif, date) for c in liste])

    def vider(self):
        with self.base:
            self.base.execute("DELETE FROM codes")

    def fermer(self):
        self.base.close()


def vider_registre(chemin=None):
    registre = Registre(chemin)
    try:
        registre.vider()
    finally:
        registre.fermer()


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

    def pret(self):
        return self._moulin is not None

    def codes(self, motif, n, alphabet="alnum", safe=True, check=False, registre=None, start=1,
              memorable=False, mots=2, sep="-", lang=None):
        lang = langue(lang) if lang is not None else "en"
        _nombre_valide(n, lang)
        if isinstance(start, bool) or not isinstance(start, int) or start < 0:
            raise ValueError(texte("err_start", lang))
        if memorable:
            if mots not in (2, 3):
                raise ValueError(texte("err_words", lang))
            if motif is not None and not isinstance(motif, str) or not isinstance(sep, str):
                raise TypeError(texte("err_motif_type", lang))
            alphabet = "chiffres"
            cle = "memorable:" + (motif or "") + sep + str(mots) + (":C" if check else "")
        else:
            alphabet = _alphabet_valide(alphabet, lang)
            if not isinstance(motif, str):
                raise TypeError(texte("err_motif_type", lang))
            modele, nb_x, numero, forme = _analyser(motif)
            if nb_x == 0:
                raise ValueError(texte("err_no_x", lang))
            total = len(ALPHABETS[alphabet]) ** nb_x
            if not numero and n > total - 1:
                raise ValueError(texte("err_short", lang))
            cle = alphabet + ":" + motif + (":C" if check else "")
        base = None
        if registre not in (None, False):
            try:
                base = Registre(registre)
            except Exception as e:
                chemin = registre_par_defaut() if registre is True else registre
                raise ValueError(texte("err_registry", lang, chemin=chemin, erreur=e)) from None
        if self._moulin is None:
            self.ensemencer(recolter(profil_rapide())[0])
        try:
            with self._verrou:
                m = self._moulin
                m.absorber(os.urandom(16).hex().encode("ascii") + vers_ascii(time.perf_counter_ns()))
                if memorable:
                    sortie = self._memorables(m, motif, n, mots, sep, check, base, lang)
                elif numero:
                    sortie = self._numerotes(m, modele, nb_x, forme, motif, n, alphabet, safe, check, base, start,
                                             lang)
                else:
                    utilises = base.compter(cle) if base else 0
                    if n > total - 1 - utilises:
                        raise ValueError(texte("err_full", lang))
                    sortie = self._uniques(m, modele, nb_x, forme, motif, n, alphabet, safe, check, base, total,
                                           utilises, lang)
            if base:
                base.ajouter(sortie, cle)
            return sortie
        finally:
            if base:
                base.fermer()

    @staticmethod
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

    @staticmethod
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

    @staticmethod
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


def code(motif, alphabet="alnum", **options):
    """Renvoie un code : chaque X du motif devient un caractère aléatoire.

    code("EKL-XXXX") -> "EKL-7K3P". Mêmes options que codes().
    """
    return codes(motif, 1, alphabet, **options)[0]


def codes(motif=None, n=1, alphabet="alnum", *, safe=True, check=False, registry=None, start=1, memorable=False,
          words=2, sep="-", lang=None):
    """Renvoie une liste de n codes tous différents construits sur le motif.

    codes("EKL-XXXX", 50) -> 50 codes uniques. alphabet : "chiffres" (ou "digits"), "lettres" (ou "letters")
    ou "alnum" (défaut). # devient un numéro (start=1 par défaut). safe=True écarte les mots gênants,
    check=True ajoute un caractère de contrôle (voir verify), registry="codes.db" ne redonne jamais un code
    déjà donné, memorable=True donne des codes comme blue-tiger-4821 (words=2 ou 3, motif = préfixe).
    lang choisit la langue des messages d'erreur et des mots ("en" par défaut).
    """
    return _GENERATEUR.codes(motif, n, alphabet, safe, check, registry, start, memorable, words, sep, lang)


def exemple(motif=None, alphabet="alnum", *, check=False, start=1, memorable=False, words=2, sep="-", lang=None):
    """Renvoie le code d'exemple, toujours le même pour un même motif : codes() ne le produit jamais."""
    lang = langue(lang) if lang is not None else "en"
    if memorable:
        mots = EXEMPLE_MOTS.get(lang, EXEMPLE_MOTS["en"])[:words]
        c = (motif + sep if motif else "") + sep.join(list(mots) + [EXEMPLE_NOMBRE])
        return c + (sep or "-") + caractere_controle(c, "chiffres") if check else c
    alphabet = _alphabet_valide(alphabet, lang)
    if not isinstance(motif, str):
        raise TypeError(texte("err_motif_type", lang))
    modele, nb_x, _numero, _forme = _analyser(motif)
    if nb_x == 0:
        raise ValueError(texte("err_no_x", lang))
    c = modele.format(*_remplissage(alphabet, nb_x), N=start)
    return c + _separateur_controle(motif) + caractere_controle(c, alphabet) if check else c


def ensemencer(graine):
    _GENERATEUR.ensemencer(graine)


def csv_texte(liste, lang=None, delimiteur=None):
    lang = lang if lang in TEXTES else "en"
    delimiteur = delimiteur or (";" if lang in ("fr", "de", "it", "es") else ",")
    tampon = io.StringIO()
    ecrivain = csv.writer(tampon, delimiter=delimiteur, lineterminator="\r\n")
    ecrivain.writerow([texte("csv_numero", lang), texte("csv_code", lang), texte("csv_date", lang)])
    date = time.strftime("%Y-%m-%d %H:%M:%S")
    ecrivain.writerows((i, c, date) for i, c in enumerate(liste, 1))
    return tampon.getvalue()


def ecrire_csv(liste, chemin, lang=None):
    with open(chemin, "w", encoding="utf-8-sig", newline="") as fichier:
        fichier.write(csv_texte(liste, lang))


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


def _qr_mots(octets):
    for version in range(1, 11):
        ec, blocs = _QR_M[version]
        capacite = sum(nb * d for nb, d in blocs)
        bits_compte = 8 if version < 10 else 16
        if 4 + bits_compte + 8 * len(octets) <= capacite * 8:
            break
    else:
        raise ValueError(texte("err_qr_long", None))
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


def qr_matrice(texte_code):
    """Renvoie le QR code (niveau M, versions 1 à 10) sous forme de lignes de booléens, True = noir."""
    version, mots = _qr_mots(texte_code.encode("utf-8"))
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


def qr_png(texte_code, fichier=None, echelle=8):
    """Crée l'image PNG du QR code d'un texte : qr_png("EKL-7K3P", "fichier.png"). Renvoie les octets PNG."""
    donnees = png_noir_blanc(qr_matrice(texte_code), echelle)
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


def qr_zip(liste, fichier=None):
    import zipfile
    tampon = io.BytesIO()
    pris = set()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as archive:
        for c in liste:
            archive.writestr(nom_fichier_qr(c, pris), qr_png(c))
    donnees = tampon.getvalue()
    if fichier is not None:
        with open(fichier, "wb") as f:
            f.write(donnees)
    return donnees


def effets_forces(sans_effets=False):
    valeur = os.environ.get("CHAOSDIGITS_EFFECTS", "").strip().lower()
    return "aucun" if sans_effets or valeur in ("off", "0", "non", "no", "none", "aucun", "false") else None


def diagnostic(lang=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    ctx = Contexte(ps=PowerShellCache())
    ctx.ps.demarrer()
    sources = sources_du_systeme()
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
            print(f"  {marque:<7}{texte(s[2], lang):<50} {res[3]:7.0f} ms  {res[2][:90]}", flush=True)
    ok = sum(1 for r in resultats.values() if r[0] == "ok")
    graine = construire_graine(horloges_de_base(), resultats)
    ensemencer(graine)
    oui = texte("yes" if all(b < 128 for b in graine) else "no", lang)
    print("\n" + texte("diag_summary", lang, ok=ok, fail=len(resultats) - ok, total=len(resultats),
                       s=f"{time.perf_counter() - t0:.1f}"))
    print(texte("diag_seed", lang, n=len(graine), ascii=oui))
    print(texte("diag_examples", lang), ", ".join(codes("EKL-XXXX", 3)) + " ; " + code("X" * 32, "chiffres"))


PAGE_WEB = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark"><title>ChaosDigits</title>
<style>
/*THEME*/
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;background:var(--fond);color:var(--texte);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Ubuntu,"Noto Sans","Noto Sans Arabic","Noto Sans Devanagari","Noto Sans CJK SC",sans-serif}
.mono,input.mono{font-family:ui-monospace,"Cascadia Mono",Consolas,"DejaVu Sans Mono",monospace;direction:ltr;unicode-bidi:isolate}
#aquarium{position:fixed;inset:0;width:100%;height:100%;display:block;z-index:0}
main{position:relative;z-index:1;max-width:820px;margin:0 auto;padding:22px 16px 48px;transition:opacity .2s ease-out}
main.change{opacity:.35;transition:none}
.tete{display:flex;align-items:center;gap:14px;margin-bottom:16px}
h1{font:700 30px/1.1 ui-monospace,"Cascadia Mono",Consolas,"DejaVu Sans Mono",monospace;margin:0;letter-spacing:.5px;direction:ltr}
h1 b{color:var(--primaire)}
.sous{color:var(--texte-doux);margin:2px 0 0}
.langue{position:relative;flex:none}
#btn-langue{display:flex;align-items:center;gap:7px;height:40px;padding:0 12px 0 9px;border-radius:20px;background:var(--carte);border:1px solid var(--bordure);font-weight:700;letter-spacing:.5px;transition:border-color .12s,transform .12s}
#btn-langue:hover{border-color:var(--primaire);transform:translateY(-1px)}
#btn-langue svg{width:22px;height:22px;display:block}
#menu-langue{position:absolute;top:46px;inset-inline-start:0;z-index:6;background:var(--carte);border:1px solid var(--bordure);border-radius:12px;padding:6px;min-width:170px;box-shadow:0 12px 30px #0008;display:none}
#menu-langue.ouvert{display:block;animation:apparait .12s ease-out}
@keyframes apparait{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}
#menu-langue button{display:flex;justify-content:space-between;gap:16px;width:100%;background:none;border:0;border-radius:8px;padding:7px 10px;text-align:start}
#menu-langue button:hover,#menu-langue button.actif{background:#16213A;color:var(--primaire-survol)}
#menu-langue small{color:var(--texte-doux);font-family:ui-monospace,Consolas,monospace}
.carte{background:var(--carte);border:1px solid var(--bordure);border-radius:14px;padding:16px;margin-bottom:14px}
.presets{display:grid;grid-template-columns:repeat(7,1fr);gap:7px;margin-bottom:14px}
button{font:inherit;color:inherit;cursor:pointer}
.preset{background:var(--carte);border:1px solid var(--bordure);border-radius:12px;padding:12px 4px;font-weight:600;font-size:14px;line-height:1.2;transition:transform .12s,border-color .12s,background .12s}
.preset:hover{transform:translateY(-2px);border-color:var(--primaire)}
.preset.actif{background:#0E2633;border-color:var(--primaire);color:var(--primaire-survol)}
.ligne{display:grid;grid-template-columns:110px 1fr;align-items:center;gap:10px;margin:8px 0}
.ligne>span:first-child{color:var(--texte-doux)}
input,select{background:var(--champ);border:1px solid var(--bordure);color:var(--texte);border-radius:9px;padding:9px 11px;font:inherit;min-width:0}
input:focus-visible,select:focus-visible,button:focus-visible{outline:2px solid var(--primaire);outline-offset:2px}
.champs{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end}
.champs label{display:flex;flex-direction:column;gap:4px;color:var(--texte-doux);font-size:13px}
#prefixe{width:150px;font-size:16px}
#motif{width:260px;font-size:16px}
.exemple{flex:1;min-width:190px;display:flex;flex-direction:column;gap:4px;font-size:13px;color:var(--texte-doux)}
.exemple output{font-style:italic;color:#7D8DA6;font-size:17px;padding:8px 2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.exemple output.erreur{color:var(--erreur);font-style:normal;font-size:14px;white-space:normal}
.segments{display:inline-flex;border:1px solid var(--bordure);border-radius:9px;overflow:hidden;width:max-content}
.segments button{background:var(--champ);border:0;padding:8px 14px;transition:background .12s}
.segments button+button{border-inline-start:1px solid var(--bordure)}
.segments button:hover{background:#16213A}
.segments button.actif{background:var(--secondaire);color:#fff}
.segments button:disabled{opacity:.45;cursor:default}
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
a.bouton{display:inline-block;text-decoration:none;color:inherit;margin-top:4px}
.deroulant{position:relative}
.sous-menu{position:absolute;top:40px;inset-inline-end:0;z-index:6;background:var(--carte);border:1px solid var(--bordure);border-radius:10px;padding:5px;min-width:200px;box-shadow:0 12px 30px #0008;display:none}
.sous-menu.ouvert{display:block;animation:apparait .12s ease-out}
.sous-menu button{display:block;width:100%;text-align:start;background:none;border:0;border-radius:7px;padding:7px 10px}
.sous-menu button:hover{background:#16213A;color:var(--primaire-survol)}
.zone-codes{display:flex;gap:12px}
#codes{flex:1;list-style:none;margin:0;padding:0;max-height:46vh;overflow:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:6px;align-content:start}
#codes li{display:flex;gap:4px}
#codes button.code{flex:1;min-width:0;text-align:start;background:var(--champ);border:1px solid var(--bordure);border-radius:8px;padding:7px 10px;font-size:15px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;transition:border-color .1s,color .1s}
#codes button.qr{flex:none;width:38px;background:var(--champ);border:1px solid var(--bordure);border-radius:8px;color:var(--texte-doux);font-size:11px;font-weight:700;transition:border-color .1s,color .1s}
#codes button:hover{border-color:var(--primaire);color:var(--primaire-survol)}
#codes button.copie{border-color:var(--succes);color:var(--succes)}
#codes li.cascade{animation:entree 90ms ease-out both}
@keyframes entree{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}
#billet{display:none;flex:none;width:210px;text-align:center}
#billet.visible{display:block}
#billet img{width:200px;height:200px;image-rendering:pixelated;border-radius:8px;background:#fff}
#billet p{margin:6px 0;word-break:break-all}
.vide{color:var(--texte-doux);padding:8px 2px}
.repli{overflow:hidden;max-height:0;transition:max-height .15s ease-out;padding:0 16px;margin-top:-6px}
.repli.ouvert{padding:6px 16px 16px}
.repli:not(.ouvert){border-color:transparent;background:none}
.repli h3{font-size:14px;margin:14px 0 6px;color:var(--texte-doux);font-weight:600}
.option{display:flex;align-items:center;gap:9px;margin:9px 0}
.option input[type=checkbox]{width:18px;height:18px;accent-color:var(--primaire)}
.option input[type=number]{width:90px}
#verifier{width:230px}
#resultat-verif{font-weight:600}
.lien{background:none;border:0;color:var(--primaire);padding:0;text-decoration:underline;text-underline-offset:3px}
#sources{width:100%;border-collapse:collapse;font-size:13px}
#sources td{padding:3px 6px;border-top:1px solid var(--bordure);vertical-align:top}
#sources td.ok{color:var(--succes);white-space:nowrap}#sources td.echec{color:var(--erreur);white-space:nowrap}
#sources td.cat{color:var(--secondaire);font-weight:600;padding-top:9px}
.note{color:var(--texte-doux);font-size:13px}
#fenetre-qr{position:fixed;inset:0;z-index:8;background:#000a;display:none;align-items:center;justify-content:center}
#fenetre-qr.ouvert{display:flex;animation:apparait .12s ease-out}
#fenetre-qr .carte{text-align:center;min-width:320px}
#fenetre-qr img{width:300px;height:300px;image-rendering:pixelated;border-radius:8px;background:#fff;display:block;margin:6px auto 10px}
#fenetre-qr .actions{display:flex;gap:8px;justify-content:center}
.toast{position:fixed;left:50%;bottom:22px;transform:translate(-50%,calc(100% + 40px));background:var(--carte);border:1px solid var(--succes);color:var(--succes);padding:9px 18px;border-radius:10px;z-index:9;transition:transform .15s ease-out;pointer-events:none}
.toast.visible{transform:translate(-50%,0)}
.toast.erreur{border-color:var(--erreur);color:var(--erreur)}
[hidden]{display:none!important}
body.sans-effets *,body.sans-effets *::before,body.sans-effets *::after{animation:none!important;transition:none!important}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
@media (max-width:700px){.presets{grid-template-columns:repeat(2,1fr)}.ligne{grid-template-columns:1fr}.zone-codes{flex-direction:column}}
</style></head>
<body>
<canvas id="aquarium" aria-hidden="true"></canvas>
<main id="principal">
<div class="tete">
<div class="langue"><button id="btn-langue" type="button" aria-haspopup="true" aria-expanded="false"><span id="globe"></span><span id="code-langue">EN</span></button>
<div id="menu-langue" role="menu"></div></div>
<div><h1>Chaos<b>Digits</b></h1><p class="sous" data-t="app_sous"></p></div>
</div>
<div class="presets" id="presets"></div>
<section class="carte">
<div class="champs" id="champs-simples">
<label><span data-t="prefix"></span><input id="prefixe" class="mono" spellcheck="false" autocomplete="off" maxlength="40"></label>
<label><span data-t="separator"></span><select id="separateur"></select></label>
<label id="bloc-longueur"><span data-t="length"></span><select id="longueur"></select></label>
<label id="bloc-mots" hidden><span data-t="words"></span><select id="mots"><option>2</option><option>3</option></select></label>
<div class="exemple"><span data-t="example"></span><output id="exemple" class="mono"></output></div>
</div>
<div class="champs" id="champs-motif" hidden>
<label><span data-t="pattern"></span><input id="motif" class="mono" spellcheck="false" autocomplete="off" maxlength="200"></label>
<div class="exemple"><span data-t="example"></span><output id="exemple-motif" class="mono"></output></div>
</div>
<p class="note" id="aide-motif" data-t="custom_hint" hidden></p>
<div class="ligne" id="ligne-types"><span data-t="characters"></span><div class="segments" id="types"></div></div>
<label class="ligne"><span data-t="how_many"></span><span class="nombre"><input id="nombre" type="number" min="1" value="10"><input id="curseur" type="range" min="1" value="10"></span></label>
</section>
<button id="generer" data-t="generate"></button>
<section class="carte">
<div class="resultats-tete"><span class="info" id="info"></span>
<button class="bouton" id="tout" data-t="copy_all"></button>
<div class="deroulant"><button class="bouton" id="btn-enregistrer" aria-haspopup="true"></button>
<div class="sous-menu" id="menu-enregistrer"><button data-t="save_txt" data-format="txt"></button><button data-t="save_csv" data-format="csv"></button><button data-t="save_zip" data-format="zip"></button></div></div>
<button class="bouton" id="btn-options" aria-expanded="false"></button>
<button class="bouton" id="btn-details" aria-expanded="false"></button></div>
<div class="zone-codes"><ul id="codes"></ul>
<div id="billet"><img id="billet-img" alt=""><p class="mono" id="billet-code"></p><a class="bouton" id="billet-png" data-t="save_png" download></a></div></div>
</section>
<section class="carte repli" id="options" aria-hidden="true">
<label class="option"><input type="checkbox" id="opt-filtre" checked><span data-t="opt_filter"></span></label>
<label class="option"><input type="checkbox" id="opt-controle"><span data-t="opt_check"></span></label>
<div class="option"><input type="checkbox" id="opt-unique"><label for="opt-unique" data-t="opt_unique"></label><button class="bouton" id="vider" data-t="clear_registry"></button></div>
<label class="option"><span data-t="start_at"></span><input type="number" id="debut" min="0" value="1"></label>
<div class="option"><span data-t="verify"></span><input id="verifier" class="mono" spellcheck="false" autocomplete="off"><output id="resultat-verif"></output></div>
<div class="option"><button class="lien" id="lien-motif"></button></div>
</section>
<section class="carte repli" id="details" aria-hidden="true">
<h3 data-t="effects"></h3>
<div class="segments" id="effets"></div>
<p class="note" id="note-effets"></p>
<h3 data-t="sources"></h3>
<p class="note" id="bilan"></p>
<table id="sources"></table>
</section>
</main>
<div id="fenetre-qr" role="dialog" aria-modal="true"><div class="carte"><h3 data-t="qr_title"></h3><img id="qr-img" alt=""><p class="mono" id="qr-code"></p>
<div class="actions"><a class="bouton" id="qr-png" data-t="save_png" download></a><button class="bouton" id="qr-fermer" data-t="close"></button></div></div></div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<script>
"use strict";
const C = /*CONFIG*/null;
const $ = s => document.querySelector(s);
const TYPES = [["type_digits", "chiffres"], ["type_letters", "lettres"], ["type_alnum", "alnum"]];
const EFFETS = [["eff_full", "complets"], ["eff_light", "legers"], ["eff_none", "aucun"]];
let lang = "en", alphabet = "alnum", genre = "simple", personnalise = false, liste = [], selection = 0;
let minuteurExemple = 0, minuteurToast = 0, minuteurVerif = 0, numeroExemple = 0;
const t = (cle, v) => { let s = (C.textes[lang] || C.textes.en)[cle] ?? C.textes.en[cle] ?? cle; for (const k in v || {}) s = s.split("{" + k + "}").join(v[k]); return s; };

function globe() {
  const e = document.createElement("span");
  e.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">' +
    '<circle cx="12" cy="12" r="9.5"/><ellipse cx="12" cy="12" rx="4.2" ry="9.5"/>' +
    '<path d="M2.8 8.5h18.4M2.8 15.5h18.4M12 2.5v19"/></svg>';
  e.firstChild.style.color = C.theme.primaire;
  return e.firstChild;
}
function segments(conteneur, options, rappel) {
  conteneur.textContent = "";
  for (const [cle, valeur] of options) {
    const b = document.createElement("button");
    b.type = "button"; b.dataset.t = cle; b.dataset.valeur = valeur;
    b.addEventListener("click", () => rappel(valeur));
    conteneur.appendChild(b);
  }
}
function activer(conteneur, valeur) {
  for (const b of conteneur.children) b.classList.toggle("actif", b.dataset.valeur === valeur);
}
function toast(texte, erreur) {
  const e = $("#toast");
  e.textContent = texte; e.classList.toggle("erreur", !!erreur); e.classList.add("visible");
  clearTimeout(minuteurToast);
  minuteurToast = setTimeout(() => e.classList.remove("visible"), erreur ? 3500 : 1500);
}
async function poster(chemin, corps, brut) {
  const r = await fetch(chemin, {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(Object.assign({lang}, corps))});
  if (!r.ok) { let m = "HTTP " + r.status; try { m = (await r.json()).erreur || m; } catch (e) { } throw new Error(m); }
  return brut ? r.blob() : r.json();
}
function reglages() {
  const o = {check: $("#opt-controle").checked, start: Math.max(0, parseInt($("#debut").value, 10) || 0)};
  if (genre === "memorable") return Object.assign(o, {memorable: true, motif: $("#prefixe").value, sep: $("#separateur").value, words: +$("#mots").value});
  if (personnalise) return Object.assign(o, {motif: $("#motif").value, alphabet});
  return Object.assign(o, {prefixe: $("#prefixe").value, sep: $("#separateur").value, longueur: +$("#longueur").value, alphabet});
}
function alphabetVerif() { return genre === "memorable" ? "chiffres" : alphabet; }
function traduire() {
  document.documentElement.lang = lang;
  document.documentElement.dir = C.rtl.includes(lang) ? "rtl" : "ltr";
  for (const e of document.querySelectorAll("[data-t]")) e.textContent = t(e.dataset.t);
  $("#code-langue").textContent = lang.toUpperCase();
  for (const b of $("#menu-langue").children) b.classList.toggle("actif", b.dataset.valeur === lang);
  [...$("#presets").children].forEach((b, i) => { b.textContent = t("preset_" + C.presets[i][0]); });
  const sep = $("#separateur"), choix = sep.value;
  sep.textContent = "";
  for (const s of C.separateurs) sep.add(new Option(s === "" ? t("sep_none") : s === " " ? t("sep_space") : s, s));
  sep.value = choix;
  $("#btn-enregistrer").textContent = t("save") + " ▾";
  $("#btn-options").textContent = t("options") + ($("#options").classList.contains("ouvert") ? " ▾" : " ▸");
  $("#btn-details").textContent = t("details") + ($("#details").classList.contains("ouvert") ? " ▾" : " ▸");
  $("#lien-motif").textContent = personnalise ? t("simple_fields") : t("custom_pattern");
  $("#info").textContent = liste.length ? t(liste.length > 1 ? "ready_many" : "ready_one", {n: liste.length}) : t("click_generate");
  $("#nombre").title = $("#curseur").title = t("how_many");
  $("#btn-langue").title = t("language");
  if (Aquarium.mode() === "aucun" && C.effets === "aucun") $("#note-effets").textContent = t("effects_forced");
  verifier(); reglageChange();
  if ($("#details").classList.contains("ouvert")) chargerEtat();
}
function choisirLangue(l, anime) {
  lang = l;
  try { localStorage.setItem("chaosdigits.langue", l); } catch (e) { }
  $("#menu-langue").classList.remove("ouvert");
  $("#btn-langue").setAttribute("aria-expanded", "false");
  if (anime && Aquarium.mode() !== "aucun") { const m = $("#principal"); m.classList.add("change"); void m.offsetWidth; requestAnimationFrame(() => m.classList.remove("change")); }
  traduire();
}
function appliquerPreset(p) {
  genre = p[5]; personnalise = false;
  $("#prefixe").value = p[1]; $("#separateur").value = p[2];
  if (genre === "memorable") $("#mots").value = String(p[3]); else { $("#longueur").value = String(p[3]); alphabet = p[4]; }
  reglageChange();
}
function reglageChange() {
  const memo = genre === "memorable";
  $("#champs-simples").hidden = personnalise; $("#champs-motif").hidden = !personnalise; $("#aide-motif").hidden = !personnalise;
  $("#bloc-longueur").hidden = memo; $("#bloc-mots").hidden = !memo;
  for (const b of $("#types").children) b.disabled = memo;
  activer($("#types"), memo ? "" : alphabet);
  $("#lien-motif").textContent = personnalise ? t("simple_fields") : t("custom_pattern");
  $("#billet").classList.toggle("visible", genre === "ticket" && liste.length > 0);
  [...$("#presets").children].forEach((b, i) => {
    const p = C.presets[i], memoP = p[5] === "memorable";
    b.classList.toggle("actif", !personnalise && p[5] === genre && $("#prefixe").value === p[1] && $("#separateur").value === p[2]
      && (memoP ? $("#mots").value === String(p[3]) : $("#longueur").value === String(p[3]) && alphabet === p[4]));
  });
  clearTimeout(minuteurExemple);
  minuteurExemple = setTimeout(async () => {
    const numero = ++numeroExemple, sortie = personnalise ? $("#exemple-motif") : $("#exemple");
    try { const d = await poster("/api/exemple", reglages()); if (numero === numeroExemple) { sortie.textContent = d.exemple; sortie.classList.remove("erreur"); } }
    catch (e) { if (numero === numeroExemple) { sortie.textContent = e.message; sortie.classList.add("erreur"); } }
  }, 60);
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
const urlQr = c => "/api/qr?code=" + encodeURIComponent(c);
const nomQr = c => (c.replace(/[^A-Za-z0-9._-]+/g, "_").replace(/^[._]+|[._]+$/g, "") || "code") + ".png";
function montrerBillet(i) {
  selection = i;
  if (genre !== "ticket" || !liste.length) { $("#billet").classList.remove("visible"); return; }
  const c = liste[i];
  $("#billet-img").src = urlQr(c); $("#billet-code").textContent = c;
  $("#billet-png").href = urlQr(c); $("#billet-png").download = nomQr(c);
  $("#billet").classList.add("visible");
}
function afficher(codes) {
  const ul = $("#codes"), morceau = document.createDocumentFragment();
  const cascade = Aquarium.mode() !== "aucun";
  ul.textContent = "";
  codes.forEach((c, i) => {
    const li = document.createElement("li"), b = document.createElement("button"), q = document.createElement("button");
    b.type = q.type = "button"; b.className = "code mono"; b.textContent = c; b.dataset.i = q.dataset.i = i;
    q.className = "qr"; q.textContent = t("qr"); q.title = t("qr_title");
    if (cascade && i < 40) { li.className = "cascade"; li.style.animationDelay = Math.min(i, 15) * 3 + "ms"; }
    li.append(b, q); morceau.appendChild(li);
  });
  ul.appendChild(morceau);
  montrerBillet(0);
}
async function generer() {
  const n = lireNombre();
  if (n === null) { toast(t("count_error", {max: C.max}), true); return; }
  const corps = Object.assign(reglages(), {n, safe: $("#opt-filtre").checked, unique: $("#opt-unique").checked});
  try { liste = (await poster("/api/codes", corps)).codes; } catch (e) { toast(e.message, true); return; }
  afficher(liste);
  $("#info").textContent = t(n > 1 ? "ready_many" : "ready_one", {n});
  if ($("#details").classList.contains("ouvert")) setTimeout(chargerEtat, 400);
}
function telecharger(blob, nom) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = nom; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  toast(t("saved", {file: nom}));
}
async function enregistrer(format) {
  $("#menu-enregistrer").classList.remove("ouvert");
  if (!liste.length) { toast(t("nothing_save"), true); return; }
  try {
    if (format === "txt") telecharger(new Blob([liste.join("\n") + "\n"], {type: "text/plain"}), "codes.txt");
    else if (format === "csv") telecharger(await poster("/api/csv", {codes: liste}, true), "codes.csv");
    else telecharger(await poster("/api/zip", {codes: liste}, true), "qr-codes.zip");
  } catch (e) { toast(e.message, true); }
}
function ouvrirQr(i) {
  const c = liste[i];
  $("#qr-img").src = urlQr(c); $("#qr-code").textContent = c;
  $("#qr-png").href = urlQr(c); $("#qr-png").download = nomQr(c);
  $("#fenetre-qr").classList.add("ouvert"); $("#qr-fermer").focus();
}
function verifier() {
  clearTimeout(minuteurVerif);
  const v = $("#verifier").value.trim(), sortie = $("#resultat-verif");
  if (!v) { sortie.textContent = ""; return; }
  minuteurVerif = setTimeout(async () => {
    try { const d = await poster("/api/verifier", {code: v, alphabet: alphabetVerif()}); sortie.textContent = t(d.valide ? "valid" : "invalid"); sortie.style.color = d.valide ? C.theme.succes : C.theme.erreur; }
    catch (e) { sortie.textContent = ""; }
  }, 120);
}
async function chargerEtat() {
  try {
    const d = await (await fetch("/api/etat")).json();
    if (!d.pret) { $("#bilan").textContent = t("harvesting"); setTimeout(chargerEtat, 500); return; }
    $("#bilan").textContent = t("web_summary", {system: d.systeme, ok: d.ok, fail: d.total - d.ok, total: d.total, bytes: d.octets});
    const table = $("#sources"); table.textContent = ""; let cat = "";
    for (const [cle, categorie, statut, resume] of d.sources) {
      if (categorie !== cat) { cat = categorie; const r = table.insertRow(), c = r.insertCell(); c.colSpan = 3; c.className = "cat"; c.textContent = t("cat_" + cat); }
      const r = table.insertRow(), a = r.insertCell(), b = r.insertCell(), c = r.insertCell();
      a.textContent = t("src_" + cle); b.textContent = t(statut === "ok" ? "status_ok" : "status_fail"); b.className = statut; c.textContent = resume; c.className = "note mono";
    }
    for (const id of ["#details", "#options"]) if ($(id).classList.contains("ouvert")) $(id).style.maxHeight = $(id).scrollHeight + "px";
  } catch (e) { $("#bilan").textContent = t("server_stopped"); }
}
function basculer(id, bouton, cle) {
  const d = $(id), ouvrir = !d.classList.contains("ouvert");
  for (const [autre, b, k] of [["#options", "#btn-options", "options"], ["#details", "#btn-details", "details"]])
    if (autre !== id && $(autre).classList.contains("ouvert")) { $(autre).classList.remove("ouvert"); $(autre).style.maxHeight = "0"; $(autre).setAttribute("aria-hidden", "true"); $(b).textContent = t(k) + " ▸"; $(b).setAttribute("aria-expanded", "false"); }
  d.classList.toggle("ouvert", ouvrir);
  d.style.maxHeight = ouvrir ? d.scrollHeight + "px" : "0";
  d.setAttribute("aria-hidden", String(!ouvrir));
  $(bouton).textContent = t(cle) + (ouvrir ? " ▾" : " ▸");
  $(bouton).setAttribute("aria-expanded", String(ouvrir));
  if (ouvrir && id === "#details") chargerEtat();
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
      if (++lents >= 3 && mode === "complets") { lents = 0; appliquer("legers"); toast(t("effects_auto_light")); return; }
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

$("#globe").appendChild(globe());
for (const l of C.langues) {
  const b = document.createElement("button");
  b.type = "button"; b.dataset.valeur = l; b.setAttribute("role", "menuitem"); b.lang = l;
  b.dir = C.rtl.includes(l) ? "rtl" : "ltr";
  const nom = document.createElement("span"), code = document.createElement("small");
  nom.textContent = C.noms[l]; code.textContent = l.toUpperCase();
  b.append(nom, code);
  b.addEventListener("click", () => choisirLangue(l, true));
  $("#menu-langue").appendChild(b);
}
$("#btn-langue").addEventListener("click", e => {
  e.stopPropagation();
  const ouvert = $("#menu-langue").classList.toggle("ouvert");
  $("#btn-langue").setAttribute("aria-expanded", String(ouvert));
});
$("#btn-enregistrer").addEventListener("click", e => { e.stopPropagation(); $("#menu-enregistrer").classList.toggle("ouvert"); });
for (const b of $("#menu-enregistrer").children) b.addEventListener("click", () => enregistrer(b.dataset.format));
document.addEventListener("click", () => { $("#menu-langue").classList.remove("ouvert"); $("#menu-enregistrer").classList.remove("ouvert"); });
document.addEventListener("keydown", e => { if (e.key === "Escape") { $("#fenetre-qr").classList.remove("ouvert"); $("#menu-langue").classList.remove("ouvert"); $("#menu-enregistrer").classList.remove("ouvert"); } });
for (const v of C.longueurs) $("#longueur").add(new Option(String(v), String(v)));
for (const s of C.separateurs) $("#separateur").add(new Option(s, s));
segments($("#types"), TYPES, v => { alphabet = v; reglageChange(); });
for (const p of C.presets) {
  const b = document.createElement("button");
  b.type = "button"; b.className = "preset";
  b.addEventListener("click", () => appliquerPreset(p));
  $("#presets").appendChild(b);
}
segments($("#effets"), EFFETS, v => { try { localStorage.setItem("chaosdigits.effets", v); } catch (e) { } Aquarium.appliquer(v); });
$("#nombre").max = $("#curseur").max = C.max;
for (const id of ["#prefixe", "#motif"]) $(id).addEventListener("input", reglageChange);
for (const id of ["#separateur", "#longueur", "#mots", "#opt-controle", "#debut"]) $(id).addEventListener("change", reglageChange);
$("#debut").addEventListener("input", reglageChange);
$("#nombre").addEventListener("input", () => { const n = lireNombre(); if (n) $("#curseur").value = n; });
$("#curseur").addEventListener("input", () => { $("#nombre").value = $("#curseur").value; });
for (const id of ["#prefixe", "#motif", "#nombre"]) $(id).addEventListener("keydown", e => { if (e.key === "Enter") generer(); });
$("#generer").addEventListener("click", generer);
$("#codes").addEventListener("click", async e => {
  const b = e.target.closest("button"); if (!b) return;
  const i = +b.dataset.i;
  if (b.classList.contains("qr")) { ouvrirQr(i); return; }
  await copier(liste[i]);
  for (const x of document.querySelectorAll("#codes .copie")) x.classList.remove("copie");
  b.classList.add("copie"); toast(t("copied", {code: liste[i]}));
  montrerBillet(i);
});
$("#tout").addEventListener("click", async () => {
  if (!liste.length) { toast(t("nothing_copy"), true); return; }
  await copier(liste.join("\n")); toast(t("copied_all", {n: liste.length}));
});
$("#btn-options").addEventListener("click", () => basculer("#options", "#btn-options", "options"));
$("#btn-details").addEventListener("click", () => basculer("#details", "#btn-details", "details"));
$("#lien-motif").addEventListener("click", () => {
  if (!personnalise) { const r = reglages(); $("#motif").value = genre === "memorable" ? "XXXX-XXXX" : (r.prefixe ? r.prefixe + r.sep : "") + "X".repeat(r.longueur || 8); if (genre === "memorable") genre = "simple"; }
  personnalise = !personnalise; reglageChange();
  if (personnalise) $("#motif").focus();
});
$("#verifier").addEventListener("input", verifier);
$("#vider").addEventListener("click", async () => {
  if (!confirm(t("confirm_clear"))) return;
  try { await poster("/api/vider", {}); toast(t("registry_cleared")); } catch (e) { toast(e.message, true); }
});
$("#qr-fermer").addEventListener("click", () => $("#fenetre-qr").classList.remove("ouvert"));
$("#fenetre-qr").addEventListener("click", e => { if (e.target === $("#fenetre-qr")) $("#fenetre-qr").classList.remove("ouvert"); });
let choixLangue = null, choix = null;
try { choixLangue = localStorage.getItem("chaosdigits.langue"); choix = localStorage.getItem("chaosdigits.effets"); } catch (e) { }
const demande = new URLSearchParams(location.search).get("lang");
const navigateur = (navigator.languages || [navigator.language || "en"]).map(l => l.slice(0, 2).toLowerCase()).find(l => C.langues.includes(l));
lang = [demande, choixLangue, navigateur].find(l => C.langues.includes(l)) || "en";
appliquerPreset(C.presets[C.defaut]);
const reduit = matchMedia("(prefers-reduced-motion: reduce)").matches;
if (C.effets === "aucun") for (const b of $("#effets").children) b.disabled = true;
Aquarium.appliquer(C.effets || (C.effets_valides.includes(choix) ? choix : reduit ? "aucun" : "complets"));
traduire();
if (reduit && !choix && C.effets !== "aucun") $("#note-effets").textContent = t("effects_reduced");
</script>
</body></html>
"""


def _textes_interface():
    exclus = ("cli_", "diag_", "launcher_", "reason_", "err_")
    return {lang: {k: v for k, v in table.items() if not k.startswith(exclus)} for lang, table in TEXTES.items()}


def page_web(effets=None):
    css = ":root{" + "".join(f"--{k.replace('_', '-')}:{v};" for k, v in THEME.items()) + "}"
    config = {"theme": THEME, "presets": PRESETS, "defaut": PRESET_DEFAUT, "max": MAX_CODES_INTERFACE,
              "effets": effets, "effets_valides": list(EFFETS), "poissons": POISSONS, "glyphes": GLYPHES_POISSON,
              "textes": _textes_interface(), "langues": list(LANGUES), "noms": NOMS_LANGUES, "rtl": list(LANGUES_RTL),
              "separateurs": list(SEPARATEURS), "longueurs": list(LONGUEURS)}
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
                "sources": [[c, par_cle[c][1], r[0], r[2][:120]]
                            for c, r in sorted(resultats.items(), key=lambda e: CATEGORIES.index(par_cle[e[0]][1]))],
            }
        except Exception:
            self.resume = dict(self.resume, pret=True)
        finally:
            self.en_cours = False


def _options_demande(demande, lang):
    motif = demande.get("motif")
    memorable = bool(demande.get("memorable"))
    if memorable and motif == "":
        motif = None
    if not memorable and "prefixe" in demande:
        prefixe, sep, longueur = demande.get("prefixe"), demande.get("sep", "-"), demande.get("longueur", 5)
        if not isinstance(prefixe, str) or not isinstance(sep, str) or longueur not in LONGUEURS:
            raise TypeError(texte("err_motif_type", lang))
        motif = motif_simple(prefixe[:40], sep[:3], longueur)
    return dict(motif=motif, alphabet=demande.get("alphabet", "alnum"), check=bool(demande.get("check")),
                start=demande.get("start", 1), memorable=memorable, words=demande.get("words", 2),
                sep=demande.get("sep", "-"), lang=lang)


def _gestionnaire(page, etat, local):
    from http.server import BaseHTTPRequestHandler
    from urllib.parse import parse_qs

    class Gestionnaire(BaseHTTPRequestHandler):
        server_version = "ChaosDigits"
        sys_version = ""
        lang = "en"

        def log_message(self, *_args):
            pass

        def _envoyer(self, statut, corps, type_contenu="application/json; charset=utf-8", nom=None):
            if not isinstance(corps, bytes):
                corps = json.dumps(corps, ensure_ascii=False).encode("utf-8")
            self.send_response(statut)
            self.send_header("Content-Type", type_contenu)
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            if nom:
                self.send_header("Content-Disposition", f'attachment; filename="{nom}"')
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' blob:; "
                             "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(corps)

        def _erreur(self, statut, cle, **valeurs):
            self._envoyer(statut, {"erreur": texte(cle, self.lang, **valeurs)})

        def _hote_accepte(self):
            hote = (self.headers.get("Host") or "").strip().lower()
            hote = hote[1:hote.find("]")] if hote.startswith("[") else hote.rsplit(":", 1)[0]
            ok = _hote_local(hote) if local else (hote == "localhost" or _est_ip(hote))
            if not ok:
                self._erreur(421, "web_bad_host")
            return ok

        def do_GET(self):
            if not self._hote_accepte():
                return
            chemin, _, requete = self.path.partition("?")
            if chemin in ("/", "/index.html"):
                self._envoyer(200, page, "text/html; charset=utf-8")
            elif chemin == "/api/etat":
                self._envoyer(200, etat.resume)
            elif chemin == "/api/qr":
                valeur = parse_qs(requete).get("code", [""])[0]
                try:
                    self._envoyer(200, qr_png(valeur[:300], echelle=10), "image/png")
                except ValueError as e:
                    self._envoyer(400, {"erreur": str(e)})
            elif chemin == "/favicon.ico":
                self._envoyer(204, b"", "image/x-icon")
            else:
                self._erreur(404, "web_not_found")

        do_HEAD = do_GET

        def _lire_json(self, limite):
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                self._erreur(415, "web_json_type")
                return None
            try:
                taille = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                taille = -1
            if not 0 < taille <= limite:
                self._erreur(413, "web_too_big")
                return None
            try:
                demande = json.loads(self.rfile.read(taille).decode("utf-8"))
                if not isinstance(demande, dict):
                    raise ValueError
            except ValueError:
                self._erreur(400, "web_bad_json")
                return None
            if demande.get("lang") in TEXTES:
                self.lang = demande["lang"]
            return demande

        def do_POST(self):
            if not self._hote_accepte():
                return
            chemin = self.path.split("?", 1)[0]
            actions = {"/api/codes": self._codes, "/api/exemple": self._exemple, "/api/verifier": self._verifier,
                       "/api/vider": self._vider, "/api/zip": self._zip, "/api/csv": self._csv}
            if chemin not in actions:
                return self._erreur(404, "web_not_found")
            demande = self._lire_json(131072 if chemin in ("/api/zip", "/api/csv") else 4096)
            if demande is not None:
                try:
                    actions[chemin](demande)
                except (TypeError, ValueError) as e:
                    self._envoyer(400, {"erreur": str(e)})

        def _codes(self, demande):
            n = demande.get("n", 1)
            if isinstance(n, int) and not isinstance(n, bool) and n > MAX_CODES_INTERFACE:
                return self._erreur(400, "web_max", max=MAX_CODES_INTERFACE)
            options = _options_demande(demande, self.lang)
            options.update(safe=demande.get("safe", True) is not False,
                           registry=True if demande.get("unique") else None)
            liste = codes(options.pop("motif"), n, **options)
            self._envoyer(200, {"codes": liste})
            if n > 1:
                etat.recolter()

        def _exemple(self, demande):
            options = _options_demande(demande, self.lang)
            self._envoyer(200, {"exemple": exemple(options.pop("motif"), **options)})

        def _verifier(self, demande):
            self._envoyer(200, {"valide": verify(demande.get("code"), demande.get("alphabet", "alnum"))})

        def _vider(self, _demande):
            vider_registre()
            self._envoyer(200, {"ok": True})

        def _liste(self, demande):
            liste = demande.get("codes")
            if not isinstance(liste, list) or not all(isinstance(c, str) for c in liste):
                raise TypeError(texte("web_bad_json", self.lang))
            return liste[:MAX_CODES_INTERFACE]

        def _zip(self, demande):
            self._envoyer(200, qr_zip(self._liste(demande)), "application/zip", "qr-codes.zip")

        def _csv(self, demande):
            donnees = ("\ufeff" + csv_texte(self._liste(demande), self.lang)).encode("utf-8")
            self._envoyer(200, donnees, "text/csv; charset=utf-8", "codes.csv")

    return Gestionnaire


def _ecran_disponible():
    return sys.platform in ("win32", "darwin") or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def servir_web(hote="127.0.0.1", port=None, navigateur=True, effets=None, sortie=None, lang=None):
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
        raise ValueError(texte("web_listen", lang, host=hote, port=port, error=erreur.strerror or erreur))
    etat.recolter()
    port_reel = serveur.server_address[1]
    affiche = "127.0.0.1" if hote in ("", "0.0.0.0") else "[::1]" if hote == "::" else (
        f"[{hote}]" if ":" in hote else hote)
    url = f"http://{affiche}:{port_reel}/"
    print(texte("web_url", lang, url=url), file=sortie)
    ouvert = False
    if navigateur and _ecran_disponible():
        import webbrowser
        try:
            ouvert = webbrowser.open(url)
        except Exception:
            ouvert = False
    print(texte("web_opened" if ouvert else "web_copy", lang), texte("web_stop", lang), file=sortie, flush=True)
    try:
        serveur.serve_forever(poll_interval=0.3)
    except KeyboardInterrupt:
        print("\n" + texte("web_stopped", lang), file=sortie)
    finally:
        serveur.server_close()
    return 0


USAGE = ('chaosdigits "PATTERN" [-n N] [--alphabet chiffres|lettres|alnum] [--check] [--start N] [--no-filter]\n'
         '                   [--registry [FILE]] [--json | --csv] [-o FILE] [--qr FOLDER] [--lang LANG]\n'
         '       chaosdigits --memorable [PREFIX] [-n N] [--words 2|3]\n'
         '       chaosdigits --verify CODE [--alphabet ...]\n'
         '       chaosdigits --web [--port PORT] [--host ADDRESS] [--no-browser] [--no-effects]\n'
         '       chaosdigits --diagnostic')


def _aide(lang):
    return "\n".join([
        texte("cli_examples", lang),
        '  chaosdigits "EKL-XXXX" -n 50',
        '  chaosdigits "XXXXXX" -n 10 --alphabet chiffres',
        '  chaosdigits "PROMO-XXXX-XXXX" -n 1000 --json -o codes.json',
        '  chaosdigits "LOT-####-XXXX" -n 100 --start 1 --check',
        '  chaosdigits --memorable -n 10',
        '  chaosdigits "TICKET-XXXXX" -n 20 --qr qr/',
        "  chaosdigits --web                 " + texte("cli_ex_web", lang),
        "  chaosdigits --diagnostic          " + texte("cli_ex_diagnostic", lang),
        "",
        texte("cli_no_install", lang)])


class _Analyseur(argparse.ArgumentParser):
    lang = "en"

    def error(self, message):
        self.exit(1, texte("cli_error", self.lang, message=message) + "\n" + texte("cli_help_hint", self.lang) + "\n")


def _lang_argv(argv):
    for i, a in enumerate(argv):
        if a == "--lang" and i + 1 < len(argv):
            return argv[i + 1].lower() if argv[i + 1].lower() in TEXTES else "en"
        if a.startswith("--lang="):
            valeur = a.split("=", 1)[1].lower()
            return valeur if valeur in TEXTES else "en"
    return "en"


def _ecrire(texte_sortie, flux):
    try:
        flux.write(texte_sortie)
        flux.flush()
    except UnicodeEncodeError:
        flux.buffer.write(texte_sortie.encode("utf-8"))
        flux.flush()
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), flux.fileno())


def main(argv=None):
    try:
        return _principal(argv)
    except KeyboardInterrupt:
        return 130


def _principal(argv):
    argv = sys.argv[1:] if argv is None else list(argv)
    lang = _lang_argv(argv)

    def entier(valeur):
        try:
            return int(valeur)
        except ValueError:
            raise argparse.ArgumentTypeError(texte("cli_not_int", lang, value=valeur)) from None

    def port_valide(valeur):
        nombre = entier(valeur)
        if not 0 <= nombre <= 65535:
            raise argparse.ArgumentTypeError(texte("cli_bad_port", lang, value=valeur))
        return nombre

    def alphabet_valide(valeur):
        if ALIAS_ALPHABETS.get(valeur, valeur) not in ALPHABETS:
            raise argparse.ArgumentTypeError(texte("cli_bad_alphabet", lang, value=valeur))
        return ALIAS_ALPHABETS.get(valeur, valeur)

    def langue_valide(valeur):
        if valeur.lower() not in TEXTES:
            raise argparse.ArgumentTypeError(texte("err_lang", lang, langues=", ".join(LANGUES)))
        return valeur.lower()

    t = lambda cle, **v: texte(cle, lang, **v)  # noqa: E731
    p = _Analyseur(prog="chaosdigits", add_help=False, formatter_class=argparse.RawDescriptionHelpFormatter,
                   usage=USAGE, description=t("cli_description"), epilog=_aide(lang))
    p.lang = lang
    p.add_argument("motif", nargs="?", help=t("cli_h_pattern"))
    p.add_argument("-n", "--nombre", type=entier, default=1, help=t("cli_h_n"))
    p.add_argument("--alphabet", type=alphabet_valide, default="alnum", help=t("cli_h_alphabet"))
    p.add_argument("--check", action="store_true", help=t("cli_h_check"))
    p.add_argument("--verify", metavar="CODE", help=t("cli_h_verify"))
    p.add_argument("--start", type=entier, default=1, help=t("cli_h_start"))
    p.add_argument("--no-filter", action="store_true", help=t("cli_h_no_filter"))
    p.add_argument("--registry", nargs="?", const=True, metavar="FILE", help=t("cli_h_registry"))
    p.add_argument("--memorable", action="store_true", help=t("cli_h_memorable"))
    p.add_argument("--words", type=entier, default=2, help=t("cli_h_words"))
    f = p.add_mutually_exclusive_group()
    f.add_argument("--json", action="store_true", help=t("cli_h_json"))
    f.add_argument("--csv", action="store_true", help=t("cli_h_csv"))
    p.add_argument("-o", "--sortie", "--output", metavar="FILE", help=t("cli_h_output"))
    p.add_argument("--qr", metavar="FOLDER", help=t("cli_h_qr"))
    p.add_argument("--lang", type=langue_valide, default="en", help=t("cli_h_lang", langues=", ".join(LANGUES)))
    p.add_argument("--web", action="store_true", help=t("cli_h_web"))
    p.add_argument("--port", type=port_valide, help=t("cli_h_port"))
    p.add_argument("--host", default="127.0.0.1", metavar="ADDRESS", help=t("cli_h_host"))
    p.add_argument("--no-browser", action="store_true", help=t("cli_h_no_browser"))
    p.add_argument("--no-effects", action="store_true", help=t("cli_h_no_effects"))
    p.add_argument("--diagnostic", action="store_true", help=t("cli_h_diagnostic"))
    p.add_argument("-h", "--help", action="help", help=t("cli_h_help"))
    args = p.parse_args(argv)

    def erreur(message):
        print(t("cli_error", message=message), file=sys.stderr)
        return 1

    if args.diagnostic:
        diagnostic(lang)
        return 0
    if args.verify is not None:
        valide = verify(args.verify, args.alphabet)
        print(t("cli_valid" if valide else "cli_invalid"))
        return 0 if valide else 1
    if args.web:
        if not _hote_local(args.host):
            print(t("web_warning", host=args.host), file=sys.stderr, flush=True)
        try:
            return servir_web(args.host, args.port, not args.no_browser, effets_forces(args.no_effects), lang=lang)
        except ValueError as e:
            return erreur(e)
    if args.motif is None and not args.memorable:
        p.error(t("cli_missing"))
    try:
        liste = codes(args.motif, args.nombre, args.alphabet, safe=not args.no_filter, check=args.check,
                      registry=args.registry, start=args.start, memorable=args.memorable, words=args.words,
                      lang=lang)
    except (TypeError, ValueError) as e:
        return erreur(e)
    if args.json:
        texte_sortie = json.dumps(liste, ensure_ascii=False) + "\n"
    elif args.csv and args.sortie:
        texte_sortie = csv_texte(liste, lang)
    elif args.csv:
        texte_sortie = csv_texte(liste, lang, ",").replace("\r\n", "\n")
    else:
        texte_sortie = "\n".join(liste) + "\n"
    if args.qr:
        try:
            os.makedirs(args.qr, exist_ok=True)
            pris = set()
            for c in liste:
                qr_png(c, os.path.join(args.qr, nom_fichier_qr(c, pris)))
        except OSError as e:
            return erreur(t("cli_write_error", file=args.qr, error=e.strerror))
        except ValueError as e:
            return erreur(e)
        print(t("cli_qr_written", n=len(liste), folder=args.qr), file=sys.stderr)
    if args.sortie:
        try:
            with open(args.sortie, "w", encoding="utf-8-sig" if args.csv else "utf-8", newline="") as fichier:
                fichier.write(texte_sortie)
        except OSError as e:
            return erreur(t("cli_write_error", file=args.sortie, error=e.strerror))
        return 0
    _ecrire(texte_sortie, sys.stdout)
    return 0


LANGUES = ("en", "fr", "de", "ar", "ja", "zh", "ko", "it", "es", "hi")
NOMS_LANGUES = {"en": "English", "fr": "Français", "de": "Deutsch", "ar": "العربية", "ja": "日本語", "zh": "中文",
                "ko": "한국어", "it": "Italiano", "es": "Español", "hi": "हिन्दी"}
LANGUES_RTL = ("ar",)
CODES_WINDOWS = {0x09: "en", 0x0C: "fr", 0x07: "de", 0x01: "ar", 0x11: "ja", 0x04: "zh", 0x12: "ko", 0x10: "it",
                 0x0A: "es", 0x39: "hi"}
MOTS = {
    "en": (
        "acorn actor adult agent air albatross album alley alpine amber anchor angle animal ankle antelope apple apron "
        "arch arena arrow art atlas attic august autumn avenue award axis baby bacon badge bagel baker balcony ball "
        "bamboo banana band banjo bank barn barrel basil basket bay beach bead beam bean bear bed bee beech beetle bell "
        "belt beluga bench berry bike bird biscuit bison bistro blade blanket blue board boat bobcat bold bolt bone "
        "book boot bottle box branch brave bread breeze brick bridge bright brook broom brown brush bubble bucket bud "
        "buffalo bugle bunny butter button cabin cactus cafe cake calm camel camera camp canal canary candle candy "
        "canoe canyon cape captain car card cargo carpet carrot cart castle cat cave cedar cello chair chalk cheese "
        "cheetah cherry chess chest chick chili circle city clam clay cliff clock cloud clover coach coast coat cobalt "
        "cobra cocoa coconut coffee coin comet compass condor cookie copper coral corn cotton couch cousin cove cow "
        "crab crane crayon cream creek cricket crown cup cupcake curtain cycle daisy dancer dawn deer delta desert desk "
        "diamond dinner dinosaur dock dolphin donkey door dove dragon dragonfly drawer dream drum duck dune eagle early "
        "earth easel echo eel elbow elm ember emerald engine falcon farm feather fern ferry fiddle field fig finch fire "
        "firefly fish flag flame flamingo flute foam fog forest fork fossil fox frame fresh frog frost fruit galaxy "
        "garden garlic gate gazelle gecko gem giant ginger giraffe glacier glass globe glove goat gold goose grape "
        "grass gravel green grove guitar gull hammer hamster harbor harp hat hawk hazel heart hedge helmet hero heron "
        "hiking hill hippo honey hoop horse hotel house husky ice igloo iguana indigo iris iron island ivory ivy jacket "
        "jade jaguar jam jar jazz jelly jellyfish jewel jolly juice jungle kayak kernel kettle key king kite kitten "
        "kiwi koala ladder ladybug lagoon lake lamb lamp lantern lark laser lava lawn leaf lemon lens leopard letter "
        "lily lime linen lion lizard llama lobster lodge lotus lucky lunar lunch magic magnet manatee mango maple "
        "marble market meadow melon metal meteor milk mill mint mirror mist mitten modern monkey moon moose morning "
        "mosaic moss moth motor mountain mouse muffin mug museum music narwhal nectar needle nest night noble noodle "
        "noon north nova nut oak oasis ocean octopus olive onion opal orange orbit orca orchid oriole ostrich otter owl "
        "oyster paddle page paint palace palm pancake panda panther paper parade parrot pasta peach peacock peanut pear "
        "pearl pebble pecan pelican pencil penguin pepper piano pickle picnic pig pigeon pillow pilot pine pink pizza "
        "planet plaza plum pocket polar pond pony poppy potato prairie pretzel prism puffin pumpkin puppy purple puzzle "
        "quail quartz queen quiet quilt rabbit raccoon radar radio rain rainbow raven red reef rhino ribbon rice river "
        "road robin rocket rose ruby ruler saddle sail salad salmon salt sand sapphire scallop scarf school scooter "
        "seahorse seal season seed shadow shark sheep shell ship shore shrimp silk silver singer sky sled slipper smile "
        "snail snow soap sock sofa solar soup south spark sparrow spice spider spoon spring spruce square squid star "
        "starfish steam stone storm stove straw stream street sugar summer sun sunny sunrise sunset sushi swan sweater "
        "swift table tango taxi tea teal tent thunder tiger toast tofu tomato topaz torch toucan tower toy tractor "
        "train tree trumpet tulip tuna tunnel turtle tuxedo twig umbrella unicorn valley vanilla velvet violet violin "
        "volcano waffle wagon walnut walrus wave west whale wheat wheel whistle white willow wind window winter wolf "
        "wood wool wren yacht yarn yellow yodel yogurt zebra zero zinc zoo "),
    "fr": (
        "abeille abri abricot accord acier agneau aigle aiguille aile aimant album algue allee alpage amande ambre ami "
        "amiral ananas ancre angle angora anis anneau antenne aquarium arbre arbuste arc arche archer ardoise argent "
        "argile arome arrosoir artichaut astre atelier atlas aube auberge automne avion avocat avoine avril azalee azur "
        "badge bague baguette baie balade balcon baleine balle ballon bambou banane banc bande banjo banquise barbe "
        "barque basilic bassin bassine bateau baton baume bayou beignet belette berceau berger beurre biche bijou bille "
        "biscuit bison bivouac blanc blason bleu bleuet bobine bocage bocal bois boite bol bolide bonbon bonnet bonsai "
        "bord bosquet botte bouche bouee bougie boulanger bouleau bouquet bourgeon boussole bouteille bouton branche "
        "brebis brindille brioche brique brise brosse bruine brume buffle buisson bulle bureau cabane cacao cachalot "
        "cactus cadeau cadre cafe cahier caillou calice calme camelia camion campagne canal canard canne canneberge "
        "canoe canyon cape capitaine capuche caramel caravane carillon carnet carotte cartable carte cascade casque "
        "castor cedre cerceau cerf cerise chaise chalet champ chanson chapeau charbon chat chateau chaton chemin chene "
        "chenille cheval chevre chien chocolat chouette ciel cigale cigogne cinema cirque citron citronnier citrouille "
        "clairiere clarinette classe clef clementine cloche clown cobalt coccinelle cocotte coeur coffre colibri "
        "colline colombe comete compas concert concombre confiture coquelicot coquille corail corde cormoran cornet "
        "costume coton couleur courgette coussin crabe craie crayon creme crepe criquet cristal crocus croissant cuivre "
        "cumin cyclone cygne dahlia datte dauphin delta dentelle desert diamant digue disque domino dragon drapeau dune "
        "echarpe eclair ecluse ecole ecorce ecran ecureuil edelweiss elan elephant email emeraude encre enigme epice "
        "epinard epine equipe escalier escargot etang ete etoffe etoile fable facteur faisan fanfare faucon fenetre fer "
        "ferme feu feuille figue flamant flocon flute fontaine foret fougere fourmi fraise framboise frene frisson "
        "fromage fruit fusee galaxie galet gant gardon gare gateau gazelle gazon geant genet girafe glace glacier gland "
        "globe glycine goeland gomme gondole gorille gourde goutte grain graine grange granit grenier grenouille "
        "griffon grillon grive grotte guepe guitare hamac hamecon hamster hareng harpe herbe heron hibou hirondelle "
        "homard horizon horloge hortensia hotel houx huile hutte igloo ile iris jacinthe jade jaguar jambon jardin "
        "jasmin jaune javelot jeton jeudi joie jongleur jonquille jouet journal jungle jupe kangourou kayak kimono kiwi "
        "koala lac lagune laine lama lampe lance lanterne lapin laser lavande legume lemur lentille lettre levure "
        "lezard libellule licorne lierre lilas lime lin lion livre lotus loup loutre lucarne luciole lumiere lune lupin "
        "luth lutin lynx macaron magie magnolia mai maison mandarine mangue manteau marbre marche marelle marin "
        "marmotte marron mascotte matin melodie melon menthe mesange meteo meteore miel mimosa minute miroir moineau "
        "montagne mouette moufle moulin mousse mouton muguet mur musee musique myrtille nacre nage narcisse navet "
        "navire nectar neige nid noisetier noisette noix nougat nuage oasis ocean ocre oiseau olive ombre ondee opale "
        "orage orange orchidee oreiller orge orque ortie otarie ouragan ours outil pagaie paille pain palmier palourde "
        "panda panier pantoufle paon papaye papier papillon parapluie parc passage pastel pastille patin pays peche "
        "pelican pelouse pendule perle perroquet peuplier phare piano pierre pieuvre pigeon pin pinceau pingouin pirate "
        "piscine pistache pivoine plage planete planeur plante plateau plume poire pois poisson poivre pollen pomme "
        "pompon pont porte poterie potiron poule poussin prairie praline prune puits pull pupitre puzzle quai quartz "
        "quiche radeau radis raisin rameau raquette ravioli rayon recif renard renne requin riviere robot rocher roi "
        "rose roseau rossignol rouge route ruban ruche ruisseau sable sabot safran salade sandale saphir sapin "
        "sarbacane sardine saumon sauterelle savon scooter secret seigle sel sequoia serpent serre sifflet singe sirop "
        "soja soleil sorbet sorciere sourire souris stylo sucre sureau tableau tambour tamtam tangerine tapir tapis "
        "tartine temps theiere thym tigre tilleul tipi tissu toboggan toile tomate tonnerre tortue toucan toupie tour "
        "tournesol train traineau trefle tresor tricot trompette trottinette truffe tuba tulipe tunnel vague valise "
        "vallee vanille vanneau vapeur velo velours vent verger vernis verre verveine violette violon voile voilier "
        "volcan wagon yack yaourt zebre zeste "),
}
TEXTES = {
    "en": {
        "app_sous": "Unique codes, truly random. Everything stays on this computer.",
        "preset_digits": "Digits",
        "preset_promo": "Promo code",
        "preset_licence": "License key",
        "preset_pin": "PIN code",
        "preset_alnum": "Letters + digits",
        "preset_memorable": "Memorable",
        "preset_ticket": "QR ticket",
        "prefix": "Prefix",
        "separator": "Separator",
        "length": "Length",
        "words": "Words",
        "pattern": "Pattern",
        "sep_none": "none",
        "sep_space": "space",
        "example": "Example:",
        "characters": "Characters",
        "type_digits": "Digits",
        "type_letters": "Letters",
        "type_alnum": "Letters + digits",
        "how_many": "How many",
        "generate": "Generate",
        "preparing": "Preparing…",
        "ready_start": "Ready. Pick a model, then click Generate.",
        "click_generate": "Click Generate.",
        "ready_one": "1 code ready. Click a code to copy it.",
        "ready_many": "{n} codes ready. Click a code to copy it.",
        "copy_all": "Copy all",
        "save": "Save",
        "save_txt": "Text file (.txt)",
        "save_csv": "Excel file (.csv)",
        "save_zip": "All QR codes in a .zip",
        "options": "Options",
        "details": "Details",
        "copied": "Copied! {code}",
        "copied_all": "Copied! ({n} codes)",
        "nothing_copy": "Nothing to copy: click Generate first.",
        "nothing_save": "Nothing to save: click Generate first.",
        "saved": "Saved: {file}",
        "save_failed": "Could not save: {error}.",
        "file_text": "Text file",
        "file_csv": "CSV file",
        "file_zip": "ZIP archive",
        "file_png": "PNG image",
        "count_error": "How many codes: write a number between 1 and {max}.",
        "internal_error": "Small internal problem ({name}): try again.",
        "effects": "Effects",
        "eff_full": "Full",
        "eff_light": "Light",
        "eff_none": "None",
        "effects_forced": "Disabled by --no-effects or CHAOSDIGITS_EFFECTS=off.",
        "effects_reduced": "Reduced motion: your system asks for less movement.",
        "effects_auto_light": "Effects switched to Light to stay smooth.",
        "uncheck_all": "Uncheck all",
        "recommended": "Recommended",
        "check_all": "Check all",
        "sources": "Randomness sources",
        "harvesting": "Harvesting…",
        "waiting": "· waiting",
        "disabled": "— off",
        "reading": "reading…",
        "status_ok": "OK",
        "status_fail": "Failed",
        "last_harvest": "Last harvest: {ok} OK / {fail} failed out of {total} sources · seed of {bytes} ASCII bytes (all < 128: {ascii}) + os.urandom",
        "yes": "yes",
        "no": "no",
        "web_summary": "{system}: {ok} OK / {fail} failed out of {total} sources, seed of {bytes} ASCII bytes + os.urandom.",
        "server_stopped": "Server stopped: start python chaosdigits.py --web again.",
        "opt_filter": "Filter embarrassing words",
        "opt_check": "Add a check character",
        "opt_unique": "Never repeat a code already given",
        "clear_registry": "Clear the registry",
        "confirm_clear": "Clear the registry? Codes already given could then come back.",
        "registry_cleared": "Registry cleared.",
        "registry_count": "{n} codes in the registry",
        "start_at": "Start at",
        "verify": "Check a code",
        "valid": "✅ valid",
        "invalid": "❌ invalid",
        "custom_pattern": "Custom pattern (X and #)",
        "simple_fields": "Back to simple fields",
        "custom_hint": "X = random character, # = number",
        "qr": "QR",
        "qr_title": "QR code",
        "save_png": "Save as PNG",
        "close": "Close",
        "language": "Language",
        "font_missing": "No font for {language} on this computer: the interface stays in English.",
        "csv_numero": "number",
        "csv_code": "code",
        "csv_date": "date and time",
        "err_motif_type": "The pattern must be text, for example \"EKL-XXXX\".",
        "err_alphabet": "Unknown alphabet: choose \"chiffres\" (digits), \"lettres\" (letters) or \"alnum\".",
        "err_no_x": "Pattern without X: add at least one X.",
        "err_n_type": "The number of codes must be a whole number, for example 50.",
        "err_n_min": "The number of codes must be at least 1.",
        "err_short": "Pattern too short for that many codes: add more X.",
        "err_full": "Not enough free combinations left for this pattern: add more X or clear the registry.",
        "err_start": "The start number must be a whole number, 0 or more.",
        "err_words": "Memorable codes use 2 or 3 words.",
        "err_lang": "Unknown language: choose among {langues}.",
        "err_qr_long": "Too long for a QR code (213 bytes at most).",
        "err_registry": "Cannot open the registry {chemin} ({erreur}).",
        "web_bad_host": "Address refused: open ChaosDigits with the address shown.",
        "web_not_found": "Page not found.",
        "web_json_type": "Send JSON (Content-Type: application/json).",
        "web_too_big": "Empty or too large request.",
        "web_bad_json": "Invalid JSON.",
        "web_max": "At most {max} codes at once here (the command line has no limit).",
        "web_url": "ChaosDigits Web: {url}",
        "web_opened": "Browser opened.",
        "web_copy": "Copy this address into your browser.",
        "web_stop": "Ctrl+C to stop.",
        "web_stopped": "Server stopped.",
        "web_listen": "Cannot listen on {host}:{port} ({error}): choose another port with --port.",
        "web_warning": "Warning: with --host {host}, any machine on the network can open this page and generate codes, without a password. Only use it on a trusted network.",
        "cli_error": "Error: {message}",
        "cli_help_hint": "Help: chaosdigits --help",
        "cli_description": "Generates unique codes: each X of the pattern becomes a random character, each # a number.",
        "cli_examples": "Examples:",
        "cli_no_install": "Without installing: python chaosdigits.py instead of chaosdigits.",
        "cli_h_pattern": "pattern, for example \"EKL-XXXX\" (X = random character, # = number)",
        "cli_h_n": "number of codes (default: 1)",
        "cli_h_alphabet": "chiffres, lettres or alnum (default: alnum)",
        "cli_h_json": "output as a JSON list",
        "cli_h_csv": "output as CSV (number, code, date and time)",
        "cli_h_output": "write to a file instead of the screen",
        "cli_h_lang": "language of the messages: {langues} (default: en)",
        "cli_h_no_filter": "do not filter embarrassing words",
        "cli_h_check": "add a check character at the end of each code",
        "cli_h_verify": "check the check character of a code (exit code 0 if valid, 1 if not)",
        "cli_h_registry": "never give the same code twice (default file in your user folder)",
        "cli_h_start": "first number for # (default: 1)",
        "cli_h_memorable": "memorable codes like blue-tiger-4821 (the pattern becomes an optional prefix)",
        "cli_h_words": "words in memorable codes: 2 or 3 (default: 2)",
        "cli_h_qr": "also write one QR code (PNG) per code into this folder",
        "cli_h_web": "open the interface in the browser (local server)",
        "cli_h_port": "port of --web mode (default: 8765 or a free port)",
        "cli_h_host": "listening address of --web mode (default: 127.0.0.1, this computer only)",
        "cli_h_no_browser": "do not open the browser, only show the address",
        "cli_h_no_effects": "no animation (like CHAOSDIGITS_EFFECTS=off)",
        "cli_h_diagnostic": "test each randomness source and show the summary",
        "cli_h_help": "show this help",
        "cli_ex_web": "local page in the browser (127.0.0.1)",
        "cli_ex_diagnostic": "state of each randomness source",
        "cli_missing": "pattern missing, for example: chaosdigits \"EKL-XXXX\" -n 10",
        "cli_not_int": "\"{value}\" is not a whole number",
        "cli_bad_port": "invalid port \"{value}\", choose between 1 and 65535",
        "cli_bad_alphabet": "unknown alphabet \"{value}\", choose chiffres, lettres or alnum",
        "cli_write_error": "cannot write {file} ({error}).",
        "cli_qr_written": "{n} QR codes written to {folder}",
        "cli_valid": "valid",
        "cli_invalid": "invalid",
        "diag_title": "ChaosDigits — diagnostic of the {n} sources ({system})",
        "diag_failed": "FAILED",
        "diag_summary": "Summary: {ok} OK / {fail} failed out of {total} sources in {s} s (os.urandom is always added)",
        "diag_seed": "ASCII seed: {n} bytes, all < 128: {ascii}",
        "diag_examples": "Examples:",
        "launcher_cannot": "The ChaosDigits window cannot open: {reason}.",
        "launcher_install": "To get it: sudo apt install python3-tk  then  pip install customtkinter",
        "launcher_without": "Without a window: python chaosdigits.py --web (in the browser) or python chaosdigits.py \"EKL-XXXX\" -n 10",
        "reason_no_screen": "no screen detected",
        "reason_no_tk": "tkinter is not installed",
        "reason_no_ctk": "customtkinter is not installed",
        "reason_refused": "the screen refuses the connection",
        "cat_cpu": "Processor & System",
        "cat_mem": "Processes & Memory",
        "cat_hor": "Clocks",
        "cat_aff": "Windows & Display",
        "cat_per": "Keyboard, Mouse & Devices",
        "cat_fic": "Files & Environment",
        "cat_res": "Network & Hardware",
        "src_cpu_temp": "CPU temperature",
        "src_interruptions": "Hardware interrupts",
        "src_uptime": "Windows uptime",
        "src_evenements": "Event Viewer",
        "src_jitter": "CPU jitter",
        "src_systeme": "Disk/RAM/Battery",
        "src_processus_threads": "Active processes and threads",
        "src_fautes_page": "Page faults (RAM)",
        "src_session_adresses": "Session ID + Python addresses",
        "src_collisions_threads": "Python thread collisions",
        "src_pile_gc": "Call stack + garbage collector",
        "src_hpet": "High-frequency counter (HPET)",
        "src_drift": "Clock drift",
        "src_fenetres": "Window positions/sizes",
        "src_couleurs_fond": "System colors + wallpaper",
        "src_pixel_curseur": "Pixels under the cursor (shadow/transparency)",
        "src_pixels": "Screen pixels",
        "src_luminosite": "Brightness",
        "src_souris": "Mouse (5 s history)",
        "src_clavier": "Keyboard (Caps/Num Lock, idle time)",
        "src_precision_molette": "Pointer precision + wheel",
        "src_usb": "USB devices",
        "src_bt_batterie": "Bluetooth battery (mouse/headset)",
        "src_micro": "Microphone electrical noise",
        "src_audio": "Windows audio",
        "src_presse_papier": "Clipboard (metadata only)",
        "src_temp_fichiers": "Temp folder files",
        "src_env_bruit": "Environment variables",
        "src_disque_latence": "Disk write latency",
        "src_reseau": "Network/Wi-Fi",
        "src_nic_meteo": "Network card micro-weather",
        "src_ip_arp": "Local IP + ARP table",
        "src_materiel": "Hardware makes and models",
        "src_proc_stat": "Interrupts and context switches (/proc/stat)",
        "src_proc_interrupts": "Interrupts per line (/proc/interrupts)",
        "src_loadavg": "Load average (/proc/loadavg)",
        "src_uptime_linux": "Time since boot (/proc/uptime)",
        "src_schedstat": "Scheduler (/proc/schedstat)",
        "src_pression": "CPU/RAM/disk pressure (/proc/pressure)",
        "src_thermique": "Temperature (/sys/class/thermal)",
        "src_entropie_noyau": "Kernel entropy (entropy_avail)",
        "src_meminfo": "Memory (/proc/meminfo)",
        "src_vmstat": "Page faults (/proc/vmstat)",
        "src_usb_linux": "USB devices (/sys/bus/usb)",
        "src_alimentation": "Battery and mains (/sys/class/power_supply)",
        "src_diskstats": "Disk activity (/proc/diskstats)",
        "src_net_dev": "Network bytes, drops and errors (/proc/net/dev)",
        "src_arp_linux": "Local IP + ARP table (/proc/net/arp)",
        "src_materiel_linux": "Hardware (/sys/class/dmi/id, /proc/cpuinfo)",
    },
    "fr": {
        "app_sous": "Des codes uniques, vraiment aléatoires. Tout reste sur cet ordinateur.",
        "preset_digits": "Chiffres",
        "preset_promo": "Code promo",
        "preset_licence": "Clé de licence",
        "preset_pin": "Code PIN",
        "preset_alnum": "Lettres + chiffres",
        "preset_memorable": "Mémorisable",
        "preset_ticket": "Billet QR",
        "prefix": "Préfixe",
        "separator": "Séparateur",
        "length": "Longueur",
        "words": "Mots",
        "pattern": "Motif",
        "sep_none": "aucun",
        "sep_space": "espace",
        "example": "Exemple :",
        "characters": "Caractères",
        "type_digits": "Chiffres",
        "type_letters": "Lettres",
        "type_alnum": "Lettres + chiffres",
        "how_many": "Combien",
        "generate": "Générer",
        "preparing": "Préparation…",
        "ready_start": "Prêt. Choisis un modèle puis clique sur Générer.",
        "click_generate": "Clique sur Générer.",
        "ready_one": "1 code prêt. Clique sur un code pour le copier.",
        "ready_many": "{n} codes prêts. Clique sur un code pour le copier.",
        "copy_all": "Tout copier",
        "save": "Enregistrer",
        "save_txt": "Fichier texte (.txt)",
        "save_csv": "Fichier Excel (.csv)",
        "save_zip": "Tous les QR en .zip",
        "options": "Options",
        "details": "Détails",
        "copied": "Copié ! {code}",
        "copied_all": "Copié ! ({n} codes)",
        "nothing_copy": "Rien à copier : clique d'abord sur Générer.",
        "nothing_save": "Rien à enregistrer : clique d'abord sur Générer.",
        "saved": "Enregistré : {file}",
        "save_failed": "Impossible d'enregistrer : {error}.",
        "file_text": "Fichier texte",
        "file_csv": "Fichier CSV",
        "file_zip": "Archive ZIP",
        "file_png": "Image PNG",
        "count_error": "Combien de codes : écris un nombre entre 1 et {max}.",
        "internal_error": "Petit souci interne ({name}) : réessaie.",
        "effects": "Effets",
        "eff_full": "Complets",
        "eff_light": "Légers",
        "eff_none": "Aucun",
        "effects_forced": "Désactivés par --no-effects ou CHAOSDIGITS_EFFECTS=off.",
        "effects_reduced": "Animations réduites : ton système demande moins de mouvement.",
        "effects_auto_light": "Effets passés en Légers pour rester fluide.",
        "uncheck_all": "Tout décocher",
        "recommended": "Recommandé",
        "check_all": "Tout cocher",
        "sources": "Sources de hasard",
        "harvesting": "Récolte en cours…",
        "waiting": "· en attente",
        "disabled": "— désactivée",
        "reading": "lecture…",
        "status_ok": "OK",
        "status_fail": "Échec",
        "last_harvest": "Dernière récolte : {ok} OK / {fail} échec(s) sur {total} sources · graine de {bytes} octets ASCII (tous < 128 : {ascii}) + os.urandom",
        "yes": "oui",
        "no": "non",
        "web_summary": "{system} : {ok} OK / {fail} échec(s) sur {total} sources, graine de {bytes} octets ASCII + os.urandom.",
        "server_stopped": "Serveur arrêté : relance python chaosdigits.py --web.",
        "opt_filter": "Filtrer les mots gênants",
        "opt_check": "Ajouter un caractère de contrôle",
        "opt_unique": "Ne jamais répéter un code déjà donné",
        "clear_registry": "Vider le registre",
        "confirm_clear": "Vider le registre ? Des codes déjà donnés pourront alors revenir.",
        "registry_cleared": "Registre vidé.",
        "registry_count": "{n} codes dans le registre",
        "start_at": "Commencer à",
        "verify": "Vérifier un code",
        "valid": "✅ valide",
        "invalid": "❌ invalide",
        "custom_pattern": "Motif personnalisé (X et #)",
        "simple_fields": "Revenir aux champs simples",
        "custom_hint": "X = caractère aléatoire, # = numéro",
        "qr": "QR",
        "qr_title": "QR code",
        "save_png": "Enregistrer en PNG",
        "close": "Fermer",
        "language": "Langue",
        "font_missing": "Pas de police pour {language} sur cet ordinateur : l'interface reste en anglais.",
        "csv_numero": "numéro",
        "csv_code": "code",
        "csv_date": "date et heure",
        "err_motif_type": "Le motif doit être un texte, par exemple \"EKL-XXXX\".",
        "err_alphabet": "Alphabet inconnu : choisis \"chiffres\", \"lettres\" ou \"alnum\".",
        "err_no_x": "Motif sans X : ajoute au moins un X.",
        "err_n_type": "Le nombre de codes doit être un entier, par exemple 50.",
        "err_n_min": "Le nombre de codes doit être au moins 1.",
        "err_short": "Motif trop court pour autant de codes : ajoute des X.",
        "err_full": "Plus assez de combinaisons libres pour ce motif : ajoute des X ou vide le registre.",
        "err_start": "Le numéro de départ doit être un entier, 0 ou plus.",
        "err_words": "Les codes mémorisables ont 2 ou 3 mots.",
        "err_lang": "Langue inconnue : choisis parmi {langues}.",
        "err_qr_long": "Trop long pour un QR code (213 octets au maximum).",
        "err_registry": "Impossible d'ouvrir le registre {chemin} ({erreur}).",
        "web_bad_host": "Adresse refusée : ouvre ChaosDigits avec l'adresse affichée.",
        "web_not_found": "Page introuvable.",
        "web_json_type": "Envoie du JSON (Content-Type: application/json).",
        "web_too_big": "Requête vide ou trop grande.",
        "web_bad_json": "JSON invalide.",
        "web_max": "Au maximum {max} codes à la fois ici (la ligne de commande n'a pas de limite).",
        "web_url": "ChaosDigits Web : {url}",
        "web_opened": "Navigateur ouvert.",
        "web_copy": "Copie cette adresse dans ton navigateur.",
        "web_stop": "Ctrl+C pour arrêter.",
        "web_stopped": "Serveur arrêté.",
        "web_listen": "Impossible d'écouter sur {host}:{port} ({error}) : choisis un autre port avec --port.",
        "web_warning": "Attention : avec --host {host}, n'importe quelle machine du réseau peut ouvrir cette page et générer des codes, sans mot de passe. Utilise-le seulement sur un réseau de confiance.",
        "cli_error": "Erreur : {message}",
        "cli_help_hint": "Aide : chaosdigits --help",
        "cli_description": "Génère des codes uniques : chaque X du motif devient un caractère aléatoire, chaque # un numéro.",
        "cli_examples": "Exemples :",
        "cli_no_install": "Sans installation : python chaosdigits.py au lieu de chaosdigits.",
        "cli_h_pattern": "motif, par exemple \"EKL-XXXX\" (X = caractère aléatoire, # = numéro)",
        "cli_h_n": "nombre de codes (défaut : 1)",
        "cli_h_alphabet": "chiffres, lettres ou alnum (défaut : alnum)",
        "cli_h_json": "sortie en liste JSON",
        "cli_h_csv": "sortie en CSV (numéro, code, date et heure)",
        "cli_h_output": "écrit dans un fichier au lieu de l'écran",
        "cli_h_lang": "langue des messages : {langues} (défaut : en)",
        "cli_h_no_filter": "ne filtre pas les mots gênants",
        "cli_h_check": "ajoute un caractère de contrôle à la fin de chaque code",
        "cli_h_verify": "vérifie le caractère de contrôle d'un code (code de sortie 0 si valide, 1 sinon)",
        "cli_h_registry": "ne donne jamais deux fois le même code (fichier par défaut dans ton dossier utilisateur)",
        "cli_h_start": "premier numéro pour # (défaut : 1)",
        "cli_h_memorable": "codes mémorisables comme bleu-tigre-4821 (le motif devient un préfixe facultatif)",
        "cli_h_words": "mots des codes mémorisables : 2 ou 3 (défaut : 2)",
        "cli_h_qr": "écrit aussi un QR code (PNG) par code dans ce dossier",
        "cli_h_web": "ouvre l'interface dans le navigateur (serveur local)",
        "cli_h_port": "port du mode --web (défaut : 8765 ou un port libre)",
        "cli_h_host": "adresse d'écoute du mode --web (défaut : 127.0.0.1, cet ordinateur seulement)",
        "cli_h_no_browser": "n'ouvre pas le navigateur, affiche seulement l'adresse",
        "cli_h_no_effects": "sans animation (comme CHAOSDIGITS_EFFECTS=off)",
        "cli_h_diagnostic": "teste chaque source de hasard et affiche le bilan",
        "cli_h_help": "affiche cette aide",
        "cli_ex_web": "page locale dans le navigateur (127.0.0.1)",
        "cli_ex_diagnostic": "état de chaque source de hasard",
        "cli_missing": "motif manquant, par exemple : chaosdigits \"EKL-XXXX\" -n 10",
        "cli_not_int": "« {value} » n'est pas un nombre entier",
        "cli_bad_port": "port « {value} » invalide, choisis entre 1 et 65535",
        "cli_bad_alphabet": "alphabet « {value} » inconnu, choisis chiffres, lettres ou alnum",
        "cli_write_error": "impossible d'écrire {file} ({error}).",
        "cli_qr_written": "{n} QR codes écrits dans {folder}",
        "cli_valid": "valide",
        "cli_invalid": "invalide",
        "diag_title": "ChaosDigits — diagnostic des {n} sources ({system})",
        "diag_failed": "ÉCHEC",
        "diag_summary": "Bilan : {ok} OK / {fail} échec(s) sur {total} sources en {s} s (os.urandom est toujours ajouté)",
        "diag_seed": "Graine ASCII : {n} octets, tous < 128 : {ascii}",
        "diag_examples": "Exemples :",
        "launcher_cannot": "La fenêtre ChaosDigits ne peut pas s'ouvrir : {reason}.",
        "launcher_install": "Pour l'avoir : sudo apt install python3-tk  puis  pip install customtkinter",
        "launcher_without": "Sans fenêtre : python chaosdigits.py --web (dans le navigateur) ou python chaosdigits.py \"EKL-XXXX\" -n 10",
        "reason_no_screen": "aucun écran détecté",
        "reason_no_tk": "tkinter n'est pas installé",
        "reason_no_ctk": "customtkinter n'est pas installé",
        "reason_refused": "l'écran refuse la connexion",
        "cat_cpu": "Processeur & Système",
        "cat_mem": "Processus & Mémoire",
        "cat_hor": "Horloges",
        "cat_aff": "Fenêtres & Affichage",
        "cat_per": "Clavier, Souris & Périphériques",
        "cat_fic": "Fichiers & Environnement",
        "cat_res": "Réseau & Matériel",
        "src_cpu_temp": "Température du CPU",
        "src_interruptions": "Interruptions matérielles",
        "src_uptime": "Uptime Windows",
        "src_evenements": "Observateur d'événements",
        "src_jitter": "CPU Jitter",
        "src_systeme": "Disque/RAM/Batterie",
        "src_processus_threads": "Processus et threads actifs",
        "src_fautes_page": "Fautes de page (RAM)",
        "src_session_adresses": "ID de session + adresses Python",
        "src_collisions_threads": "Collisions de threads Python",
        "src_pile_gc": "Pile d'appels + ramasse-miettes",
        "src_hpet": "Compteur haute fréquence (HPET)",
        "src_drift": "Dérive des horloges (Clock Drift)",
        "src_fenetres": "Position/taille des fenêtres",
        "src_couleurs_fond": "Couleurs système + fond d'écran",
        "src_pixel_curseur": "Pixels sous le curseur (ombre/transparence)",
        "src_pixels": "Pixels écran",
        "src_luminosite": "Luminosité",
        "src_souris": "Souris (historique 5 s)",
        "src_clavier": "Clavier (Verr Maj/Num, inactivité)",
        "src_precision_molette": "Précision curseur + molette",
        "src_usb": "Périphériques USB",
        "src_bt_batterie": "Batterie Bluetooth (souris/casque)",
        "src_micro": "Bruit électrique du micro",
        "src_audio": "Audio Windows",
        "src_presse_papier": "Presse-papier (métadonnées seules)",
        "src_temp_fichiers": "Fichiers du dossier Temp",
        "src_env_bruit": "Variables d'environnement",
        "src_disque_latence": "Latence d'écriture du disque",
        "src_reseau": "Réseau/Wi-Fi",
        "src_nic_meteo": "Micro-météo carte réseau",
        "src_ip_arp": "IP locale + table ARP",
        "src_materiel": "Marques et modèles du matériel",
        "src_proc_stat": "Interruptions et contextes (/proc/stat)",
        "src_proc_interrupts": "Interruptions par ligne (/proc/interrupts)",
        "src_loadavg": "Charge moyenne (/proc/loadavg)",
        "src_uptime_linux": "Temps allumé (/proc/uptime)",
        "src_schedstat": "Ordonnanceur (/proc/schedstat)",
        "src_pression": "Pression CPU/RAM/disque (/proc/pressure)",
        "src_thermique": "Température (/sys/class/thermal)",
        "src_entropie_noyau": "Entropie du noyau (entropy_avail)",
        "src_meminfo": "Mémoire (/proc/meminfo)",
        "src_vmstat": "Fautes de page (/proc/vmstat)",
        "src_usb_linux": "Périphériques USB (/sys/bus/usb)",
        "src_alimentation": "Batterie et secteur (/sys/class/power_supply)",
        "src_diskstats": "Activité des disques (/proc/diskstats)",
        "src_net_dev": "Octets, pertes et erreurs réseau (/proc/net/dev)",
        "src_arp_linux": "IP locale + table ARP (/proc/net/arp)",
        "src_materiel_linux": "Matériel (/sys/class/dmi/id, /proc/cpuinfo)",
    },
}


if __name__ == "__main__":
    sys.exit(main())
