"""JSON <-> CSV konverter – parancssori felület.

Parancsok:
    python konverter.py tokenek   <bemenet> [kimenet]   lexikális elemzés
    python konverter.py ast       <bemenet> [kimenet]   szintaktikai elemzés (szintaxisfa)
    python konverter.py konvertal <bemenet> <kimenet>   teljes fordítás

A bemenet formátumát a bemeneti fájl kiterjesztése (.json / .csv),
a kimenetét a kimeneti fájl kiterjesztése dönti el.

Kapcsolók:
    -e, --elvalaszto KAR   a CSV mezőelválasztója (alapértelmezés: ,  pl. ";" vagy "\\t")
"""

import os
import sys

from fordito import ForditasiHiba
from fordito.ast import fa_kiiras
from fordito.atalakito import csv_ast_bol_json_ast, json_ast_bol_csv_ast
from fordito.csv_lexer import CsvLexer
from fordito.csv_parser import CsvParser
from fordito.generator import csv_generalas, json_generalas
from fordito.json_lexer import JsonLexer
from fordito.json_parser import JsonParser

HASZNALAT = """Használat:
  python konverter.py tokenek   <bemenet> [kimenet]   tokenlista (lexikális elemzés)
  python konverter.py ast       <bemenet> [kimenet]   szintaxisfa (szintaktikai elemzés)
  python konverter.py konvertal <bemenet> <kimenet>   JSON -> CSV vagy CSV -> JSON

Kapcsoló:
  -e, --elvalaszto KAR   CSV-elválasztó (alapértelmezés: ,   pl. -e ";" vagy -e "\\t")

Példák:
  python konverter.py tokenek peldak/hallgatok.json peldak/tokenek.txt
  python konverter.py konvertal peldak/hallgatok.json peldak/hallgatok.csv
  python konverter.py konvertal peldak/hallgatok.csv peldak/vissza.json"""


class ParancsHiba(Exception):
    pass


def formatum(fajlnev, szerep):
    kiterjesztes = os.path.splitext(fajlnev)[1].lower()
    if kiterjesztes == ".json":
        return "json"
    if kiterjesztes == ".csv":
        return "csv"
    raise ParancsHiba(f"A {szerep} fájl kiterjesztése sem .json, sem .csv: {fajlnev}")


def beolvas(fajlnev):
    try:
        # utf-8-sig: az esetleges bájtsorrend-jelet (BOM) levágja
        with open(fajlnev, encoding="utf-8-sig", newline="") as f:
            return f.read()
    except OSError as hiba:
        raise ParancsHiba(f"Nem sikerült beolvasni: {fajlnev} ({hiba.strerror})")


def kiir(fajlnev, szoveg):
    if fajlnev is None:
        sys.stdout.write(szoveg)
        return
    with open(fajlnev, "w", encoding="utf-8", newline="") as f:
        f.write(szoveg)
    print(f"Kész: {fajlnev}")


def lexer(fmt, forras, elvalaszto):
    return JsonLexer(forras) if fmt == "json" else CsvLexer(forras, elvalaszto)


def elemzes(fmt, forras, elvalaszto):
    tokenek = lexer(fmt, forras, elvalaszto).tokenizal()
    parser = JsonParser(tokenek, forras) if fmt == "json" else CsvParser(tokenek, forras)
    return parser.elemez()


# --- parancsok ----------------------------------------------------------------

def parancs_tokenek(bemenet, kimenet, elvalaszto):
    fmt = formatum(bemenet, "bemeneti")
    tokenek = lexer(fmt, beolvas(bemenet), elvalaszto).tokenizal()
    sorok = [f"# {fmt} tokenek ({len(tokenek) - 1} + EOF)"]
    sorok += [str(t) for t in tokenek]
    kiir(kimenet, "\n".join(sorok) + "\n")


def parancs_ast(bemenet, kimenet, elvalaszto):
    fmt = formatum(bemenet, "bemeneti")
    fa = elemzes(fmt, beolvas(bemenet), elvalaszto)
    kiir(kimenet, f"# {fmt} szintaxisfa\n" + fa_kiiras(fa) + "\n")


def parancs_konvertal(bemenet, kimenet, elvalaszto):
    be_fmt = formatum(bemenet, "bemeneti")
    ki_fmt = formatum(kimenet, "kimeneti")
    if be_fmt == ki_fmt:
        raise ParancsHiba("A bemenet és a kimenet formátuma azonos – nincs mit átalakítani")

    forras = beolvas(bemenet)
    forras_ast = elemzes(be_fmt, forras, elvalaszto)            # 1–2. lexer + parser
    if be_fmt == "json":
        cel_ast = json_ast_bol_csv_ast(forras_ast, forras)      # 3. szemantikai átalakítás
        szoveg = csv_generalas(cel_ast, elvalaszto)             # 4. kimenetgenerálás
    else:
        cel_ast = csv_ast_bol_json_ast(forras_ast, forras)
        szoveg = json_generalas(cel_ast)
    kiir(kimenet, szoveg)


PARANCSOK = {"tokenek": parancs_tokenek, "ast": parancs_ast, "konvertal": parancs_konvertal}


def main(argv):
    for folyam in (sys.stdout, sys.stderr):
        if hasattr(folyam, "reconfigure"):
            folyam.reconfigure(encoding="utf-8")

    argumentumok = []
    elvalaszto = ","
    i = 0
    while i < len(argv):
        if argv[i] in ("-e", "--elvalaszto"):
            if i + 1 >= len(argv):
                print("A -e kapcsoló után meg kell adni az elválasztót.", file=sys.stderr)
                return 2
            elvalaszto = "\t" if argv[i + 1] in ("\\t", "tab") else argv[i + 1]
            i += 2
        else:
            argumentumok.append(argv[i])
            i += 1

    if not argumentumok or argumentumok[0] in ("help", "-h", "--help") or argumentumok[0] not in PARANCSOK:
        print(HASZNALAT)
        return 0 if not argumentumok or argumentumok[0] in ("help", "-h", "--help") else 2

    parancs, fajlok = argumentumok[0], argumentumok[1:]
    kotelezo = 2 if parancs == "konvertal" else 1
    if not kotelezo <= len(fajlok) <= 2:
        print(HASZNALAT)
        return 2
    kimenet = fajlok[1] if len(fajlok) == 2 else None

    try:
        PARANCSOK[parancs](fajlok[0], kimenet, elvalaszto)
    except ForditasiHiba as hiba:
        print(hiba, file=sys.stderr)
        return 1
    except (ParancsHiba, ValueError) as hiba:
        print(f"Hiba: {hiba}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
