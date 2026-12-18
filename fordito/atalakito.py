"""Szemantikai átalakítás: forrás-AST -> cél-AST.

JSON -> CSV  (lapítás)
    A gyökér egy objektum vagy objektumok tömbje; minden objektumból egy
    CSV-sor lesz. A beágyazott szerkezetek útvonalnevű oszlopokká válnak:
        {"cim": {"varos": "Pécs"}}   ->  oszlop: cim.varos
        {"nyelvek": ["C", "Python"]} ->  oszlopok: nyelvek[0], nyelvek[1]
    A kulcsban lévő . [ ] \\ karaktereket \\ jellel védjük.

CSV -> JSON  (visszaépítés)
    Az első rekord a fejléc, a többiből objektumok lesznek. Az oszlopnevek
    útvonalait visszaalakítjuk beágyazott objektumokká és tömbökké.

Típusszabályok (mindkét irányban ugyanazok, így a konverzió visszafordítható):
    idézőjeles mező          -> mindig sztring
    üres, nem idézett mező   -> a kulcs hiányzik az objektumból
    null / true / false      -> null / logikai érték
    {} / []                  -> üres objektum / üres tömb
    JSON-szám alakú szöveg   -> szám (az eredeti alak megmarad)
    minden más               -> sztring
"""

from .ast import (
    JSON_TIPUSNEVEK,
    CsvDokumentum,
    CsvMezo,
    CsvRekord,
    JsonLogikai,
    JsonNull,
    JsonObjektum,
    JsonSzam,
    JsonSztring,
    JsonTomb,
)
from .hibak import LexikalisHiba, SzemantikaiHiba
from .json_lexer import JsonLexer
from .tokenek import JsonTokenTipus

FOGLALT_SZAVAK = {"null", "true", "false", "{}", "[]"}
VEDETT_KARAKTEREK = {".", "[", "]", "\\"}


def szam_e(szoveg):
    """Igaz, ha a szöveg pontosan egy JSON-szám (a JSON lexert újrahasznosítjuk)."""
    try:
        tokenek = JsonLexer(szoveg).tokenizal()
    except LexikalisHiba:
        return False
    return (
        len(tokenek) == 2
        and tokenek[0].tipus == JsonTokenTipus.SZAM
        and tokenek[0].ertek == szoveg
    )


def tobbertelmu(szoveg):
    """Igaz, ha a sztringet idézőjel nélkül nem sztringként olvasnánk vissza."""
    return szoveg == "" or szoveg in FOGLALT_SZAVAK or szam_e(szoveg)


# =============================================================================
# JSON -> CSV
# =============================================================================

def kulcs_vedese(kulcs):
    return "".join("\\" + c if c in VEDETT_KARAKTEREK else c for c in kulcs)


def json_ast_bol_csv_ast(gyoker, forras=None):
    if isinstance(gyoker, JsonObjektum):
        objektumok = [gyoker]
    elif isinstance(gyoker, JsonTomb):
        objektumok = gyoker.elemek
        for i, elem in enumerate(objektumok):
            if not isinstance(elem, JsonObjektum):
                raise SzemantikaiHiba(
                    f"A tömb {i}. eleme {JSON_TIPUSNEVEK[type(elem)]}, de CSV-sorrá "
                    f"csak objektum alakítható",
                    elem.sor,
                    elem.oszlop,
                    forras,
                )
    else:
        raise SzemantikaiHiba(
            f"A gyökérelem {JSON_TIPUSNEVEK[type(gyoker)]}; objektum vagy "
            f"objektumok tömbje kell",
            gyoker.sor,
            gyoker.oszlop,
            forras,
        )

    # Az oszlopokat a legfelső szintű kulcs szerint csoportosítjuk, így pl. a
    # "cim" és a "cim.varos" oszlop egymás mellé kerül. A csoportok és a
    # csoporton belüli oszlopok is az első előfordulás sorrendjét követik.
    csoportok = {}    # legfelső kulcs -> {oszlopnév: None}
    sorok = []
    for objektum in objektumok:
        cellak = {}
        for kulcs, ertek in objektum.parok:
            csoport = csoportok.setdefault(kulcs, {})
            elotte = len(cellak)
            _lapitas(ertek, kulcs_vedese(kulcs), cellak)
            for nev in list(cellak)[elotte:]:
                csoport.setdefault(nev, None)
        sorok.append(cellak)
    oszlopok = [nev for csoport in csoportok.values() for nev in csoport]

    if not oszlopok:
        raise SzemantikaiHiba(
            "Nincs egyetlen oszlop sem (üres tömb vagy csak üres objektumok)",
            gyoker.sor,
            gyoker.oszlop,
            forras,
        )

    dokumentum = CsvDokumentum([CsvRekord([CsvMezo(nev) for nev in oszlopok])])
    for cellak in sorok:
        dokumentum.rekordok.append(
            CsvRekord([cellak.get(nev, CsvMezo("")) for nev in oszlopok])
        )
    return dokumentum


