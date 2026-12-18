"""A fordítási fázisok összekapcsolása (pipeline)."""

from .atalakito import csv_ast_bol_json_ast, json_ast_bol_csv_ast
from .csv_lexer import CsvLexer
from .csv_parser import CsvParser
from .generator import csv_generalas, json_generalas
from .json_lexer import JsonLexer
from .json_parser import JsonParser


class Eredmeny:
    """Az egyes fázisok köztes eredményei (megjelenítéshez, teszteléshez)."""

    def __init__(self):
        self.tokenek = None
        self.forras_ast = None
        self.cel_ast = None
        self.kimenet = None


def json_bol_csv(forras, elvalaszto=","):
    e = Eredmeny()
    e.tokenek = JsonLexer(forras).tokenizal()                 # 1. lexikális elemzés
    e.forras_ast = JsonParser(e.tokenek, forras).elemez()     # 2. szintaktikai elemzés
    e.cel_ast = json_ast_bol_csv_ast(e.forras_ast, forras)    # 3. szemantikai átalakítás
    e.kimenet = csv_generalas(e.cel_ast, elvalaszto)          # 4. kimenetgenerálás
    return e


def csv_bol_json(forras, elvalaszto=",", behuzas=2):
    e = Eredmeny()
    e.tokenek = CsvLexer(forras, elvalaszto).tokenizal()
    e.forras_ast = CsvParser(e.tokenek, forras).elemez()
    e.cel_ast = csv_ast_bol_json_ast(e.forras_ast, forras)
    e.kimenet = json_generalas(e.cel_ast, behuzas)
    return e
