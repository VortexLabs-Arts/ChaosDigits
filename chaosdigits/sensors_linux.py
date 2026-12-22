# -*- coding: utf-8 -*-
import glob
import os
import re
import time

from .sensors_common import CAT_CPU, CAT_FIC, CAT_MEM, CAT_PER, CAT_RES, SOURCE_SOURIS, _ip_locale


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
    SOURCE_SOURIS,
    ("usb_linux", CAT_PER, "src_usb_linux", lire_usb_linux),
    ("alimentation", CAT_PER, "src_alimentation", lire_alimentation),
    ("diskstats", CAT_FIC, "src_diskstats", lire_diskstats),
    ("net_dev", CAT_RES, "src_net_dev", lire_net_dev),
    ("arp_linux", CAT_RES, "src_arp_linux", lire_arp_linux),
    ("materiel_linux", CAT_RES, "src_materiel_linux", lire_materiel_linux),
]
