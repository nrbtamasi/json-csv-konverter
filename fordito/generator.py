"""Kimenetgenerálás: cél-AST -> szöveg."""

from .ast import (
    CsvDokumentum,
    JsonLogikai,
    JsonNull,
    JsonObjektum,
    JsonSzam,
    JsonSztring,
    JsonTomb,
)

# --- CSV ----------------------------------------------------------------------


def csv_generalas(dokumentum: CsvDokumentum, elvalaszto=",", sorvege="\n"):
    sorok = []
    for rekord in dokumentum.rekordok:
        sorok.append(elvalaszto.join(_csv_mezo(m, elvalaszto) for m in rekord.mezok))
    return sorvege.join(sorok) + sorvege


def _csv_mezo(mezo, elvalaszto):
    s = mezo.ertek
    kell_idezni = mezo.idezett or any(c in s for c in (elvalaszto, '"', "\n", "\r"))
    if kell_idezni:
        return '"' + s.replace('"', '""') + '"'
    return s


# --- JSON ---------------------------------------------------------------------

ESCAPE = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def json_generalas(cs, behuzas=2):
    return _json(cs, behuzas, 0) + "\n"


def _json(cs, behuzas, szint):
    beljebb = " " * (behuzas * (szint + 1))
    kint = " " * (behuzas * szint)

    if isinstance(cs, JsonObjektum):
        if not cs.parok:
            return "{}"
        elemek = [
            f"{beljebb}{json_sztring(k)}: {_json(v, behuzas, szint + 1)}" for k, v in cs.parok
        ]
        return "{\n" + ",\n".join(elemek) + "\n" + kint + "}"
    if isinstance(cs, JsonTomb):
        if not cs.elemek:
            return "[]"
        elemek = [f"{beljebb}{_json(e, behuzas, szint + 1)}" for e in cs.elemek]
        return "[\n" + ",\n".join(elemek) + "\n" + kint + "]"
    if isinstance(cs, JsonSztring):
        return json_sztring(cs.ertek)
    if isinstance(cs, JsonSzam):
        return cs.lexema
    if isinstance(cs, JsonLogikai):
        return "true" if cs.ertek else "false"
    if isinstance(cs, JsonNull):
        return "null"
    raise TypeError(f"Ismeretlen csomópont: {cs!r}")


def json_sztring(s):
    reszek = ['"']
    for c in s:
        if c in ESCAPE:
            reszek.append(ESCAPE[c])
        elif ord(c) < 0x20:
            reszek.append(f"\\u{ord(c):04x}")
        else:
            reszek.append(c)
    reszek.append('"')
    return "".join(reszek)
