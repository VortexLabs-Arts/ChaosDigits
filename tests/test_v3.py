# -*- coding: utf-8 -*-
import ast
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, RACINE)
import shintmikuji as cd  # noqa: E402
from shintmikuji import chaos, web  # noqa: E402
from shintmikuji.sensors_common import Contexte, executer_source, horloges_de_base  # noqa: E402
from shintmikuji.sensors_linux import SOURCES_LINUX  # noqa: E402
from shintmikuji.ui.theme import PRESETS, effets_forces  # noqa: E402

SCRIPT = os.path.join(RACINE, "shintmikuji.py")
MAIN = os.path.join(RACINE, "main.py")
LINUX = {s[0]: s for s in SOURCES_LINUX}

FAUX = {
    "proc/stat": "cpu  4705 356 584 3699 23 23 0 0 0 0\ncpu0 1393 32 287 1837 11 6 0 0 0 0\n"
                 "intr 114930548 113199788 3 0 5 263 0 4\nctxt 1990473\nbtime 1062191376\n"
                 "processes 2915\nprocs_running 1\nprocs_blocked 0\n",
    "proc/interrupts": "           CPU0       CPU1\n  0:         38          0   IO-APIC   2-edge      timer\n"
                       "  1:          9          0   IO-APIC   1-edge      i8042\nNMI:          0          0   NMI\n",
    "proc/meminfo": "MemTotal:       16384000 kB\nMemFree:         1000000 kB\nMemAvailable:    8192000 kB\n"
                    "Buffers:          123456 kB\n",
    "proc/vmstat": "nr_free_pages 250000\npgfault 987654\npgmajfault 321\n",
    "proc/loadavg": "0.52 0.48 0.40 2/345 12345\n",
    "proc/uptime": "93784.25 180000.50\n",
    "proc/diskstats": "   8       0 sda 1200 30 45000 800 600 20 9000 400 0 900 1200 0 0 0 0\n"
                      "   8       1 sda1 1100 30 44000 790 590 20 8900 390 0 880 1180 0 0 0 0\n",
    "proc/net/dev": "Inter-|   Receive                                                |  Transmit\n"
                    " face |bytes    packets errs drop fifo frame compressed multicast|bytes    packets errs drop "
                    "fifo colls carrier compressed\n"
                    "    lo:  1000      10    0    0    0     0          0         0     1000      10    0    0"
                    "    0     0       0          0\n"
                    "  eth0: 555000    4000    2    7    0     0          0         0   222000    3000    1    3"
                    "    0     0       0          0\n",
    "proc/net/arp": "IP address       HW type     Flags       HW address            Mask     Device\n"
                    "192.168.1.1      0x1         0x2         aa:bb:cc:dd:ee:ff     *        eth0\n",
    "proc/sys/kernel/random/entropy_avail": "256\n",
    "proc/sys/kernel/random/poolsize": "256\n",
    "proc/schedstat": "version 15\ntimestamp 4295\ncpu0 0 0 0 0 0 0 7000000000 2000000 3000\n"
                      "cpu1 0 0 0 0 0 0 5000000000 1000000 2000\n",
    "proc/pressure/cpu": "some avg10=1.50 avg60=0.80 avg300=0.30 total=123456\n",
    "proc/pressure/memory": "some avg10=0.00 avg60=0.00 avg300=0.00 total=99\n"
                            "full avg10=0.00 avg60=0.00 avg300=0.00 total=12\n",
    "proc/cpuinfo": "processor\t: 0\nmodel name\t: Fake CPU 3000\ncpu MHz\t\t: 2995.123\n\n"
                    "processor\t: 1\nmodel name\t: Fake CPU 3000\ncpu MHz\t\t: 3001.456\n",
    "sys/class/thermal/thermal_zone0/type": "x86_pkg_temp\n",
    "sys/class/thermal/thermal_zone0/temp": "47000\n",
    "sys/class/power_supply/BAT0/type": "Battery\n",
    "sys/class/power_supply/BAT0/status": "Discharging\n",
    "sys/class/power_supply/BAT0/capacity": "81\n",
    "sys/class/power_supply/AC/type": "Mains\n",
    "sys/class/power_supply/AC/online": "0\n",
    "sys/bus/usb/devices/1-1/idVendor": "046d\n",
    "sys/bus/usb/devices/1-1/idProduct": "c52b\n",
    "sys/bus/usb/devices/1-1/product": "USB Receiver\n",
    "sys/bus/usb/devices/usb1/idVendor": "1d6b\n",
    "sys/class/dmi/id/sys_vendor": "Fabricant\n",
    "sys/class/dmi/id/product_name": "Portable 14\n",
}
ATTENDU = {
    "proc_stat": "1990473 changements de contexte, 114930548 interruptions",
    "proc_interrupts": "3 lignes d'interruptions, 47 au total",
    "meminfo": "RAM disponible 8000 Mo sur 16000 Mo",
    "vmstat": "987654 fautes de page (321 majeures)",
    "loadavg": "charge 0.52 / 0.48 / 0.40, 345 tâches",
    "uptime_linux": "allumé depuis 1 j 2 h 3 min",
    "diskstats": "2 périphériques bloc, 2300 lectures, 1190 écritures",
    "net_dev": "perdus 7 reçus / 3 envoyés, erreurs 2 / 1",
    "arp_linux": "1 entrées ARP",
    "entropie_noyau": "256 bits",
    "schedstat": "2 processeurs, 12000 ms",
    "pression": "cpu 1.50 %, memory 0.00 %",
    "thermique": "47.0 °C (x86_pkg_temp)",
    "alimentation": "secteur débranché, batterie 81 % (Discharging)",
    "usb_linux": "2 périphériques USB",
    "materiel_linux": "CPU: Fake CPU 3000 ; PC: Fabricant ; Modèle: Portable 14",
}


