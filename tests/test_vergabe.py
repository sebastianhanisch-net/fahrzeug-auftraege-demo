"""Handfälle der Vergabe auf einem Gang aus 7 bzw. 20 Feldern: jede erwartete Wahl ist im Kommentar von Hand gerechnet."""

import pytest

from agv_karte import karte_aus_bild
from auf_live import erledigt_bis, quantil, rechne
from auf_vergabe import REGELN, Vergabe

GANG7 = karte_aus_bild(["......."])
GANG20 = karte_aus_bild(["." * 20])


def _mit_auftraegen(karte, n, regel, felder, ziele_bring=None, art="anfahrt", vorrat=0):
    """Vergabe, deren erste Aufträge von Hand gesetzt sind."""
    v = Vergabe(karte, n, 1, regel, len(felder) - n + 0 if vorrat == 0 else vorrat, art)
    v.abhol = list(felder)
    v.bring = list(ziele_bring) if ziele_bring else [None] * len(felder)
    return v


# Fahrzeug 1 auf Feld 3, Fahrzeug 2 auf Feld 0, Aufträge auf den Feldern 2 und 6.
@pytest.mark.parametrize("regel,ziele,summe", [
    ("alt", {0: 2, 1: 6}, 1 + 6),       # älteste zuerst: 2, dann 6
    ("nah", {0: 2, 1: 6}, 1 + 6),       # Fahrzeug 1 nimmt Feld 2 (1 Feld), Fahrzeug 2 bleibt nur 6 (6 Felder)
    ("ung", {0: 6, 1: 2}, 3 + 2),       # gemeinsam: 6 und 2 sind zusammen 5 statt 7 Felder
    ("um", {0: 6, 1: 2}, 3 + 2),
])
def test_gemeinsam_zuordnen_im_gang(regel, ziele, summe):
    v = _mit_auftraegen(GANG7, 2, regel, [2, 6])
    neu = v.vergib([0, 1], [3, 0], [None, None], 0)
    assert neu == ziele and v.wartend == []
    assert abs(3 - neu[0]) + abs(0 - neu[1]) == summe


def test_umhaengen_bleibt_bei_gleicher_wegsumme():
    # Fahrzeuge auf 0 und 1, Aufträge auf 5 und 6: beide Zuordnungen sind 10 Felder lang (5 + 5 bzw. 6 + 4)
    for wahl in ([0, 1], [1, 0]):
        v = _mit_auftraegen(GANG7, 2, "um", [5, 6])
        v.auftrag, v.wartend = list(wahl), []
        assert v.vergib([], [0, 1], [5, 6], 3) == {} and v.auftrag == wahl and v.wechsel == 0


def test_umhaengen_wenn_es_kuerzer_wird():
    # Fahrzeug 1 auf 1 hat Feld 6 (5 Felder), Fahrzeug 2 auf 5 hat Feld 0 (5 Felder): getauscht sind es 1 + 1
    v = _mit_auftraegen(GANG7, 2, "um", [6, 0])
    v.auftrag, v.wartend = [0, 1], []
    assert v.vergib([], [1, 5], [6, 0], 4) == {0: 0, 1: 6} and v.wechsel == 2


def test_stauaufschlag_weicht_dem_gedraenge_aus():
    # Fahrzeug 2 fährt zum Feld 12. Fahrzeug 1 auf Feld 6 wählt zwischen Feld 9 (3 Felder, ein fremdes Ziel im Umkreis 3: 3 + 2 = 5)
    # und Feld 2 (4 Felder, kein fremdes Ziel). Ohne Aufschlag ginge es zum Feld 9.
    for regel, ziel in (("nah", 9), ("stau", 2)):
        v = _mit_auftraegen(GANG20, 2, regel, [9, 2, 12], vorrat=1)
        v.wartend = [0, 1]
        v.auftrag = [None, 2]
        v._merke(12, 1)
        assert v.vergib([0], [6, 15], [None, 12], 1) == {0: ziel}


def test_abholen_dann_bringen():
    v = Vergabe(GANG7, 1, 1, "alt", 0, "bringen")
    v.abhol, v.bring = [2], [5]
    assert v.vergib([0], [0], [None], 0) == {0: 2} and not v.beladen[0]
    assert v.vergib([0], [2], [None], 2) == {0: 5} and v.beladen[0] and v.geholt[0] == 2 and v.fertig[0] is None
    neu = v.vergib([0], [5], [None], 5)
    assert v.fertig[0] == 5 and v.auftrag[0] == 1 and neu == {0: v.abhol[1]} and not v.beladen[0]
    assert len(v.abhol) == 2 and v.abhol[1] != v.bring[1]


def test_beladene_werden_nie_umgehaengt():
    v = _mit_auftraegen(GANG7, 2, "um", [6, 0], ziele_bring=[1, 2], art="bringen")
    v.auftrag, v.beladen, v.wartend = [0, 1], [True, False], []
    neu = v.vergib([], [1, 5], [1, 0], 4)
    assert 0 not in neu and v.auftrag[0] == 0


@pytest.mark.parametrize("regel", REGELN)
def test_ein_fahrzeug_ohne_vorrat_hat_nichts_zu_waehlen(regel):
    kz, erg, v = rechne("anfahrt", "frei", 1, 0, regel, 3, schritte=300, warm=50)
    ref = rechne("anfahrt", "frei", 1, 0, "alt", 3, schritte=300, warm=50)[0]
    assert kz == ref and kz.wechsel == 0 and kz.erledigt > 0


@pytest.mark.parametrize("regel", ("alt", "nah", "um"))
def test_bei_nur_hinfahren_zaehlt_die_vergabe_wie_der_kern(regel):
    kz, erg, v = rechne("anfahrt", "frei", 16, 8, regel, 2, schritte=300, warm=100)
    assert kz.erledigt == erg.erreicht and kz.durchsatz == pytest.approx(erg.durchsatz)
    assert kz.last == 0 and kz.stehanteil == pytest.approx(erg.wartetakte / (16 * 200))


@pytest.mark.parametrize("regel", REGELN)
def test_offene_auftraege_sind_fahrzeuge_plus_vorrat(regel):
    _, _, v = rechne("bringen", "einbahn", 8, 4, regel, 4, schritte=200, warm=50)
    offen = [a for a in range(len(v.abhol)) if v.fertig[a] is None]
    assert len(offen) == 12 and sorted(v.wartend + [a for a in v.auftrag if a is not None]) == offen


@pytest.mark.parametrize("args", [
    ("bringen", "frei", 4, -1, "nah"), ("bringen", "frei", 4, 0, "xyz"), ("kommt", "frei", 4, 0, "nah"),
])
def test_ungueltige_eingaben(args):
    art, ordnung, n, vorrat, regel = args
    with pytest.raises(ValueError):
        rechne(art, ordnung, n, vorrat, regel, 1, schritte=20, warm=5)


def test_kein_fahrzeug_ist_ungueltig():
    with pytest.raises(ValueError):
        Vergabe(GANG7, 0, 1, "nah", 0)


def test_quantil_und_zaehler_von_hand():
    assert quantil([5, 1, 4, 2, 3], 0.95) == 5 and quantil([5, 1, 4, 2, 3], 0.6) == 3 and quantil([7], 0.95) == 7
    assert quantil(list(range(1, 101)), 0.95) == 95
    # erledigt in den Takten 2, 3, 3, 9 und offen; gezählt wird nach Takt 2 bis zum Zustand t
    assert erledigt_bis([2, 3, 3, 9, None], 2, 5) == [0, 0, 0, 2, 2, 2]
