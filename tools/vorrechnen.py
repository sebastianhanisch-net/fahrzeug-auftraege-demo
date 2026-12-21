"""Rechnet das Raster der App vor und prüft es.

    python tools/vorrechnen.py                schreibt data/raster.json (Vorgabe 3 Prozesse)
    python tools/vorrechnen.py --check        rechnet alles neu und vergleicht mit data/raster.json
    python tools/vorrechnen.py --check --jedes 25    nur jeden 25. Lauf

Zelle = Auftragsart x Fahrordnung x Fahrzeuge x Vorrat x Regel, je Zelle die Läufe der Zufalls-Seeds 31800 bis 31819 (800 Takte, ab 200 gewertet)."""

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import auf_constants as C                        # noqa: E402
from auf_live import rechne                      # noqa: E402

ZIEL = ROOT / "data" / "raster.json"
FELDER = ("erledigt", "durchsatz", "leer", "last", "stehanteil", "wartezeit", "wartezeit_p95", "aeltester", "wechsel", "halt")


def zellen():
    return [(a, o, n, r, regel) for a in C.ARTEN for o in C.ORDNUNGEN for n in C.RASTER_N for r in C.RASTER_VORRAT for regel in C.REGELN]


def schluessel(art, ordnung, n, vorrat, regel) -> str:
    return "%s|%s|%d|%d|%s" % (art, ordnung, n, vorrat, regel)


def runden(wert):
    return round(wert, 6) if isinstance(wert, float) else wert


def ein_lauf(arg):
    art, ordnung, n, vorrat, regel, seed = arg
    k = rechne(art, ordnung, n, vorrat, regel, seed)[0].als_dict()
    return [runden(k[f]) for f in FELDER]


def auftraege():
    return [(*z, s) for z in zellen() for s in C.RASTER_SEEDS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--jedes", type=int, default=1, help="mit --check: nur jeden k-ten Lauf")
    ap.add_argument("--prozesse", type=int, default=3)
    a = ap.parse_args()
    alle = auftraege()
    wahl = alle[:: a.jedes] if a.check else alle
    with ProcessPoolExecutor(a.prozesse) as ex:
        ergebnisse = dict(zip(wahl, ex.map(ein_lauf, wahl, chunksize=8)))
    if a.check:
        daten = json.loads(ZIEL.read_text(encoding="utf-8"))
        assert daten["felder"] == list(FELDER) and daten["seeds"] == list(C.RASTER_SEEDS)
        fehler = 0
        for arg, werte in ergebnisse.items():
            soll = daten["zellen"][schluessel(*arg[:5])][C.RASTER_SEEDS.index(arg[5])]
            if any((abs(x - y) > 2e-6 if isinstance(x, float) else x != y) for x, y in zip(werte, soll)):
                fehler += 1
                print("abweichend:", arg, werte, soll)
        print("GESAMT: %d Prüfungen, %d Fehler" % (len(wahl), fehler))
        return 1 if fehler else 0
    daten = {
        "felder": list(FELDER),
        "seeds": list(C.RASTER_SEEDS),
        "zellen": {schluessel(*z): [ergebnisse[(*z, s)] for s in C.RASTER_SEEDS] for z in zellen()},
    }
    ZIEL.parent.mkdir(exist_ok=True)
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False).replace('],"', '],\n"')
    ZIEL.write_text(text + "\n", encoding="utf-8", newline="\n")
    print("geschrieben: %d Zellen, %d Läufe" % (len(daten["zellen"]), len(wahl)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
