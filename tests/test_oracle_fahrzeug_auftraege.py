"""Orakel: ein zweites, getrennt geschriebenes Nachspiel jeder Vergabe und jeder Kennzahl.

Aus dem Protokoll werden nur die Positionen je Takt und die Auftragsfelder genommen. Wer angekommen ist, welche Aufträge offen sind und welche Wahl die
Regel hätte treffen müssen, führt der Test selbst: Wege mit networkx, Zuordnungen durch Durchprobieren aller Möglichkeiten."""

from itertools import permutations

import networkx as nx
import pytest

from auf_live import karte, rechne
from auf_vergabe import REGELN

SCHRITTE, WARM = 160, 40


def _wege(k):
    g = nx.DiGraph((a, b) for a in range(k.m) for b in k.nach[a])
    return dict(nx.all_pairs_shortest_path_length(g))


@pytest.fixture(scope="module")
def wege():
    return {o: _wege(karte(o)) for o in ("frei", "einbahn")}


def _beste_summe(d, pos, fahrzeuge, offen, abhol):
    """Kleinste Wegsumme, wenn min(Fahrzeuge, Aufträge) Paare gebildet werden (alle Möglichkeiten)."""
    if len(fahrzeuge) <= len(offen):
        return min(sum(d[pos[i]][abhol[a]] for i, a in zip(fahrzeuge, wahl)) for wahl in permutations(offen, len(fahrzeuge)))
    return min(sum(d[pos[i]][abhol[a]] for i, a in zip(wahl, offen)) for wahl in permutations(fahrzeuge, len(offen)))


def nachspiel(art, ordnung, regel, n, vorrat, seed, d):
    """Spielt den Lauf nach und prüft jede Vergabe; Rückgabe (erledigt nach WARM, Leerfahrten, Lastfahrten, Wartezeiten, offene Alter, Wechsel)."""
    k = karte(ordnung)
    _, erg, v = rechne(art, ordnung, n, vorrat, regel, seed, schritte=SCHRITTE, warm=WARM, spur=True, protokoll=True)
    abhol, bring = v.abhol, v.bring
    auftrag, beladen = [None] * n, [False] * n
    offen = list(range(n + vorrat))                 # noch nicht vergeben
    seit = [0] * (n + vorrat)
    geholt, fertig, wechsel = {}, {}, 0
    leer = last = 0
    davor = None
    for takt, pos, frei, _neu, a_nach, b_nach, w_nach in v.protokoll:
        assert takt == 0 or pos == erg.spur["pos"][takt]
        if davor is not None and takt > WARM:
            for i in range(n):
                if pos[i] != davor[i]:
                    last, leer = last + beladen[i], leer + (not beladen[i])
        davor = pos
        ziel = [None if auftrag[i] is None else (bring if beladen[i] else abhol)[auftrag[i]] for i in range(n)]
        angekommen = [i for i in range(n) if ziel[i] is not None and pos[i] == ziel[i]]
        assert [i for i in frei if auftrag[i] is not None] == angekommen
        ledig = [i for i in frei if auftrag[i] is None]
        for i in angekommen:
            a = auftrag[i]
            if art == "bringen" and not beladen[i]:
                beladen[i], geholt[a] = True, takt
                continue
            geholt.setdefault(a, takt)
            fertig[a], auftrag[i], beladen[i] = takt, None, False
            offen.append(len(seit))
            seit.append(takt)
            ledig.append(i)
        ledig.sort(key=frei.index)

        if regel == "um":
            leere = [i for i in range(n) if not beladen[i]]
            alle = sorted(offen + [auftrag[i] for i in leere if auftrag[i] is not None])
            if leere and alle:
                gewaehlt = [(i, a_nach[i]) for i in leere if a_nach[i] is not None]
                assert len(gewaehlt) == min(len(leere), len(alle))
                assert len({a for _, a in gewaehlt}) == len(gewaehlt) and {a for _, a in gewaehlt} <= set(alle)
                assert sum(d[pos[i]][abhol[a]] for i, a in gewaehlt) == _beste_summe(d, pos, leere, alle, abhol)
                wechsel += sum(1 for i, a in gewaehlt if auftrag[i] is not None and auftrag[i] != a)
                offen = [a for a in alle if a not in {a for _, a in gewaehlt}]
                for i in leere:
                    auftrag[i] = a_nach[i]
        elif regel == "ung":
            if ledig and offen:
                gewaehlt = [(i, a_nach[i]) for i in ledig if a_nach[i] is not None]
                assert len(gewaehlt) == min(len(ledig), len(offen))
                assert sum(d[pos[i]][abhol[a]] for i, a in gewaehlt) == _beste_summe(d, pos, ledig, offen, abhol)
                for i, a in gewaehlt:
                    offen.remove(a)
                    auftrag[i] = a
        else:
            for i in ledig:
                if not offen:
                    break

                def kosten(a, i=i):
                    if regel == "alt":
                        return (a, a)
                    weg = d[pos[i]][abhol[a]]
                    if regel == "stau":
                        x, y = k.zellen[abhol[a]]
                        nah = 0
                        for j in range(n):
                            if j != i and auftrag[j] is not None:
                                u, w = k.zellen[(bring if beladen[j] else abhol)[auftrag[j]]]
                                nah += abs(u - x) + abs(w - y) <= 3
                        weg += 2 * nah
                    return (weg, a)

                beste = min(offen, key=kosten)
                assert a_nach[i] == beste, (takt, i, regel)
                offen.remove(beste)
                auftrag[i] = beste
        assert auftrag == a_nach and beladen == b_nach and sorted(offen) == sorted(w_nach)
        assert offen == w_nach
        # jedes Fahrzeug steuert das Feld seines Auftrags an
        soll = [None if auftrag[i] is None else (bring if beladen[i] else abhol)[auftrag[i]] for i in range(n)]
        assert erg.spur["ziel"][takt] == soll, takt

    erledigt = sum(1 for t in fertig.values() if t > WARM)
    zeiten = sorted(t - seit[a] for a, t in geholt.items() if t > WARM)
    offene = [SCHRITTE - seit[a] for a in range(len(seit)) if a not in geholt]
    return erledigt, leer, last, zeiten, offene, wechsel


