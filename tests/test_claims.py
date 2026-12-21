"""Jede Zahl der README aus `data/raster.json` nachgerechnet, dazu Stichproben der Datei neu gerechnet.

Alles gilt für die Standardfläche, PIBT, 800 Takte ab Takt 200 gewertet, Zufalls-Seeds 31800 bis 31819; ohne andere Angabe für „bringen“, freie Gänge, 32 Fahrzeuge,
Vorrat 32."""

from statistics import median

import pytest

import auf_constants as C
import auf_evaluation as ev
import auf_live as L

FELDER = ("erledigt", "durchsatz", "leer", "last", "stehanteil", "wartezeit", "wartezeit_p95", "aeltester", "wechsel", "halt")


def m(regel, art="bringen", ordnung="frei", n=32, vorrat=32, feld="durchsatz"):
    return ev.mittel(art, ordnung, n, vorrat, regel, feld)


def pro(a, b):
    """Zuwachs von a gegenüber b in Prozent, auf eine Stelle gerundet."""
    return round(ev.zuwachs(a, b), 1)


def test_raster_hat_6000_laeufe_und_keiner_bleibt_stehen():
    d = ev.raster()
    assert d["seeds"] == list(C.RASTER_SEEDS) == list(range(31800, 31820))
    assert d["felder"] == list(FELDER)
    assert len(d["zellen"]) == 300 and sum(len(z) for z in d["zellen"].values()) == 6000
    assert ev.stillstaende() == 0 and L.HALT == 100 and (L.SCHRITTE, L.WARM) == (800, 200)
    assert C.RASTER_N == (8, 16, 32, 48, 64) and C.RASTER_VORRAT == (0, 8, 32)


@pytest.mark.parametrize("zelle", [("bringen", "frei", 32, 32, "um", 31800), ("anfahrt", "einbahn", 16, 8, "stau", 31807), ("bringen", "einbahn", 64, 0, "ung", 31819),
                                   ("anfahrt", "frei", 8, 32, "alt", 31803), ("bringen", "frei", 48, 8, "nah", 31812)])
def test_stichproben_des_rasters_werden_neu_gerechnet(zelle):
    art, ordnung, n, vorrat, regel, seed = zelle
    k = L.rechne(art, ordnung, n, vorrat, regel, seed)[0].als_dict()
    soll = ev.raster()["zellen"]["%s|%s|%d|%d|%s" % (art, ordnung, n, vorrat, regel)][C.RASTER_SEEDS.index(seed)]
    for name, wert in zip(FELDER, soll):
        assert k[name] == pytest.approx(wert, abs=2e-6) if isinstance(wert, float) else k[name] == wert, name


def test_wie_viel_macht_die_regel_aus():
    assert [round(m(r), 3) for r in C.REGELN] == [0.709, 1.146, 1.146, 1.234, 1.148]
    zuw = [pro(m(r), m("alt")) for r in C.REGELN[1:]]
    assert min(zuw) == 61.6
    assert max(zuw) == 74.1


def test_woher_kommt_der_unterschied():
    assert [round(m(r, feld="leer"), 1) for r in ("alt", "nah", "um")] == [21.0, 5.9, 4.2]
    last = [m(r, feld="last") for r in C.REGELN]
    assert (round(min(last), 1), round(max(last), 1)) == (19.8, 20.9)


def test_ohne_vorrat():
    z = [pro(m(r, vorrat=0), m("alt", vorrat=0)) for r in ("nah", "ung", "stau")]
    assert (min(z), max(z)) == (4.6, 7.4)
    assert pro(m("um", vorrat=0), m("alt", vorrat=0)) == 51.2


def test_ohne_vorrat_werden_bei_der_haelfte_der_vergaben_mehrere_zugleich_frei():
    zugleich = alle = 0
    for seed in C.RASTER_SEEDS:
        _, _, v = L.rechne("bringen", "frei", 32, 0, "nah", seed, protokoll=True)
        for takt, _, _, neu, _, beladen, _ in v.protokoll:
            frisch = [i for i in neu if not beladen[i]]
            if takt > L.WARM and frisch:
                alle += len(frisch)
                zugleich += len(frisch) if len(frisch) > 1 else 0
    assert round(zugleich / alle, 1) == 0.5


