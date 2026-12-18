"""CSV szintaktikai elemző (rekurzív leszállás).

Nyelvtan (EBNF), ahol ε az üres szó:

    dokumentum = [ rekord { UJSOR rekord } [ UJSOR ] ] EOF ;
    rekord     = mező { ELVALASZTO mező } ;
    mező       = MEZO | IDEZETT | ε ;

Az utolsó sort lezáró sorvége elhagyható; ha jelen van, nem keletkezik
utána üres rekord.
"""

from .ast import CsvDokumentum, CsvMezo, CsvRekord
from .hibak import SzintaktikaiHiba
from .tokenek import CsvTokenTipus as T


class CsvParser:
    def __init__(self, tokenek, forras=None):
        self.tokenek = tokenek
        self.forras = forras
        self.i = 0

    def _aktualis(self):
        return self.tokenek[self.i]

    def elemez(self):
        dokumentum = CsvDokumentum([])
        if self._aktualis().tipus == T.EOF:
            return dokumentum

        while True:
            dokumentum.rekordok.append(self._rekord())
            token = self._aktualis()
            if token.tipus == T.EOF:
                return dokumentum
            if token.tipus == T.UJSOR:
                self.i += 1
                if self._aktualis().tipus == T.EOF:
                    return dokumentum
                continue
            # A lexer miatt ide elvileg nem juthatunk, de védekezünk.
            raise SzintaktikaiHiba(
                f"Elválasztó vagy sorvége várt, de {token.ertek!r} található",
                token.sor,
                token.oszlop,
                self.forras,
            )

    def _rekord(self):
        rekord = CsvRekord([], self._aktualis().sor)
        rekord.mezok.append(self._mezo())
        while self._aktualis().tipus == T.ELVALASZTO:
            self.i += 1
            rekord.mezok.append(self._mezo())
        return rekord

    def _mezo(self):
        token = self._aktualis()
        if token.tipus == T.MEZO:
            self.i += 1
            return CsvMezo(token.ertek, False, token.sor, token.oszlop)
        if token.tipus == T.IDEZETT:
            self.i += 1
            return CsvMezo(token.ertek, True, token.sor, token.oszlop)
        # ε: üres mező, nem fogyaszt tokent
        return CsvMezo("", False, token.sor, token.oszlop)