def _lapitas(cs, utvonal, cellak):
    if isinstance(cs, JsonObjektum):
        if not cs.parok:
            cellak[utvonal] = CsvMezo("{}")
        for kulcs, ertek in cs.parok:
            _lapitas(ertek, f"{utvonal}.{kulcs_vedese(kulcs)}", cellak)
    elif isinstance(cs, JsonTomb):
        if not cs.elemek:
            cellak[utvonal] = CsvMezo("[]")
        for i, elem in enumerate(cs.elemek):
            _lapitas(elem, f"{utvonal}[{i}]", cellak)
    elif isinstance(cs, JsonSztring):
        cellak[utvonal] = CsvMezo(cs.ertek, idezett=tobbertelmu(cs.ertek))
    elif isinstance(cs, JsonSzam):
        cellak[utvonal] = CsvMezo(cs.lexema)
    elif isinstance(cs, JsonLogikai):
        cellak[utvonal] = CsvMezo("true" if cs.ertek else "false")
    elif isinstance(cs, JsonNull):
        cellak[utvonal] = CsvMezo("null")


# =============================================================================
# CSV -> JSON
# =============================================================================

_HIANYZO = object()   # tömb még ki nem töltött helye


def _ures_sor(rekord):
    return len(rekord.mezok) == 1 and rekord.mezok[0].ertek == "" and not rekord.mezok[0].idezett


def utvonal_elemzese(mezo, forras=None):
    """Oszlopnév -> útvonal, pl. 'a.b[2].c' -> ['a', 'b', 2, 'c'].

    Kis kézzel írt elemző:  útvonal = kulcs { "." kulcs | "[" szám "]" }
    """
    nev = mezo.ertek

    def hiba(uzenet):
        return SzemantikaiHiba(
            f"Érvénytelen oszlopnév ({nev!r}): {uzenet}", mezo.sor, mezo.oszlop, forras
        )

    def kulcs_olvasasa(i):
        betuk = []
        while i < len(nev) and nev[i] not in (".", "["):
            if nev[i] == "\\":
                if i + 1 >= len(nev):
                    raise hiba("a sor végén magányos \\ jel áll")
                betuk.append(nev[i + 1])
                i += 2
            elif nev[i] == "]":
                raise hiba("nyitó '[' nélküli ']'")
            else:
                betuk.append(nev[i])
                i += 1
        return "".join(betuk), i

    kulcs, i = kulcs_olvasasa(0)
    utvonal = [kulcs]
    while i < len(nev):
        if nev[i] == ".":
            kulcs, i = kulcs_olvasasa(i + 1)
            utvonal.append(kulcs)
        else:  # '['
            j = i + 1
            while j < len(nev) and nev[j] in "0123456789":
                j += 1
            if j == i + 1 or j >= len(nev) or nev[j] != "]":
                raise hiba("a '[' után index és ']' várt")
            utvonal.append(int(nev[i + 1:j]))
            i = j + 1
    return utvonal


