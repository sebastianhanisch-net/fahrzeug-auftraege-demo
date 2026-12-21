"""PDF-Bericht: entsteht für beide Auftragsarten und enthält nur darstellbare Zeichen."""

import pytest

import auf_evaluation as ev
import auf_live as L
from auf_pdf_export import build_pdf, latin1


@pytest.mark.parametrize("art", ["bringen", "anfahrt"])
def test_pdf_entsteht(art):
    a = L.rechne(art, "frei", 8, 8, "alt", 1)[0]
    b = L.rechne(art, "frei", 8, 8, "um", 1)[0]
    e = ev.Einstellung(art=art, n=8, vorrat=8)
    daten = build_pdf(e, a, b, ev.verdikt_lauf(art, "alt", "um", a, b)[1])
    assert daten[:5] == b"%PDF-" and len(daten) > 1000


def test_berichtszeilen_haben_die_lastfahrt_nur_beim_bringen():
    a = L.rechne("bringen", "frei", 8, 8, "nah", 1)[0]
    mit = [z[0] for z in ev.berichtszeilen("bringen", a, a)]
    ohne = [z[0] for z in ev.berichtszeilen("anfahrt", a, a)]
    assert len(mit) == len(ohne) + 1 and any("Last" in t for t in mit) and not any("mit Last" in t for t in ohne)


def test_latin1_ersetzt_sonderzeichen_und_fettdruck():
    assert latin1("„a“ – **b** ≥ 2 …") == '"a" - b >= 2 ...'
