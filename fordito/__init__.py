"""JSON <-> CSV fordítóprogram.

A konverzió klasszikus fordítóprogram-fázisokra bontva történik:

    forrásszöveg --[lexikális elemző]--> tokenek
                 --[szintaktikai elemző]--> forrás-AST
                 --[szemantikai átalakítás]--> cél-AST
                 --[kódgenerátor]--> célszöveg

A feldolgozáshoz nem használunk beépített elemző modult (json, csv, re),
minden fázis saját, kézzel írt kód.
"""

from .hibak import ForditasiHiba, LexikalisHiba, SzintaktikaiHiba, SzemantikaiHiba
from .fordito import json_bol_csv, csv_bol_json

__all__ = [
    "ForditasiHiba",
    "LexikalisHiba",
    "SzintaktikaiHiba",
    "SzemantikaiHiba",
    "json_bol_csv",
    "csv_bol_json",
]