def _mezo_ertelmezese(mezo):
    """Egy CSV-mezőből JSON-érték (vagy None, ha a kulcs hiányzik)."""
    s, sor, oszlop = mezo.ertek, mezo.sor, mezo.oszlop
    if mezo.idezett:
        return JsonSztring(s, sor, oszlop)
    if s == "":
        return None
    if s == "null":
        return JsonNull(sor, oszlop)
    if s in ("true", "false"):
        return JsonLogikai(s == "true", sor, oszlop)
    if s == "{}":
        return JsonObjektum([], sor, oszlop)
    if s == "[]":
        return JsonTomb([], sor, oszlop)
    if szam_e(s):
        return JsonSzam(s, sor, oszlop)
    return JsonSztring(s, sor, oszlop)


def csv_ast_bol_json_ast(dokumentum, forras=None):
    rekordok = list(dokumentum.rekordok)
    while rekordok and _ures_sor(rekordok[0]):
        rekordok.pop(0)
    if not rekordok:
        raise SzemantikaiHiba("Üres CSV: hiányzik a fejléc", 1, 1, forras)

    fejlec = rekordok[0]
    latott = {}
    utvonalak = []
    for mezo in fejlec.mezok:
        if mezo.ertek in latott:
            raise SzemantikaiHiba(
                f"Ismétlődő oszlopnév: {mezo.ertek!r}", mezo.sor, mezo.oszlop, forras
            )
        latott[mezo.ertek] = mezo
        utvonalak.append(utvonal_elemzese(mezo, forras))

    gyoker = JsonTomb([], 1, 1)
    for rekord in rekordok[1:]:
        # Több oszlopnál az üres sor csak elválasztás; egy oszlopnál hiányzó érték.
        if len(fejlec.mezok) > 1 and _ures_sor(rekord):
            continue
        if len(rekord.mezok) != len(fejlec.mezok):
            raise SzemantikaiHiba(
                f"A sorban {len(rekord.mezok)} mező van, de a fejléc "
                f"{len(fejlec.mezok)} oszlopot ad meg",
                rekord.sor,
                1,
                forras,
            )

        objektum = {}
        for mezo, fejmezo, utvonal in zip(rekord.mezok, fejlec.mezok, utvonalak):
            ertek = _mezo_ertelmezese(mezo)
            if ertek is not None:
                _beallitas(objektum, utvonal, ertek, mezo, fejmezo.ertek, forras)
        gyoker.elemek.append(_ast_ba(objektum, rekord.sor, 1))
    return gyoker


def _beallitas(cel, utvonal, ertek, mezo, oszlopnev, forras):
    """Az értéket a (dict/list alapú) köztes szerkezetbe illeszti az útvonal mentén."""

    def utkozes():
        return SzemantikaiHiba(
            f"A(z) {oszlopnev!r} oszlop értéke ütközik egy másik oszloppal "
            f"(ugyanaz a hely egyszerre érték és összetett szerkezet)",
            mezo.sor,
            mezo.oszlop,
            forras,
        )

    aktualis = cel
    for n, elem in enumerate(utvonal):
        utolso = n == len(utvonal) - 1
        if not utolso:
            kovetkezo_tipus = dict if isinstance(utvonal[n + 1], str) else list

        if isinstance(elem, str):
            if utolso:
                if elem in aktualis:
                    raise utkozes()
                aktualis[elem] = ertek
                return
            if elem not in aktualis:
                aktualis[elem] = kovetkezo_tipus()
            aktualis = aktualis[elem]
        else:
            while len(aktualis) <= elem:
                aktualis.append(_HIANYZO)
            if utolso:
                if aktualis[elem] is not _HIANYZO:
                    raise utkozes()
                aktualis[elem] = ertek
                return
            if aktualis[elem] is _HIANYZO:
                aktualis[elem] = kovetkezo_tipus()
            aktualis = aktualis[elem]

        if type(aktualis) is not kovetkezo_tipus:
            raise utkozes()


def _ast_ba(x, sor=None, oszlop=None):
    if isinstance(x, dict):
        return JsonObjektum([(k, _ast_ba(v)) for k, v in x.items()], sor, oszlop)
    if isinstance(x, list):
        return JsonTomb([_ast_ba(v) for v in x], sor, oszlop)
    if x is _HIANYZO:
        return JsonNull()
    return x  # már AST-levél
