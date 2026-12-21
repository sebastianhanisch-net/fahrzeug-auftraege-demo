"""Szenen und Seite der Draufsicht; die Zeichenlogik der Seite läuft in Node durch (tests/draufsicht_pruefen.js)."""

import json
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

import pytest

import auf_constants as C
import auf_live as L
from agv_szene import seite

PRUEFER = Path(__file__).with_name("draufsicht_pruefen.js")
VON, BIS = C.FENSTER_VON, C.FENSTER_BIS


@lru_cache(maxsize=None)
def _klick(art, ordnung, n, vorrat, regel, seed=1):
    return L.klick(art, ordnung, n, vorrat, regel, seed, VON, BIS)


def test_szene_zeigt_beladene_und_abgelieferte():
    s = _klick("bringen", "frei", 16, 8, "nah")
    sz = s.szene
    assert sz["n"] == 16 and len(sz["pos"]) == BIS - VON + 1 and len(sz["karte"]["frei"]) == 216 and sz["karte"]["einbahn"] == []
    _, erg, v = L.rechne("bringen", "frei", 16, 8, "nah", 1, spur=True, protokoll=True)
    for t in (VON, VON + 17, BIS):
        beladen = sorted(i for i, art in sz["marken"][t - VON] if art == "hervor")
        # beladen ist, wessen Auftrag bis t abgeholt, aber noch nicht abgeliefert war: aus den Zeitpunkten der Aufträge gezählt
        unterwegs = sum(1 for g, f in zip(v.geholt, v.fertig) if g is not None and g <= t and (f is None or f > t))
        assert len(beladen) == unterwegs
        assert dict(sz["zaehler"])["Abgeliefert"][t - VON] == sum(1 for f in v.fertig if f is not None and VON < f <= t)
    assert sz["pos"][0] == erg.spur["pos"][VON]


def test_beide_regeln_haben_gleichen_start():
    a, b = L.rechne("bringen", "frei", 16, 8, "alt", 1, spur=True), L.rechne("bringen", "frei", 16, 8, "um", 1, spur=True)
    assert a[1].spur["pos"][0] == b[1].spur["pos"][0]


def test_nur_hinfahren_hat_keine_ladungsmarke_und_einbahn_hat_pfeile():
    sz = _klick("anfahrt", "einbahn", 16, 8, "nah").szene
    assert "marken" not in sz and dict(sz["zaehler"]).keys() == {"Erledigt"} and sz["karte"]["einbahn"]


@pytest.mark.parametrize("dunkel", [False, True])
def test_seite_ist_vollstaendig(dunkel):
    felder = [("links", _klick("bringen", "frei", 16, 8, "alt").szene), ("rechts", _klick("bringen", "frei", 16, 8, "um").szene)]
    html = seite(felder, dunkel)
    assert "__DATEN__" not in html
    daten = json.loads(re.search(r'<script id="daten" type="application/json">(.*?)</script>', html, re.S).group(1))
    assert daten["dunkel"] is dunkel and [f["titel"] for f in daten["felder"]] == ["links", "rechts"]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("art,ordnung,n,vorrat,regel_a,regel_b", [
    ("bringen", "frei", 32, 32, "alt", "um"), ("anfahrt", "frei", 32, 32, "alt", "um"), ("bringen", "einbahn", 64, 0, "nah", "stau"),
    ("bringen", "frei", 8, 0, "ung", "nah"),
])
def test_seite_laeuft_in_node(tmp_path, art, ordnung, n, vorrat, regel_a, regel_b):
    pfad = tmp_path / "seite.html"
    pfad.write_text(seite([(regel_a, _klick(art, ordnung, n, vorrat, regel_a).szene), (regel_b, _klick(art, ordnung, n, vorrat, regel_b).szene)]),
                    encoding="utf-8")
    aus = subprocess.run(["node", str(PRUEFER), str(pfad)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert aus.returncode == 0 and re.search(r"GESAMT: \d+ Prüfungen, 0 Fehler", aus.stdout), aus.stdout[-2000:] + aus.stderr[-2000:]
