# -*- coding: utf-8 -*-
import argparse
import base64
import csv
import ctypes
import ctypes.wintypes as wt
import gc
import io
import json
import math
import os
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

    def __init__(self, ps=None, souris=None, pos=None, molette=None, touches=None):
        self.ps = ps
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


def lire_ip_arp(ctx):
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


CAT_CPU = "Processeur & Système"
CAT_MEM = "Processus & Mémoire"
CAT_HOR = "Horloges"
CAT_AFF = "Fenêtres & Affichage"
CAT_PER = "Clavier, Souris & Périphériques"
CAT_FIC = "Fichiers & Environnement"
CAT_RES = "Réseau & Matériel"
CATEGORIES = [CAT_CPU, CAT_MEM, CAT_HOR, CAT_AFF, CAT_PER, CAT_FIC, CAT_RES]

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
    t0 = time.perf_counter()
    try:
        valeurs, resume = source[4](ctx)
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
PROFIL_RAPIDE = ["jitter", "hpet", "uptime", "processus_threads", "session_adresses",
                 "systeme", "fenetres", "souris", "clavier"]
TOURS_CHAUFFE = 1500


def recolter(cles=PROFIL_RECOMMANDE, ctx=None, rappel=None):
    ctx = ctx or Contexte()
    selection = sorted((s for s in SOURCES if s[0] in cles), key=lambda s: s[0] in SOURCES_PS)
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
            self.ensemencer(recolter(PROFIL_RAPIDE)[0])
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


def diagnostic():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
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
    _GENERATEUR.ensemencer(graine)
    print(f"\nBilan : {ok} OK / {len(resultats) - ok} échec(s) sur {len(resultats)} sources "
          f"en {time.perf_counter() - t0:.1f} s")
    print(f"Graine ASCII : {len(graine)} octets, tous < 128 : {all(b < 128 for b in graine)}")
    print(f"Exemples : {', '.join(codes('EKL-XXXX', 3))} ; {code('X' * 32, 'chiffres')}")


AIDE = """Exemples :
  chaosdigits "EKL-XXXX" -n 50
  chaosdigits "XXXXXX" -n 10 --alphabet chiffres
  chaosdigits "PROMO-XXXX-XXXX" -n 1000 --json -o codes.json

Sans installation : python chaosdigits.py au lieu de chaosdigits."""


class _Analyseur(argparse.ArgumentParser):

    def error(self, message):
        self.exit(1, f"Erreur : {message}\nAide : chaosdigits --help\n")


def _nombre(texte):
    try:
        return int(texte)
    except ValueError:
        raise argparse.ArgumentTypeError(f"« {texte} » n'est pas un nombre entier") from None


def _alphabet(texte):
    if texte not in ALPHABETS:
        raise argparse.ArgumentTypeError(f"alphabet « {texte} » inconnu, choisis chiffres, lettres ou alnum")
    return texte


def main(argv=None):
    p = _Analyseur(prog="chaosdigits", add_help=False, formatter_class=argparse.RawDescriptionHelpFormatter,
                   usage='chaosdigits "MOTIF" [-n NOMBRE] [--alphabet chiffres|lettres|alnum] '
                         '[--json | --csv] [-o FICHIER]',
                   description="Génère des codes uniques : chaque X du motif devient un caractère aléatoire.",
                   epilog=AIDE)
    p.add_argument("motif", nargs="?", help='motif, par exemple "EKL-XXXX"')
    p.add_argument("-n", "--nombre", type=_nombre, default=1, help="nombre de codes (défaut : 1)")
    p.add_argument("--alphabet", type=_alphabet, default="alnum", help="chiffres, lettres ou alnum (défaut : alnum)")
    f = p.add_mutually_exclusive_group()
    f.add_argument("--json", action="store_true", help="sortie en liste JSON")
    f.add_argument("--csv", action="store_true", help="sortie en CSV (colonne « code »)")
    p.add_argument("-o", "--sortie", metavar="FICHIER", help="écrit dans un fichier au lieu de l'écran")
    p.add_argument("-h", "--help", action="help", help="affiche cette aide")
    args = p.parse_args(argv)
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
    try:
        sys.stdout.write(texte)
        sys.stdout.flush()
    except UnicodeEncodeError:
        sys.stdout.buffer.write(texte.encode("utf-8"))
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    return 0


if __name__ == "__main__":
    sys.exit(main())
