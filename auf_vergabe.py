"""Auftragsvergabe: welches freie Fahrzeug bekommt welchen wartenden Auftrag.

Zwei Auftragsarten: 'anfahrt' (ein Auftrag ist ein Zielfeld; wer dort ankommt, hat ihn erledigt) und 'bringen' (Abholfeld und Abgabefeld; die Regel
wählt nur, wer abholt, die Lastfahrt liegt fest). Es gibt immer `vorrat` wartende Aufträge; für jeden erledigten kommt ein neuer. Die Folge der
Aufträge (die Felder des k-ten Auftrags) hängt nur am Zufalls-Seed, nicht an der Regel. Das Objekt ist die Zielvergabe von `agv_verfahren.lauf`."""

from functools import lru_cache

import numpy as np
from scipy.optimize import linear_sum_assignment

from agv_rng import Zufall

REGELN = ("alt", "nah", "ung", "um", "stau")
ARTEN = ("bringen", "anfahrt")

#: Abstand zwischen der Auftragsfolge und den anderen Zufallsfolgen desselben Zufalls-Seeds (Startfelder, PIBT).
_STROM = 7919
#: Faktor, mit dem eine Wegsumme vor den Gleichstandsentscheidern (Alter bzw. bisheriger Auftrag) steht.
_GEWICHT_WEG = 100000
#: Stauaufschlag: Gitterabstand, in dem fremde Ziele zählen, und Zuschlag in Feldern je Ziel.
RADIUS, AUFSCHLAG = 3, 2


@lru_cache(maxsize=None)
def wege_matrix(karte) -> np.ndarray:
    """W[von, nach] = kürzester Weg in Feldern entlang der erlaubten Richtungen (je Karte einmal gerechnet)."""
    w = np.array([karte.dist(z) for z in range(karte.m)], dtype=np.int64).T
    w.setflags(write=False)
    return w


@lru_cache(maxsize=None)
def umgebungen(karte, radius: int) -> tuple:
    """Je Feld die befahrbaren Felder mit Gitterabstand höchstens `radius` (es selbst eingeschlossen)."""
    return tuple(tuple(j for j, (u, v) in enumerate(karte.zellen) if abs(u - x) + abs(v - y) <= radius) for x, y in karte.zellen)


