"""Absztrakt szintaxisfák (AST) a JSON és a CSV nyelvhez, valamint fakiírás."""

from dataclasses import dataclass, field


# --- JSON AST ---------------------------------------------------------------

@dataclass
class JsonObjektum:
    parok: list = field(default_factory=list)   # [(kulcs: str, érték: csomópont)]
    sor: int = None
    oszlop: int = None


@dataclass
class JsonTomb:
    elemek: list = field(default_factory=list)
    sor: int = None
    oszlop: int = None


@dataclass
class JsonSztring:
    ertek: str
    sor: int = None
    oszlop: int = None


@dataclass
class JsonSzam:
    lexema: str          # az eredeti alak megmarad (pl. 1.50 nem lesz 1.5)
    sor: int = None
    oszlop: int = None


@dataclass
class JsonLogikai:
    ertek: bool
    sor: int = None
    oszlop: int = None


@dataclass
class JsonNull:
    sor: int = None
    oszlop: int = None


JSON_TIPUSNEVEK = {
    JsonObjektum: "objektum",
    JsonTomb: "tömb",
    JsonSztring: "sztring",
    JsonSzam: "szám",
    JsonLogikai: "logikai érték",
    JsonNull: "null",
}


# --- CSV AST ----------------------------------------------------------------

@dataclass
class CsvMezo:
    ertek: str
    idezett: bool = False   # idézőjeles volt-e (generáláskor: kötelező-e idézni)
    sor: int = None
    oszlop: int = None


@dataclass
class CsvRekord:
    mezok: list = field(default_factory=list)
    sor: int = None


@dataclass
class CsvDokumentum:
    rekordok: list = field(default_factory=list)


# --- Fakiírás ---------------------------------------------------------------

def _hely(cs):
    return f"  @{cs.sor}:{cs.oszlop}" if getattr(cs, "sor", None) else ""


def fa_kiiras(cs):
    """Az AST olvasható, fa alakú szöveges ábrázolása."""
    sorok = []
    _fa(cs, "", "", sorok)
    return "\n".join(sorok)


def _fa(cs, cimke, elotag, sorok, gyerek_elotag=None):
    if gyerek_elotag is None:
        gyerek_elotag = elotag
    fej = elotag + cimke

    if isinstance(cs, JsonObjektum):
        sorok.append(f"{fej}Objektum ({len(cs.parok)} pár){_hely(cs)}")
        gyerekek = [(f"{_idez(k)}: ", v) for k, v in cs.parok]
    elif isinstance(cs, JsonTomb):
        sorok.append(f"{fej}Tömb ({len(cs.elemek)} elem){_hely(cs)}")
        gyerekek = [(f"[{i}] ", v) for i, v in enumerate(cs.elemek)]
    elif isinstance(cs, JsonSztring):
        sorok.append(f"{fej}Sztring {_idez(cs.ertek)}{_hely(cs)}")
        return
    elif isinstance(cs, JsonSzam):
        sorok.append(f"{fej}Szám {cs.lexema}{_hely(cs)}")
        return
    elif isinstance(cs, JsonLogikai):
        sorok.append(f"{fej}Logikai {'true' if cs.ertek else 'false'}{_hely(cs)}")
        return
    elif isinstance(cs, JsonNull):
        sorok.append(f"{fej}Null{_hely(cs)}")
        return
    elif isinstance(cs, CsvDokumentum):
        sorok.append(f"{fej}CsvDokumentum ({len(cs.rekordok)} rekord)")
        gyerekek = [("", r) for r in cs.rekordok]
    elif isinstance(cs, CsvRekord):
        hely = f"  @{cs.sor}. sor" if cs.sor else ""
        sorok.append(f"{fej}Rekord ({len(cs.mezok)} mező){hely}")
        gyerekek = [("", m) for m in cs.mezok]
    elif isinstance(cs, CsvMezo):
        jelzo = " (idézett)" if cs.idezett else ""
        sorok.append(f"{fej}Mező {_idez(cs.ertek)}{jelzo}{_hely(cs)}")
        return
    else:
        raise TypeError(f"Ismeretlen csomópont: {cs!r}")

    for i, (gy_cimke, gyerek) in enumerate(gyerekek):
        utolso = i == len(gyerekek) - 1
        ag = "└── " if utolso else "├── "
        folytatas = "    " if utolso else "│   "
        _fa(gyerek, gy_cimke, gyerek_elotag + ag, sorok, gyerek_elotag + folytatas)


def _idez(s):
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")
    return f'"{s}"'