def faux_systeme(dossier, fichiers):
    for chemin, contenu in fichiers.items():
        complet = os.path.join(dossier, *chemin.split("/"))
        os.makedirs(os.path.dirname(complet), exist_ok=True)
        with open(complet, "w", encoding="utf-8") as f:
            f.write(contenu)


def lancer(*args, env=None, code=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", **(env or {}))
    commande = [sys.executable] + (["-c", code] if code else []) + list(args)
    return subprocess.run(commande, capture_output=True, text=True, encoding="utf-8", env=env, timeout=120,
                          cwd=RACINE)


def test_sources_linux_completes():
    with tempfile.TemporaryDirectory() as racine:
        faux_systeme(racine, FAUX)
        ctx = Contexte(racine=racine)
        for cle, attendu in ATTENDU.items():
            statut, valeurs, resume, _duree = executer_source(LINUX[cle], ctx)
            assert statut == "ok", (cle, resume)
            assert attendu in resume, (cle, resume)
            assert valeurs and all(b < 128 for b in chaos.donnees_ascii(valeurs)), cle


def test_sources_linux_absentes_ou_illisibles():
    with tempfile.TemporaryDirectory() as racine:
        ctx = Contexte(racine=racine)
        for cle in ATTENDU:
            statut, valeurs, resume, _duree = executer_source(LINUX[cle], ctx)
            assert statut == "echec" and valeurs == [] and resume, (cle, resume)
    with tempfile.TemporaryDirectory() as racine:
        illisibles = {chemin: "" for chemin in FAUX if chemin.startswith("proc/") and chemin.count("/") == 1}
        faux_systeme(racine, {chemin + "/x": "" for chemin in illisibles})
        ctx = Contexte(racine=racine)
        for cle in ("proc_stat", "proc_interrupts", "meminfo", "vmstat", "loadavg", "uptime_linux",
                    "diskstats", "schedstat"):
            statut, _valeurs, resume, _duree = executer_source(LINUX[cle], ctx)
            assert statut == "echec", (cle, resume)
    with tempfile.TemporaryDirectory() as racine:
        faux_systeme(racine, {chemin: "n'importe quoi\n\x00\xff" for chemin in FAUX})
        ctx = Contexte(racine=racine)
        for cle in ATTENDU:
            statut, _valeurs, resume, _duree = executer_source(LINUX[cle], ctx)
            assert statut in ("ok", "echec") and isinstance(resume, str), cle


def test_recolte_linux_sur_faux_systeme():
    with tempfile.TemporaryDirectory() as racine:
        faux_systeme(racine, FAUX)
        cles = list(ATTENDU)
        graine = chaos.construire_graine(horloges_de_base(),
                                      {c: executer_source(LINUX[c], Contexte(racine=racine)) for c in cles})
        assert len(graine) > 500 and all(b < 128 for b in graine)
        chaos.ensemencer(graine)
        assert len(set(cd.codes("XXXXXXXX", 200, mode="chaos"))) == 200


def test_python_38():
    noms = ["shintmikuji.py", "main.py"] + [os.path.join(dossier, f) for dossier in ("shintmikuji", "shintmikuji/ui")
                                            for f in os.listdir(os.path.join(RACINE, dossier)) if f.endswith(".py")]
    for nom in noms:
        with open(os.path.join(RACINE, nom), encoding="utf-8") as f:
            arbre = ast.parse(f.read(), filename=nom, feature_version=(3, 8))
        for noeud in ast.walk(arbre):
            assert not (isinstance(noeud, ast.BinOp) and isinstance(noeud.op, ast.BitOr)
                        and any(isinstance(c, ast.Name) and c.id in ("int", "str", "None", "list", "dict")
                                for c in (noeud.left, noeud.right))), nom
            if isinstance(noeud, ast.Subscript) and isinstance(noeud.value, ast.Name):
                assert noeud.value.id not in ("list", "dict", "tuple", "set", "type"), (nom, noeud.lineno)
            if isinstance(noeud, ast.Attribute):
                assert noeud.attr not in ("removeprefix", "removesuffix", "is_relative_to"), (nom, noeud.lineno)


def test_diagnostic():
    r = lancer(SCRIPT, "--diagnostic")
    assert r.returncode == 0 and "Traceback" not in r.stdout + r.stderr, r.stderr
    assert "Summary:" in r.stdout and "ASCII seed" in r.stdout and "Examples:" in r.stdout
    r = lancer(SCRIPT, "--diagnostic", "--lang", "fr")
    assert "Bilan :" in r.stdout and "Graine ASCII" in r.stdout and "Exemples :" in r.stdout
    assert "HMAC-DRBG" in r.stdout and "os.urandom(32)" in r.stdout
    r = lancer("-m", "shintmikuji", "--diagnostic")
    assert r.returncode == 0 and "Summary:" in r.stdout, r.stderr
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    r = subprocess.run([sys.executable, SCRIPT, "--diagnostic", "--lang", "ja"], capture_output=True, env=env, timeout=120)
    assert cd.texte("diag_mix", "ja") in r.stdout.decode("utf-8"), r.stdout[:200]
    code = ("import sys, runpy; sys.modules['customtkinter'] = None; sys.modules['tkinter'] = None; "
            "sys.argv = ['main.py', '--diagnostic']; runpy.run_path(r'%s', run_name='__main__')" % MAIN)
    r = lancer(code=code, env={"SHINTMIKUJI_LANG": "fr"})
    assert r.returncode == 0 and "Bilan :" in r.stdout and "Traceback" not in r.stderr, r.stderr


def test_main_sans_tkinter_ni_ecran():
    for bloque in ("tkinter", "customtkinter"):
        code = ("import sys, runpy; sys.modules[%r] = None; sys.argv = ['main.py']; "
                "runpy.run_path(r'%s', run_name='__main__')" % (bloque, MAIN))
        r = lancer(code=code, env={"DISPLAY": ":99", "SHINTMIKUJI_LANG": "fr"})
        assert r.returncode == 1 and "Traceback" not in r.stderr, r.stderr
        lignes = r.stderr.strip().splitlines()
        assert len(lignes) == 3 and "n'est pas installé" in lignes[0], lignes
        assert "sudo apt install python3-tk" in lignes[1] and "pip install customtkinter" in lignes[1]
        assert "--web" in lignes[2] and "python -m shintmikuji" in lignes[2]
    if sys.platform.startswith("linux"):
        env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
        env["SHINTMIKUJI_LANG"] = "en"
        r = subprocess.run([sys.executable, MAIN], capture_output=True, text=True, encoding="utf-8", env=env,
                           timeout=60)
        assert r.returncode == 1 and "no screen detected" in r.stderr and "Traceback" not in r.stderr, r.stderr


def test_effets():
    ancien = os.environ.pop("SHINTMIKUJI_EFFECTS", None)
    try:
        assert effets_forces() is None and effets_forces(True) == "aucun"
        for valeur in ("off", "OFF", "0", "non", "aucun", "none"):
            os.environ["SHINTMIKUJI_EFFECTS"] = valeur
            assert effets_forces() == "aucun", valeur
        os.environ["SHINTMIKUJI_EFFECTS"] = "on"
        assert effets_forces() is None
    finally:
        os.environ.pop("SHINTMIKUJI_EFFECTS", None)
        if ancien is not None:
            os.environ["SHINTMIKUJI_EFFECTS"] = ancien


def test_page_web_autonome():
    page = web.page_web().decode("utf-8")
    assert "https://" not in page and "http://" not in page and "@import" not in page
    assert "<script src" not in page and "<link" not in page and "url(" not in page
    assert "prefers-reduced-motion" in page and "#121416" in page and "#F6F7F8" in page and "/*CONFIG*/" not in page
    assert '"effets": "aucun"' in web.page_web("aucun").decode("utf-8")
    assert '"chaos": false' in page and '"distant": false' in page and '"chaos": true' in web.page_web(chaos=True).decode()
    assert '"chaos": false, "distant": true' in web.page_web(chaos=True, distant=True).decode()
    assert '"/api/' not in page.split("<script>")[1]
    for preset in PRESETS:
        assert preset[0] in page


def _demarrer_web(*args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    p = subprocess.Popen([sys.executable, "-m", "shintmikuji", "--web", "--no-browser", "--port", "0", *args],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env,
                         cwd=RACINE)
    ligne = p.stdout.readline()
    assert ligne.startswith("ShintMikuji Web: http://"), (ligne, p.stderr.read() if p.poll() is not None else "")
    return p, ligne.split(": ", 1)[1].strip()


def _arreter(p):
    p.terminate()
    p.wait(timeout=20)
    erreur = p.stderr.read()
    p.stdout.close()
    p.stderr.close()
    return erreur


def _requete(url, donnees=None, entetes=None, methode=None):
    corps = None if donnees is None else (donnees if isinstance(donnees, bytes) else json.dumps(donnees).encode())
    req = urllib.request.Request(url, data=corps, headers=entetes or {}, method=methode)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


def test_web():
    p, url = _demarrer_web()
    try:
        assert url.startswith("http://127.0.0.1:")
        statut, corps, entetes = _requete(url)
        assert statut == 200 and b"aquarium" in corps and "default-src 'none'" in entetes["Content-Security-Policy"]
        json_ = {"Content-Type": "application/json"}
        t0 = time.perf_counter()
        statut, corps, _ = _requete(url + "api/codes", {"motif": "EKL-XXXX", "n": 1000}, json_)
        assert statut == 200 and time.perf_counter() - t0 < 2
        liste = json.loads(corps)["codes"]
        assert len(liste) == 1000 and len(set(liste)) == 1000 and all(c.startswith("EKL-") for c in liste)
        statut, corps, _ = _requete(url + "api/codes", {"motif": "XXXXXX", "n": 5, "alphabet": "chiffres"}, json_)
        assert statut == 200 and all(c.isdigit() for c in json.loads(corps)["codes"])
        for demande, attendu in (({"motif": "EKL", "n": 1}, "add at least one X"),
                                 ({"motif": "X", "n": 1, "alphabet": "grec"}, "Unknown alphabet"),
                                 ({"motif": "EKL-XXXX", "n": 1001}, "At most 1000"),
                                 ({"motif": "XX", "n": 500, "alphabet": "chiffres"}, "add more X"),
                                 ({"motif": "XX", "n": 500, "alphabet": "chiffres", "lang": "fr"}, "ajoute des X")):
            statut, corps, _ = _requete(url + "api/codes", demande, json_)
            assert statut == 400 and attendu in json.loads(corps)["erreur"], (demande, corps)
        assert _requete(url + "api/codes", b"motif=X", {"Content-Type": "application/x-www-form-urlencoded"})[0] == 415
        for _ in range(60):
            assert _requete(url + "api/codes", b"x" * 60000, {"Content-Type": "text/plain"})[0] == 415
        assert _requete(url + "api/codes", b"x" * 3000000, json_)[0] == 413
        assert _requete(url + "api/codes", b"{pas du json", json_)[0] == 400
        assert _requete(url + "api/etat", entetes={"Host": "attaquant.example:80"})[0] == 421
        assert _requete(url + "inconnu")[0] == 404
        etat = json.loads(_requete(url + "api/etat")[1])
        assert etat == {"pret": False, "chaos_permis": True}
        statut, corps, _ = _requete(url + "api/codes", {"motif": "EKL-XXXX", "n": 20, "chaos": True}, json_)
        assert statut == 200 and len(set(json.loads(corps)["codes"])) == 20
        for _ in range(300):
            etat = json.loads(_requete(url + "api/etat?recolter=1")[1])
            if etat.get("pret"):
                break
            time.sleep(0.1)
        assert etat["pret"] and etat["total"] == len(chaos.profil_recommande()) and etat["ok"] >= 1
    finally:
        _arreter(p)


def test_web_host_refuse_sans_allow_remote():
    for hote in ("0.0.0.0", "192.168.1.20", "::", "localhost"):
        r = lancer("-m", "shintmikuji", "--web", "--no-browser", "--host", hote)
        assert r.returncode == 1 and r.stdout == "", r
        assert r.stderr.startswith("Error: --web only listens on 127.0.0.1") and "--allow-remote" in r.stderr, r.stderr
    r = lancer("-m", "shintmikuji", "--web", "--no-browser", "--host", "0.0.0.0", "--lang", "fr")
    assert r.returncode == 1 and "--web n'écoute que sur 127.0.0.1" in r.stderr, r.stderr


def test_web_allow_remote_exige_le_jeton():
    p, url = _demarrer_web("--host", "0.0.0.0", "--allow-remote", "--chaos")
    try:
        port, jeton = url.split(":")[2].split("/")[0], url.rstrip("/").rsplit("/", 1)[1]
        assert len(jeton) >= 32 and url.endswith("/" + jeton + "/"), url
        base = f"http://127.0.0.1:{port}/"
        json_ = {"Content-Type": "application/json"}
        for chemin in ("", "api/etat", "index.html", "x" * len(jeton) + "/", jeton[:-1] + "/", jeton.upper() + "/"):
            statut, corps, _ = _requete(base + chemin)
            assert statut == 403 and "secret token" in json.loads(corps)["erreur"], chemin
        assert _requete(base + "api/codes", {"motif": "EKL-XXXX"}, json_)[0] == 403
        assert _requete(base + jeton + "/")[0] == 200
        assert _requete(base + jeton + "/api/qr?code=AB")[0] == 200
        statut, corps, _ = _requete(base + jeton + "/api/codes", {"motif": "EKL-XXXX", "n": 3, "chaos": True}, json_)
        assert statut == 200 and len(json.loads(corps)["codes"]) == 3
        assert json.loads(_requete(base + jeton + "/api/etat?recolter=1")[1]) == {"pret": False, "chaos_permis": False}
        assert '"distant": true' in _requete(base + jeton + "/")[1].decode()
    finally:
        erreur = _arreter(p)
    assert erreur.startswith("WARNING: ShintMikuji can be reached from the network on 0.0.0.0"), erreur


def test_web_port_occupe():
    p, url = _demarrer_web()
    try:
        port = url.rstrip("/").rsplit(":", 1)[1]
        r = lancer(SCRIPT, "--web", "--no-browser", "--port", port)
        assert r.returncode == 1 and r.stderr.startswith("Error: Cannot listen"), r.stderr
        assert "Traceback" not in r.stderr
    finally:
        _arreter(p)


if __name__ == "__main__":
    for nom, test in list(globals().items()):
        if nom.startswith("test_") and callable(test):
            test()
            print(f"OK  {nom}")
    print("TOUS LES TESTS SONT PASSÉS")
