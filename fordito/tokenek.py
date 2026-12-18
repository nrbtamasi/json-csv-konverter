"""Tokentípusok és a Token osztály, valamint a lexerek közös alaposztálya."""

from dataclasses import dataclass
from enum import Enum, auto

from .hibak import LexikalisHiba


class JsonTokenTipus(Enum):
    BAL_KAPCSOS = auto()     # {
    JOBB_KAPCSOS = auto()    # }
    BAL_SZOGLETES = auto()   # [
    JOBB_SZOGLETES = auto()  # ]
    KETTOSPONT = auto()      # :
    VESSZO = auto()          # ,
    SZTRING = auto()         # "..."
    SZAM = auto()            # -12.5e3
    IGAZ = auto()            # true
    HAMIS = auto()           # false
    NULL = auto()            # null
    EOF = auto()             # a bemenet vége


class CsvTokenTipus(Enum):
    MEZO = auto()         # idézőjel nélküli mezőtartalom
    IDEZETT = auto()      # "idézőjeles" mezőtartalom
    ELVALASZTO = auto()   # , vagy ;
    UJSOR = auto()        # \n, \r\n vagy \r
    EOF = auto()          # a bemenet vége


@dataclass
class Token:
    tipus: Enum
    ertek: str
    sor: int
    oszlop: int

    def __str__(self):
        return f"{self.sor:>4}:{self.oszlop:<4} {self.tipus.name:<15} {self.ertek!r}"


class AlapLexer:
    """Karakterenként haladó olvasó, amely számon tartja a sor/oszlop pozíciót."""

    def __init__(self, forras):
        self.forras = forras
        self.hossz = len(forras)
        self.pos = 0
        self.sor = 1
        self.oszlop = 1

    def _nez(self, elore=0):
        """Az aktuális (vagy előrébb lévő) karakter, a végén üres sztring."""
        i = self.pos + elore
        return self.forras[i] if i < self.hossz else ""

    def _lep(self):
        """Elfogyaszt egy karaktert, és frissíti a pozíciót."""
        ch = self.forras[self.pos]
        self.pos += 1
        if ch == "\n" or (ch == "\r" and self._nez() != "\n"):
            self.sor += 1
            self.oszlop = 1
        else:
            self.oszlop += 1
        return ch

    def _hiba(self, uzenet, sor=None, oszlop=None):
        return LexikalisHiba(
            uzenet,
            self.sor if sor is None else sor,
            self.oszlop if oszlop is None else oszlop,
            self.forras,
        )

    def kovetkezo_token(self):
        raise NotImplementedError

    def tokenizal(self):
        """A teljes bemenetet tokenlistává alakítja (az utolsó elem EOF)."""
        tokenek = []
        while True:
            token = self.kovetkezo_token()
            tokenek.append(token)
            if token.tipus.name == "EOF":
                return tokenek