def test_nur_hinfahren():
    assert [round(m(r, "anfahrt"), 3) for r in ("alt", "nah", "um")] == [1.437, 9.436, 16.375]
    assert round(m("um", "anfahrt") / m("alt", "anfahrt"), 1) == 11.4


def gegen(regel_a, regel_b, art, vorraete=C.RASTER_VORRAT):
    return [pro(m(regel_a, art, n=n, vorrat=v), m(regel_b, art, n=n, vorrat=v)) for n in C.RASTER_N for v in vorraete]


def test_ungarisch_gegen_naechster_ueber_alle_fahrzeugzahlen_und_vorraete():
    b, a = gegen("ung", "nah", "bringen"), gegen("ung", "nah", "anfahrt")
    assert (min(b), max(b)) == (-0.7, 3.3)
    assert (min(a), max(a)) == (1.2, 12.7)
    assert len(a) == 15 and sum(abs(x) < 2 for x in a) == 1          # Hypothese A4


def test_umhaengen_in_jedem_takt():
    assert [pro(m("um", n=n), m("nah", n=n)) for n in (8, 32, 64)] == [2.0, 7.6, 12.7]
    assert round(m("um", feld="wechsel")) == 417


def test_rangfolge_dreht_sich_nirgends():
    for art in C.ARTEN:
        for n in C.RASTER_N:
            for v in C.RASTER_VORRAT:
                assert ev.vertauschte_paare(ev.karten(art, n, v)) == [], (art, n, v)
    assert [round(m(r, ordnung="einbahn"), 3) for r in ("alt", "nah", "um")] == [0.693, 1.097, 1.122]


def test_stauaufschlag():
    b = [pro(m("stau", n=n), m("nah", n=n)) for n in C.RASTER_N]
    assert (min(b), max(b)) == (-1.5, 0.7)
    a = [pro(m("stau", "anfahrt", n=n), m("nah", "anfahrt", n=n)) for n in C.RASTER_N]
    assert a == [8.6, 12.0, -1.4, -12.7, -18.9]


def aeltester(regel, art="bringen"):
    return median(ev.werte(art, "frei", 32, 32, regel, "aeltester"))


def test_liegenlassen():
    assert [round(m(r, feld="wartezeit"), 1) for r in ("alt", "nah", "um")] == [67.7, 34.3, 30.4]
    assert [aeltester(r) for r in ("alt", "nah", "um")] == [105.5, 310.5, 326]


def test_identitaet_je_lauf():
    for ordnung in C.ORDNUNGEN:
        for regel in C.REGELN:
            k = L.rechne("bringen", ordnung, 24, 8, regel, 5)[0]
            assert k.durchsatz == pytest.approx(24 * (1 - k.stehanteil) / (k.leer + k.last), rel=1e-12)


def test_hypothesen():
    # A1/B1 und B4
    assert round(max(m(r, "anfahrt") for r in C.REGELN) / m("alt", "anfahrt"), 1) == 11.4
    assert round(max(m(r) for r in C.REGELN) / m("alt"), 2) == 1.74
    assert pro(m("um"), m("nah")) == 7.6
    # A3/B3: Spanne alt, nah, ung ohne Vorrat
    for art, erwartet in (("anfahrt", 28.6), ("bringen", 7.4)):
        x = [m(r, art, vorrat=0) for r in ("alt", "nah", "ung")]
        assert pro(max(x), min(x)) == erwartet
    # A5
    assert round(m("um", "anfahrt", vorrat=0) / m("alt", "anfahrt", vorrat=0), 1) == 6.5
    # A6
    assert (aeltester("alt", "anfahrt"), aeltester("nah", "anfahrt")) == (84, 37.5)
    assert round(aeltester("nah") / aeltester("alt"), 1) == 2.9
    # A7/B5
    assert pro(m("stau", "anfahrt", n=16), m("nah", "anfahrt", n=16)) == 12.0
    assert max(pro(m("stau", n=n), m("nah", n=n)) for n in C.RASTER_N) == 0.7