@pytest.mark.parametrize("regel", REGELN)
@pytest.mark.parametrize("art,ordnung,seed", [("bringen", "frei", 1), ("bringen", "einbahn", 2), ("anfahrt", "frei", 3), ("anfahrt", "einbahn", 4)])
def test_jede_vergabe_und_jede_kennzahl_im_nachspiel(regel, art, ordnung, seed, wege):
    n, vorrat = 4, 2
    erledigt, leer, last, zeiten, offene, wechsel = nachspiel(art, ordnung, regel, n, vorrat, seed, wege[ordnung])
    k, _, _ = rechne(art, ordnung, n, vorrat, regel, seed, schritte=SCHRITTE, warm=WARM)
    dauer = SCHRITTE - WARM
    assert k.erledigt == erledigt and erledigt > 0
    assert k.durchsatz == pytest.approx(erledigt / dauer)
    assert k.leer == pytest.approx(leer / erledigt) and k.last == pytest.approx(last / erledigt)
    assert k.stehanteil == pytest.approx(1 - (leer + last) / (n * dauer))
    assert k.wartezeit == pytest.approx(sum(zeiten) / len(zeiten))
    assert k.aeltester == max(zeiten + offene)
    assert k.wartezeit_p95 == next(z for z in zeiten if sum(1 for x in zeiten if x <= z) >= 0.95 * len(zeiten))
    assert k.wechsel == wechsel


@pytest.mark.parametrize("regel", ("alt", "nah", "um"))
def test_auftragsfolge_haengt_nur_am_seed(regel):
    _, _, v = rechne("bringen", "frei", 8, 8, regel, 5, schritte=120, warm=20)
    _, _, ref = rechne("bringen", "frei", 8, 8, "alt", 5, schritte=120, warm=20)
    gemeinsam = min(len(v.abhol), len(ref.abhol))
    assert v.abhol[:gemeinsam] == ref.abhol[:gemeinsam] and v.bring[:gemeinsam] == ref.bring[:gemeinsam]
    assert all(a != b for a, b in zip(v.abhol, v.bring))


def test_networkx_wege_gleich_wegmatrix(wege):
    from auf_vergabe import wege_matrix

    for o in ("frei", "einbahn"):
        k = karte(o)
        w = wege_matrix(k)
        assert all(int(w[a, b]) == wege[o][a][b] for a in range(k.m) for b in range(k.m))
