"""Hibaosztályok a fordítás egyes fázisaihoz.

Minden hiba tudja, hogy melyik fázisban keletkezett, és (ha ismert)
a forrásbeli pozícióját. Szöveges alakja megmutatja a hibás sort és
egy ^ jellel a hiba helyét.
"""


class ForditasiHiba(Exception):
    FAZIS = "Fordítási"

    def __init__(self, uzenet, sor=None, oszlop=None, forras=None):
        super().__init__(uzenet)
        self.uzenet = uzenet
        self.sor = sor
        self.oszlop = oszlop
        self.forras = forras

    def __str__(self):
        if self.sor is not None:
            hely = f" ({self.sor}. sor, {self.oszlop}. oszlop)"
        else:
            hely = ""
        szoveg = f"{self.FAZIS} hiba{hely}: {self.uzenet}"

        if self.forras is not None and self.sor is not None:
            normalizalt = self.forras.replace("\r\n", "\n").replace("\r", "\n")
            sorok = normalizalt.split("\n")
            if 1 <= self.sor <= len(sorok):
                hibas_sor = sorok[self.sor - 1]
                # A tabulátorokat megtartjuk, hogy a ^ jel a helyére essen.
                elotag = "".join(
                    "\t" if c == "\t" else " "
                    for c in hibas_sor[: max(self.oszlop - 1, 0)]
                )
                szoveg += f"\n    {hibas_sor}\n    {elotag}^"
        return szoveg


class LexikalisHiba(ForditasiHiba):
    FAZIS = "Lexikális"


class SzintaktikaiHiba(ForditasiHiba):
    FAZIS = "Szintaktikai"


class SzemantikaiHiba(ForditasiHiba):
    FAZIS = "Szemantikai"
