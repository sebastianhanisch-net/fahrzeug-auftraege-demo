"""Verdikte als reine Funktionen, mit von Hand gesetzten Werten; jeder Zweig kommt vor."""

import auf_constants as C
import auf_evaluation as ev
from auf_live import Kennzahlen


def kz(durchsatz=1.0, leer=10.0, halt=None):
    """`halt`: Takt, ab dem die Fläche stehen bleibt, sonst None."""
    return Kennzahlen(durchsatz=durchsatz, erledigt=100, leer=leer, last=20.0, stehanteil=0.1, wartezeit=30.0, wartezeit_p95=60.0,
                      aeltester=90, wechsel=0, halt=halt)


def test_zahl_zuwachs_und_prozenttext():
    assert ev.zahl(1234.5, 1) == "1234,5"
    assert ev.zuwachs(3.0, 2.0) == 50.0
    assert ev.prozent_text(1.0, 2.0) == "50,0 % weniger" and ev.prozent_text(1.5, 1.0) == "50,0 % mehr"
    assert ev.naechstes(17, (8, 16, 32)) == 16 and ev.naechstes(25, (0, 8, 32)) == 32


def test_verdikt_lauf():
    assert ev.verdikt_lauf("bringen", "alt", "alt", kz(), kz())[0] == "info"
    art, text = ev.verdikt_lauf("bringen", "alt", "um", kz(1.0, halt=500), kz())
    assert art == "warning" and "bleibt die Fläche stehen" in text
    art, text = ev.verdikt_lauf("bringen", "alt", "um", kz(1.0), kz(1.01))
    assert art == "info" and "praktisch gleich" in text
    art, text = ev.verdikt_lauf("bringen", "alt", "um", kz(1.0, 20.0), kz(1.5, 4.0))
    assert art == "success" and "**50,0 % mehr**" in text and "20,0 Felder leer (links) und 4,0 (rechts)" in text
    art, text = ev.verdikt_lauf("bringen", "alt", "um", kz(1.0), kz(0.8))
    assert art == "warning" and "**20,0 % weniger**" in text, text


def reihen(ohne, mit):
    """Werte je Regel bei Vorrat 0 und 32."""
    return {r: [(0, a), (32, b)] for (r, a, b) in zip(C.REGELN, ohne, mit)}


def test_verdikt_vorrat_nennt_die_spanne_der_waehlenden_regeln():
    art, text = ev.verdikt_vorrat(reihen((1.0, 1.01, 1.05, 1.5, 1.02), (1.0, 1.6, 1.62, 1.8, 1.61)))
    assert art == "success" and "1,0 bis 5,0 % mehr" in text and "60,0 bis 62,0 % mehr" in text and "50,0 % bzw. 80,0 % mehr" in text
    assert ev.verdikt_vorrat(reihen((1.0, 1.01, 1.0, 1.0, 1.0), (1.0, 1.02, 1.01, 1.0, 1.0)))[0] == "info"


def test_verdikt_strecke():
    bringen = [("alt", 20.0, 19.0), ("um", 4.0, 21.0)]
    je_b = dict(zip(C.REGELN, (1.0, 1.5, 1.5, 2.0, 1.4)))
    je_a = dict(zip(C.REGELN, (1.0, 5.0, 5.0, 11.0, 4.0)))
    art, text = ev.verdikt_strecke(bringen, [], je_b, je_a)
    assert art == "success" and "zwischen 19,0 und 21,0" in text and "20,0 Felder" in text and "**100 %**" in text and "**1000 %**" in text


def test_verdikt_karten():
    gleich = [("alt", 1.0, 0.9), ("nah", 1.5, 1.4)]
    assert ev.vertauschte_paare(gleich) == []
    assert ev.verdikt_karten(gleich)[0] == "success"
    gedreht = [("alt", 1.0, 1.5), ("nah", 1.5, 1.0)]
    assert ev.vertauschte_paare(gedreht) == [("alt", "nah")]
    art, text = ev.verdikt_karten(gedreht)
    assert art == "warning" and "„Ältester“ und „Nächster“ tauschen" in text
    # ein Unterschied bis 2 % zählt nicht als Vorsprung
    knapp = [("alt", 1.0, 1.5), ("nah", 1.01, 1.0)]
    assert ev.vertauschte_paare(knapp) == []


def stau_reihen(verhaeltnisse):
    return {"nah": [(8 * (i + 1), 1.0) for i in range(len(verhaeltnisse))], "stau": [(8 * (i + 1), v) for i, v in enumerate(verhaeltnisse)]}


def test_verdikt_stau_alle_zweige():
    assert ev.verdikt_stau(stau_reihen((1.0, 1.01)))[0] == "info"
    art, text = ev.verdikt_stau(stau_reihen((1.1, 1.0)))
    assert art == "success" and "8 Fahrzeugen" in text
    art, text = ev.verdikt_stau(stau_reihen((1.0, 0.9)))
    assert art == "warning" and "kostet bei 16 Fahrzeugen" in text
    art, text = ev.verdikt_stau(stau_reihen((1.1, 1.0, 0.8)))
    assert art == "warning" and "hilft bei 8" in text and "bei 24 Fahrzeugen" in text


def zeilen(aeltester, wartezeit):
    return [{"regel": r, "aeltester": a, "wartezeit": w, "p95": 2 * w} for r, a, w in zip(C.REGELN, aeltester, wartezeit)]


def test_verdikt_warten():
    art, text = ev.verdikt_warten(zeilen((100, 80, 90, 70, 100), (40, 10, 10, 8, 10)))
    assert art == "success" and "Ältester 100" in text and "um mehr als 2 % länger" in text
    art, text = ev.verdikt_warten(zeilen((100, 300, 90, 200, 100), (60, 30, 30, 25, 30)))
    assert art == "warning" and "„Nächster“, „Jeden Takt neu“" in text and "trotzdem kürzer" in text and "25,0 bis 30,0" in text
    art, text = ev.verdikt_warten(zeilen((100, 300, 90, 70, 100), (60, 65, 30, 25, 30)))
    assert art == "warning" and "trotzdem" not in text


def test_verdikte_vorrat_und_warten_stimmen_im_ganzen_raster():
    """„mehr“ verlangt nicht negative Zuwächse; „um mehr als 2 % länger“ gilt für jede Zelle mit success."""
    for art in C.ARTEN:
        for ordnung in C.ORDNUNGEN:
            for n in C.RASTER_N:
                r = ev.reihen_vorrat(art, ordnung, n)
                for i in (0, -1):
                    je = {k: p[i][1] for k, p in r.items()}
                    assert all(ev.zuwachs(je[k], je["alt"]) >= 0 for k in ("nah", "ung", "um", "stau")), (art, ordnung, n, i)
                assert " mehr" in ev.verdikt_vorrat(r)[1]
                for vorrat in C.RASTER_VORRAT:
                    z = ev.warte_zeilen(art, ordnung, n, vorrat)
                    art_, text = ev.verdikt_warten(z)
                    je = {x["regel"]: x["aeltester"] for x in z}
                    zu_lang = any(je[k] > je["alt"] * 1.02 for k in je if k != "alt")
                    assert (art_ == "warning") == zu_lang, (art, ordnung, n, vorrat)
                    assert zu_lang or "um mehr als 2 % länger" in text


def test_berichtszeilen():
    namen = [z[0] for z in ev.berichtszeilen("bringen", kz(), kz(2.0))]
    assert namen[0] == "Aufträge je Takt" and len(namen) == 6
