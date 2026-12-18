"""JSON lexikális elemző (RFC 8259 szerint).

A bemeneti karaktersorozatot tokenekre bontja. A számokat egy kis véges
automata ismeri fel, a sztringekben feldolgozza az escape-szekvenciákat
(a \\uXXXX alakot és a UTF-16 helyettesítő párokat is).
"""

from .tokenek import AlapLexer, JsonTokenTipus as T, Token

SZAMJEGYEK = set("0123456789")
HEXA_JEGYEK = set("0123456789abcdefABCDEF")
BETUK = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ")
FEHER_KARAKTEREK = {" ", "\t", "\n", "\r"}

EGYKARAKTERES = {
    "{": T.BAL_KAPCSOS,
    "}": T.JOBB_KAPCSOS,
    "[": T.BAL_SZOGLETES,
    "]": T.JOBB_SZOGLETES,
    ":": T.KETTOSPONT,
    ",": T.VESSZO,
}

KULCSSZAVAK = {"true": T.IGAZ, "false": T.HAMIS, "null": T.NULL}

ESCAPE_KARAKTEREK = {
    '"': '"',
    "\\": "\\",
    "/": "/",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
}


class JsonLexer(AlapLexer):
    def kovetkezo_token(self):
        self._feher_kihagyasa()
        sor, oszlop = self.sor, self.oszlop
        ch = self._nez()

        if ch == "":
            return Token(T.EOF, "", sor, oszlop)
        if ch in EGYKARAKTERES:
            self._lep()
            return Token(EGYKARAKTERES[ch], ch, sor, oszlop)
        if ch == '"':
            return self._sztring(sor, oszlop)
        if ch == "-" or ch in SZAMJEGYEK:
            return self._szam(sor, oszlop)
        if ch in BETUK:
            return self._kulcsszo(sor, oszlop)
        raise self._hiba(f"Váratlan karakter: {ch!r}")

    # --- segédfüggvények -------------------------------------------------

    def _feher_kihagyasa(self):
        while self._nez() in FEHER_KARAKTEREK:
            self._lep()

    def _sztring(self, sor, oszlop):
        self._lep()  # nyitó idézőjel
        reszek = []
        while True:
            ch = self._nez()
            if ch == "":
                raise self._hiba("Lezáratlan sztring", sor, oszlop)
            if ch == '"':
                self._lep()
                break
            if ch == "\\":
                reszek.append(self._escape())
            elif ord(ch) < 0x20:
                raise self._hiba(
                    f"Vezérlőkarakter ({ch!r}) a sztringben – escape-elni kell"
                )
            else:
                reszek.append(self._lep())
        return Token(T.SZTRING, "".join(reszek), sor, oszlop)

    def _escape(self):
        sor, oszlop = self.sor, self.oszlop
        self._lep()  # a \ jel
        ch = self._nez()
        if ch == "":
            raise self._hiba("Lezáratlan escape-szekvencia", sor, oszlop)
        if ch in ESCAPE_KARAKTEREK:
            self._lep()
            return ESCAPE_KARAKTEREK[ch]
        if ch != "u":
            raise self._hiba(f"Érvénytelen escape-szekvencia: \\{ch}", sor, oszlop)

        self._lep()  # u
        kod = self._negy_hexa(sor, oszlop)
        if 0xD800 <= kod <= 0xDBFF:
            # Magas helyettesítő: utána kötelezően alacsony helyettesítő jön.
            if self._nez() == "\\" and self._nez(1) == "u":
                self._lep()
                self._lep()
                also = self._negy_hexa(sor, oszlop)
                if 0xDC00 <= also <= 0xDFFF:
                    return chr(0x10000 + ((kod - 0xD800) << 10) + (also - 0xDC00))
            raise self._hiba("Érvénytelen UTF-16 helyettesítő pár", sor, oszlop)
        if 0xDC00 <= kod <= 0xDFFF:
            raise self._hiba("Magányos alacsony UTF-16 helyettesítő", sor, oszlop)
        return chr(kod)

    def _negy_hexa(self, sor, oszlop):
        jegyek = ""
        for _ in range(4):
            ch = self._nez()
            if ch not in HEXA_JEGYEK:
                raise self._hiba("A \\u után négy hexadecimális jegy kell", sor, oszlop)
            jegyek += self._lep()
        return int(jegyek, 16)

    def _szam(self, sor, oszlop):
        """Véges automata:  -? (0 | [1-9][0-9]*) (. [0-9]+)? ([eE] [+-]? [0-9]+)?"""
        kezdet = self.pos

        if self._nez() == "-":
            self._lep()

        if self._nez() == "0":
            self._lep()
            if self._nez() in SZAMJEGYEK:
                raise self._hiba("Vezető nulla nem megengedett", sor, oszlop)
        elif self._nez() in SZAMJEGYEK:
            self._szamjegyek()
        else:
            raise self._hiba("Számjegy várt a '-' után")

        if self._nez() == ".":
            self._lep()
            if self._nez() not in SZAMJEGYEK:
                raise self._hiba("Számjegy várt a tizedespont után")
            self._szamjegyek()

        if self._nez() in ("e", "E"):
            self._lep()
            if self._nez() in ("+", "-"):
                self._lep()
            if self._nez() not in SZAMJEGYEK:
                raise self._hiba("Számjegy várt a kitevőben")
            self._szamjegyek()

        return Token(T.SZAM, self.forras[kezdet:self.pos], sor, oszlop)

    def _szamjegyek(self):
        while self._nez() in SZAMJEGYEK:
            self._lep()

    def _kulcsszo(self, sor, oszlop):
        kezdet = self.pos
        while self._nez() in BETUK:
            self._lep()
        szo = self.forras[kezdet:self.pos]
        if szo not in KULCSSZAVAK:
            raise self._hiba(
                f"Ismeretlen kulcsszó: '{szo}' (csak true, false, null megengedett)",
                sor,
                oszlop,
            )
        return Token(KULCSSZAVAK[szo], szo, sor, oszlop)
