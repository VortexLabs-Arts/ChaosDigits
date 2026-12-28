# -*- coding: utf-8 -*-
import base64
import ctypes
import ctypes.wintypes as wt
import glob
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time

from .chaos import f_splitmix64
from .sensors_common import (CAT_AFF, CAT_CPU, CAT_FIC, CAT_HOR, CAT_MEM, CAT_PER, CAT_RES, M64, lire_collisions_threads,
                             lire_disque_latence, lire_drift, lire_env_bruit, lire_jitter, lire_pile_gc, lire_souris,
                             lire_temp_fichiers, _ip_locale)

try:
    import winreg
except ImportError:
    winreg = None


CREATE_NO_WINDOW = 0x08000000


def position_curseur():
    pt = wt.POINT()
    if not _win().user32.GetCursorPos(ctypes.byref(pt)):
        raise OSError("GetCursorPos a échoué")
    return pt.x, pt.y


def _win():
    if sys.platform != "win32":
        raise OSError("Windows requis")
    return ctypes.windll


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
            powershell = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                                      "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
            r = subprocess.run(
                [powershell, "-NoProfile", "-NonInteractive", "-EncodedCommand", encode],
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
SOURCES_PS = {"cpu_temp", "interruptions", "fautes_page", "luminosite", "usb", "bt_batterie", "materiel"}