class Vergabe:
    """Zustand: offene und erledigte Aufträge. `auftrag[i]` = Nummer des Auftrags von Fahrzeug i, `beladen[i]` = er ist abgeholt."""

    def __init__(self, karte, n: int, seed: int, regel: str, vorrat: int, art: str = "bringen", *, ab: int = 0, protokoll: bool = False):
        if regel not in REGELN:
            raise ValueError("unbekannte Regel: %r" % regel)
        if art not in ARTEN:
            raise ValueError("unbekannte Auftragsart: %r" % art)
        if vorrat < 0 or n < 1:
            raise ValueError("Vorrat ab 0, Fahrzeuge ab 1")
        self.karte, self.n, self.regel, self.vorrat, self.art = karte, n, regel, vorrat, art
        self.W = wege_matrix(karte)
        self.umfeld = umgebungen(karte, RADIUS)
        self.dichte = [0] * karte.m                 # je Feld: Zahl der Fahrzeugziele im Umkreis (nur für 'stau')
        self.rng = Zufall(seed * 1000003 + _STROM)
        self.abhol, self.bring = [], []             # Felder je Auftragsnummer (bring = None bei 'anfahrt')
        self.seit = []                              # Takt, in dem der Auftrag entstand
        self.geholt = []                            # Takt, in dem ein Fahrzeug das Abholfeld erreichte (None = noch nicht)
        self.fertig = []                            # Takt, in dem er erledigt war (None = offen)
        self.wartend = []                           # nicht vergeben, älteste zuerst
        self.auftrag = [None] * n
        self.beladen = [False] * n
        self.ab = ab                                # Fahrten werden für die Takte nach `ab` gezählt
        self.leerfahrten = 0                        # gefahrene Felder ohne Auftragslast nach `ab`
        self.lastfahrten = 0                        # gefahrene Felder mit Last nach `ab`
        self.wechsel = 0                            # Umhängungen eines schon vergebenen Auftrags (nur 'um')
        self.letzte_bewegung = 0                    # letzter Takt, nach dem sich ein Fahrzeug bewegt hatte
        self._pos = None
        self.protokoll = [] if protokoll else None  # je Aufruf: (Takt, Positionen, frei, {Fahrzeug: neues Ziel}, auftrag, beladen, wartend)
        for _ in range(n + vorrat):
            self._neu(0)

    # ------------------------------------------------------------ Aufträge und Ziele
    def _neu(self, takt: int):
        a = self.rng.ganz(self.karte.m)
        b = None
        if self.art == "bringen":
            b = a
            while b == a:
                b = self.rng.ganz(self.karte.m)
        self.wartend.append(len(self.abhol))
        self.abhol.append(a)
        self.bring.append(b)
        self.seit.append(takt)
        self.geholt.append(None)
        self.fertig.append(None)

    def ziel(self, i: int):
        """Feld, zu dem Fahrzeug i gerade soll (None ohne Auftrag)."""
        a = self.auftrag[i]
        if a is None:
            return None
        return self.bring[a] if self.beladen[i] else self.abhol[a]

    def _merke(self, feld: int, plus: int):
        if self.regel == "stau":
            for j in self.umfeld[feld]:
                self.dichte[j] += plus

    def _gib(self, i: int, a: int) -> int:
        """Fahrzeug i (leer) bekommt Auftrag a; Rückgabe: sein neues Ziel."""
        if self.auftrag[i] is not None:
            self._merke(self.abhol[self.auftrag[i]], -1)
        self.auftrag[i] = a
        self._merke(self.abhol[a], 1)
        return self.abhol[a]

    # ------------------------------------------------------------ Regeln
    def schluessel(self, pos_i: int, a: int) -> tuple:
        """Sortierschlüssel einer Einzelwahl ('alt', 'nah', 'stau'); kleiner ist besser, bei Gleichstand der ältere Auftrag."""
        if self.regel == "alt":
            return (a,)
        d = int(self.W[pos_i, self.abhol[a]])
        if self.regel == "stau":
            d += AUFSCHLAG * self.dichte[self.abhol[a]]
        return (d, a)

    def _einzeln(self, frei, pos) -> dict:
        neu = {}
        for i in frei:
            if not self.wartend:
                break
            a = min(self.wartend, key=lambda j: self.schluessel(pos[i], j))
            self.wartend.remove(a)
            neu[i] = self._gib(i, a)
        return neu

    def _zuordnen(self, fahrzeuge, offen, pos) -> list:
        """Kleinste Wegsumme zwischen Fahrzeugen und offenen Aufträgen (Ungarische Methode); Paare (Fahrzeug, Auftrag)."""
        kosten = _GEWICHT_WEG * self.W[np.ix_([pos[i] for i in fahrzeuge], [self.abhol[a] for a in offen])]
        if self.regel == "um":                      # Gleichstand: beim bisherigen Auftrag bleiben
            kosten = kosten + 1
            nummer = {a: k for k, a in enumerate(offen)}
            for z, i in enumerate(fahrzeuge):
                if self.auftrag[i] is not None:
                    kosten[z, nummer[self.auftrag[i]]] -= 1
        else:                                       # Gleichstand: ältere Aufträge zuerst
            kosten = kosten + np.arange(len(offen))
        zeilen, wahl = linear_sum_assignment(kosten)
        return [(fahrzeuge[z], offen[k]) for z, k in zip(zeilen.tolist(), wahl.tolist())]

    def _gemeinsam(self, frei, pos) -> dict:
        if not frei or not self.wartend:
            return {}
        paare = self._zuordnen(frei, self.wartend, pos)
        neu = {i: self._gib(i, a) for i, a in paare}
        vergeben = {a for _, a in paare}
        self.wartend = [a for a in self.wartend if a not in vergeben]
        return neu

    def _alle(self, pos) -> dict:
        """Jeden Takt alle leeren Fahrzeuge auf alle noch nicht abgeholten Aufträge."""
        leer = [i for i in range(self.n) if not self.beladen[i]]
        offen = sorted(self.wartend + [self.auftrag[i] for i in leer if self.auftrag[i] is not None])
        if not leer or not offen:
            return {}
        paare = dict(self._zuordnen(leer, offen, pos))
        neu = {}
        for i in leer:
            a = paare.get(i)
            if a is None or a == self.auftrag[i]:
                continue
            if self.auftrag[i] is not None:
                self.wechsel += 1
            neu[i] = self._gib(i, a)
        vergeben = set(paare.values())
        self.wartend = [a for a in offen if a not in vergeben]
        return neu

    # ------------------------------------------------------------ Schnittstelle zu lauf
    def vergib(self, frei, pos, ziele, takt):
        """Aufruf von `lauf` vor Takt 0 und nach jedem Takt: `frei` sind die Fahrzeuge ohne Ziel (eben angekommen oder noch nie beauftragt)."""
        if self._pos is not None:
            for i, (alt, jetzt) in enumerate(zip(self._pos, pos)):
                if alt != jetzt:
                    self.letzte_bewegung = takt
                    if takt > self.ab:
                        if self.beladen[i]:
                            self.lastfahrten += 1
                        else:
                            self.leerfahrten += 1
        self._pos = list(pos)
        neu, ledig = {}, []
        for i in frei:
            a = self.auftrag[i]
            if a is None:
                ledig.append(i)
                continue
            if self.art == "bringen" and not self.beladen[i]:      # am Abholfeld: beladen, weiter zum Abgabefeld
                self._merke(self.abhol[a], -1)
                self.beladen[i] = True
                self.geholt[a] = takt
                self._merke(self.bring[a], 1)
                neu[i] = self.bring[a]
                continue
            if self.geholt[a] is None:
                self.geholt[a] = takt
            self._merke(self.ziel(i), -1)
            self.fertig[a] = takt
            self.auftrag[i] = None
            self.beladen[i] = False
            self._neu(takt)
            ledig.append(i)
        if self.regel == "um":
            neu.update(self._alle(pos))
        elif self.regel == "ung":
            neu.update(self._gemeinsam(ledig, pos))
        else:
            neu.update(self._einzeln(ledig, pos))
        if self.protokoll is not None:
            self.protokoll.append((takt, list(pos), list(frei), dict(neu), list(self.auftrag), list(self.beladen), list(self.wartend)))
        return neu
