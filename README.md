# JSON ↔ CSV konverter

Fordítóprogramok beadandó – Tamasi János Norbert (WHPSOB), Programtervező informatikus.

JSON-fájlt alakít CSV-vé és CSV-fájlt JSON-ná, saját lexikális elemzővel,
szintaktikai elemzővel (rekurzív leszállású LL(1)) és kódgenerátorral –
beépített elemző modul (`json`, `csv`) nélkül.

```
lexer → tokenek → parser → AST → átalakító → AST → generátor
```

## Futtatás

Python 3 kell, külső csomag nem.

```
python konverter.py tokenek   <bemenet> [kimenet]   # lexikális elemzés: tokenlista
python konverter.py ast       <bemenet> [kimenet]   # szintaktikai elemzés: szintaxisfa
python konverter.py konvertal <bemenet> <kimenet>   # teljes fordítás
                   -e <kar>                         # CSV-elválasztó (alap: ,)
```

Példa:

```
python konverter.py konvertal peldak/hallgatok.json peldak/hallgatokcsv.csv
python konverter.py konvertal peldak/hallgatokcsv.csv vissza.json
```

## Dokumentáció

- [programleiras.pdf](programleiras.pdf) – rövid, 2 oldalas programleírás
- [forditoprogramok_dokumentacio.pdf](forditoprogramok_dokumentacio.pdf) – részletes dokumentáció
