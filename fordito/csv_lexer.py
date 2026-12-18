"""CSV lexikális elemző (RFC 4180 szerint).

Tokenek: MEZO (idézőjel nélküli tartalom), IDEZETT (idézőjeles tartalom,
benne a "" már egyetlen " jellé alakítva), ELVALASZTO, UJSOR, EOF.
Az üres mezőhöz nem tartozik token: azt a szintaktikai elemző ismeri fel
(két elválasztó egymás után, vagy elválasztó a sor elején/végén).
"""

from .tokenek import AlapLexer, CsvTokenTipus as T, Token


class CsvLexer(AlapLexer):
    def __init__(self, forras, elvalaszto=","):
        super().__init__(forras)
        if len(elvalaszto) != 1 or elvalaszto in ('"', "\r", "\n"):
            raise ValueError("Az elválasztó egyetlen karakter lehet (nem \" és nem sorvége)")
        self.elvalaszto = elvalaszto

    def kovetkezo_token(self):
        sor, oszlop = self.sor, self.oszlop
        ch = self._nez()

        if ch == "":
            return Token(T.EOF, "", sor, oszlop)
        if ch == self.elvalaszto:
            self._lep()
            return Token(T.ELVALASZTO, ch, sor, oszlop)
        if ch == "\r":
            self._lep()
            if self._nez() == "\n":
                self._lep()
                return Token(T.UJSOR, "\r\n", sor, oszlop)
            return Token(T.UJSOR, "\r", sor, oszlop)
        if ch == "\n":
            self._lep()
            return Token(T.UJSOR, "\n", sor, oszlop)
        if ch == '"':
            return self._idezett(sor, oszlop)
        return self._nyers(sor, oszlop)

    def _mezo_vege(self, ch):
        return ch in ("", self.elvalaszto, "\r", "\n")

    def _nyers(self, sor, oszlop):
        kezdet = self.pos
        while not self._mezo_vege(self._nez()):
            if self._nez() == '"':
                raise self._hiba(
                    "Idézőjel idézőjel nélküli mezőben – az ilyen mezőt "
                    "teljes egészében idézőjelek közé kell tenni"
                )
            self._lep()
        return Token(T.MEZO, self.forras[kezdet:self.pos], sor, oszlop)

    def _idezett(self, sor, oszlop):
        self._lep()  # nyitó idézőjel
        reszek = []
        while True:
            ch = self._nez()
            if ch == "":
                raise self._hiba("Lezáratlan idézőjeles mező", sor, oszlop)
            if ch == '"':
                self._lep()
                if self._nez() == '"':  # "" -> egy darab "
                    reszek.append(self._lep())
                    continue
                break
            reszek.append(self._lep())

        if not self._mezo_vege(self._nez()):
            raise self._hiba(
                f"A záró idézőjel után elválasztó ('{self.elvalaszto}') "
                f"vagy sorvége várt, de {self._nez()!r} található"
            )
        return Token(T.IDEZETT, "".join(reszek), sor, oszlop)
