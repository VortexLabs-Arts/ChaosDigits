# -*- coding: utf-8 -*-
import argparse
import json
import os
import sys
import tempfile

from .core import ALIAS_ALPHABETS, ALPHABETS, codes, exemple, verify
from .export import csv_texte, verifier_taille_xlsx, xlsx_octets
from .i18n import LANGUES, TEXTES, texte
from .qr import nom_fichier_qr, qr_matrice, qr_png
from .registry import registre_par_defaut
from .words import MOTS

USAGE = ('chaosdigits "PATTERN" [-n N] [--alphabet digits|letters|alnum] [--check] [--start N] [--no-filter]\n'
         '                   [--registry [FILE]] [--json | --csv | --xlsx] [-o FILE] [--qr FOLDER] [--chaos]\n'
         '                   [--lang LANG]\n'
         '       chaosdigits --memorable [PREFIX] [-n N] [--words 2|3]\n'
         '       chaosdigits --verify CODE [--alphabet ... | --memorable [PREFIX]]\n'
         '       chaosdigits --web [--port PORT] [--host ADDRESS --allow-remote] [--chaos] [--no-browser] [--no-effects]\n'
         '       chaosdigits --diagnostic')


def _aide(lang):
    return "\n".join([
        texte("cli_examples", lang),
        '  chaosdigits "EKL-XXXX" -n 50',
        '  chaosdigits "XXXXXX" -n 10 --alphabet digits',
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


def _ecrire(texte_sortie, lang):
    flux = sys.stdout
    try:
        try:
            flux.write(texte_sortie)
        except UnicodeEncodeError:
            flux.buffer.write(texte_sortie.encode("utf-8"))
        flux.flush()
    except OSError as e:
        os.dup2(os.open(os.devnull, os.O_WRONLY), flux.fileno())
        if not isinstance(e, BrokenPipeError):
            message = texte("cli_write_error", lang, file="stdout", error=e.strerror)
            print(texte("cli_error", lang, message=message), file=sys.stderr)
            return 1
    return 0


def _plus_long_code(args, lang):
    if args.memorable:
        mot = max(MOTS.get(lang, MOTS["en"]).split(), key=len)
        return "-".join([args.motif or ""] + [mot] * args.words + ["0000"] + ["0"] * args.check)
    return exemple(args.motif, args.alphabet, check=args.check, start=args.start + args.nombre - 1, lang=lang)


def _meme_fichier(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def _est_une_base(chemin):
    if not os.path.isfile(chemin):
        return False
    try:
        with open(chemin, "rb") as f:
            return f.read(16) == b"SQLite format 3\0"
    except OSError:
        return False


def _verifier_ecriture(chemin):
    reel = os.path.realpath(chemin)
    existe = os.path.exists(chemin) or os.path.exists(reel)
    if not existe or os.path.isfile(reel) or os.path.isdir(reel):
        open(reel, "ab").close()
        if not existe:
            os.remove(reel)


def _verifier_dossier(chemin):
    os.makedirs(chemin, exist_ok=True)
    tempfile.TemporaryFile(dir=chemin).close()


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
    f.add_argument("--xlsx", action="store_true", help=t("cli_h_xlsx"))
    p.add_argument("-o", "--sortie", "--output", metavar="FILE", help=t("cli_h_output"))
    p.add_argument("--qr", metavar="FOLDER", help=t("cli_h_qr"))
    p.add_argument("--chaos", action="store_true", help=t("cli_h_chaos"))
    p.add_argument("--lang", type=langue_valide, default="en", help=t("cli_h_lang", langues=", ".join(LANGUES)))
    p.add_argument("--web", action="store_true", help=t("cli_h_web"))
    p.add_argument("--port", type=port_valide, help=t("cli_h_port"))
    p.add_argument("--host", default="127.0.0.1", metavar="ADDRESS", help=t("cli_h_host"))
    p.add_argument("--allow-remote", action="store_true", help=t("cli_h_allow_remote"))
    p.add_argument("--no-browser", action="store_true", help=t("cli_h_no_browser"))
    p.add_argument("--no-effects", action="store_true", help=t("cli_h_no_effects"))
    p.add_argument("--diagnostic", action="store_true", help=t("cli_h_diagnostic"))
    p.add_argument("-h", "--help", action="help", help=t("cli_h_help"))
    args = p.parse_args(argv)

    def erreur(message):
        print(t("cli_error", message=message), file=sys.stderr)
        return 1

    if args.diagnostic:
        from .chaos import diagnostic
        diagnostic(lang)
        return 0
    if args.verify is not None:
        valide = verify(args.verify, args.alphabet, memorable=args.memorable, prefix=args.motif)
        return _ecrire(t("cli_valid" if valide else "cli_invalid") + "\n", lang) or int(not valide)
    if args.web:
        from .ui.theme import effets_forces
        from .web import servir_web
        try:
            return servir_web(args.host, args.port, not args.no_browser, effets_forces(args.no_effects), lang=lang,
                              autoriser_distant=args.allow_remote, chaos=args.chaos)
        except ValueError as e:
            return erreur(e)
    if args.motif is None and not args.memorable:
        p.error(t("cli_missing"))
    if args.xlsx and not args.sortie:
        p.error(t("cli_xlsx_file"))
    registres = [registre_par_defaut()] + [args.registry] * isinstance(args.registry, str)
    if args.sortie and (_est_une_base(args.sortie) or any(_meme_fichier(args.sortie, r) for r in registres)):
        return erreur(t("cli_output_registry", file=args.sortie))
    try:
        if args.xlsx or args.qr:
            plus_long = _plus_long_code(args, lang)
        if args.xlsx:
            verifier_taille_xlsx(args.nombre, len(plus_long), lang)
        if args.qr:
            qr_matrice(plus_long, lang)
        for chemin, verifier in ((args.qr, _verifier_dossier), (args.sortie, _verifier_ecriture)):
            if chemin:
                verifier(chemin)
        liste = codes(args.motif, args.nombre, args.alphabet, safe=not args.no_filter, check=args.check,
                      registry=args.registry, start=args.start, memorable=args.memorable, words=args.words,
                      lang=lang, mode="chaos" if args.chaos else "secure")
    except (TypeError, ValueError) as e:
        return erreur(e)
    except OSError as e:
        return erreur(t("cli_write_error", file=chemin, error=e.strerror))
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
            with open(args.sortie, "wb") as fichier:
                fichier.write(xlsx_octets(liste, lang) if args.xlsx else
                              texte_sortie.encode("utf-8-sig" if args.csv else "utf-8", "surrogatepass"))
        except OSError as e:
            return erreur(t("cli_write_error", file=args.sortie, error=e.strerror))
        except ValueError as e:
            return erreur(e)
        return 0
    return _ecrire(texte_sortie, lang)
