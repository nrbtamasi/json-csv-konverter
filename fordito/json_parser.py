"""JSON szintaktikai elemző (rekurzív leszállás).

Nyelvtan (EBNF):

    dokumentum = érték EOF ;
    érték      = objektum | tömb | SZTRING | SZAM | "true" | "false" | "null" ;
    objektum   = "{" [ pár { "," pár } ] "}" ;
    pár        = SZTRING ":" érték ;
    tömb       = "[" [ érték { "," érték } ] "]" ;

Minden nemterminálishoz egy metódus tartozik. A nyelvtan LL(1): az aktuális
token egyértelműen meghatározza, melyik szabályt kell alkalmazni.
"""

from .ast import JsonLogikai, JsonNull, JsonObjektum, JsonSzam, JsonSztring, JsonTomb
from .hibak import SzemantikaiHiba, SzintaktikaiHiba
from .tokenek import JsonTokenTipus as T


class JsonParser:
    def __init__(self, tokenek, forras=None):
        self.tokenek = tokenek
        self.forras = forras
        self.i = 0

    # --- segédfüggvények -------------------------------------------------

    def _aktualis(self):
        return self.tokenek[self.i]

    def _leiras(self, token):
        if token.tipus == T.EOF:
            return "a bemenet vége"
        if token.tipus == T.SZTRING:
            return f'a(z) "{token.ertek}" sztring'
        return f"'{token.ertek}'"

    def _hiba(self, uzenet, token):
        return SzintaktikaiHiba(uzenet, token.sor, token.oszlop, self.forras)

    def _elfogad(self, tipus, mit_var):
        token = self._aktualis()
        if token.tipus != tipus:
            raise self._hiba(f"{mit_var} várt, de {self._leiras(token)} található", token)
        self.i += 1
        return token

    # --- nyelvtani szabályok ---------------------------------------------

    def elemez(self):
        ertek = self._ertek()
        token = self._aktualis()
        if token.tipus != T.EOF:
            raise self._hiba(
                f"A dokumentum vége várt, de {self._leiras(token)} található", token
            )
        return ertek

    def _ertek(self):
        token = self._aktualis()
        t = token.tipus
        if t == T.BAL_KAPCSOS:
            return self._objektum()
        if t == T.BAL_SZOGLETES:
            return self._tomb()

        self.i += 1
        if t == T.SZTRING:
            return JsonSztring(token.ertek, token.sor, token.oszlop)
        if t == T.SZAM:
            return JsonSzam(token.ertek, token.sor, token.oszlop)
        if t == T.IGAZ:
            return JsonLogikai(True, token.sor, token.oszlop)
        if t == T.HAMIS:
            return JsonLogikai(False, token.sor, token.oszlop)
        if t == T.NULL:
            return JsonNull(token.sor, token.oszlop)

        self.i -= 1
        raise self._hiba(
            f"Érték (objektum, tömb, sztring, szám, true, false, null) várt, "
            f"de {self._leiras(token)} található",
            token,
        )

    def _objektum(self):
        nyito = self._elfogad(T.BAL_KAPCSOS, "'{'")
        objektum = JsonObjektum([], nyito.sor, nyito.oszlop)
        if self._aktualis().tipus == T.JOBB_KAPCSOS:
            self.i += 1
            return objektum

        latott_kulcsok = {}
        while True:
            kulcs = self._elfogad(T.SZTRING, "Kulcs (sztring)")
            if kulcs.ertek in latott_kulcsok:
                elso = latott_kulcsok[kulcs.ertek]
                raise SzemantikaiHiba(
                    f'Ismétlődő kulcs: "{kulcs.ertek}" (először: {elso.sor}. sor, '
                    f"{elso.oszlop}. oszlop)",
                    kulcs.sor,
                    kulcs.oszlop,
                    self.forras,
                )
            latott_kulcsok[kulcs.ertek] = kulcs
            self._elfogad(T.KETTOSPONT, "':'")
            objektum.parok.append((kulcs.ertek, self._ertek()))

            token = self._aktualis()
            if token.tipus == T.VESSZO:
                self.i += 1
            elif token.tipus == T.JOBB_KAPCSOS:
                self.i += 1
                return objektum
            else:
                raise self._hiba(
                    f"',' vagy '}}' várt az objektumban, de {self._leiras(token)} található",
                    token,
                )

    def _tomb(self):
        nyito = self._elfogad(T.BAL_SZOGLETES, "'['")
        tomb = JsonTomb([], nyito.sor, nyito.oszlop)
        if self._aktualis().tipus == T.JOBB_SZOGLETES:
            self.i += 1
            return tomb

        while True:
            tomb.elemek.append(self._ertek())
            token = self._aktualis()
            if token.tipus == T.VESSZO:
                self.i += 1
            elif token.tipus == T.JOBB_SZOGLETES:
                self.i += 1
                return tomb
            else:
                raise self._hiba(
                    f"',' vagy ']' várt a tömbben, de {self._leiras(token)} található",
                    token,
                )
