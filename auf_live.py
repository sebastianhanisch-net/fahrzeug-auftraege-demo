"""Ein Lauf mit Auftragsvergabe: Bewegung und Simulation aus dem gemeinsamen Kern (PIBT), Vergabe aus `auf_vergabe`."""

from dataclasses import asdict, dataclass

import agv_karte as K
from agv_szene import szene
from agv_verfahren import lauf
from auf_vergabe import Vergabe

SCHRITTE, WARM = 800, 200
#: So viele Takte ohne eine einzige Bewegung am Ende eines Laufs gelten als Stillstand.
HALT = 100


@dataclass(frozen=True)
class Kennzahlen:
    """Gemessen in den Takten `warm` bis `schritte` - 1."""

    durchsatz: float          # erledigte Aufträge je Takt, alle Fahrzeuge zusammen
    erledigt: int
    leer: float               # leer gefahrene Felder je erledigtem Auftrag
    last: float               # mit Last gefahrene Felder je erledigtem Auftrag (0 bei 'anfahrt')
    stehanteil: float         # Anteil der Fahrzeug-Takte ohne Bewegung
    wartezeit: float          # mittlere Takte vom Entstehen eines Auftrags bis zum Erreichen seines Abholfelds
    wartezeit_p95: int
    aeltester: int            # längste solche Wartezeit, noch nicht abgeholte Aufträge am Ende mitgezählt
    wechsel: int              # Umhängungen schon vergebener Aufträge (nur Regel 'um'), ganzer Lauf
    halt: int = None          # Takt, ab dem sich bis zum Ende nichts mehr bewegte (nur wenn mindestens HALT Takte)

    def als_dict(self) -> dict:
        return asdict(self)


def quantil(werte, p: float) -> int:
    """Kleinster Wert, unter oder auf dem mindestens der Anteil p liegt."""
    s = sorted(werte)
    k = max(0, -int(-p * len(s) // 1) - 1)
    return s[k]


def kennzahlen(erg, v: Vergabe, warm: int) -> Kennzahlen:
    dauer = erg.takte - warm
    erledigt = sum(1 for f in v.fertig if f is not None and f > warm)
    zeiten = [g - s for s, g in zip(v.seit, v.geholt) if g is not None and g > warm]
    offen = [erg.takte - s for s, g in zip(v.seit, v.geholt) if g is None]
    ruhe = erg.takte - v.letzte_bewegung
    return Kennzahlen(
        durchsatz=erledigt / dauer,
        erledigt=erledigt,
        leer=v.leerfahrten / erledigt if erledigt else 0.0,
        last=v.lastfahrten / erledigt if erledigt else 0.0,
        stehanteil=1.0 - (v.leerfahrten + v.lastfahrten) / (erg.n * dauer),
        wartezeit=sum(zeiten) / len(zeiten) if zeiten else 0.0,
        wartezeit_p95=quantil(zeiten, 0.95) if zeiten else 0,
        aeltester=max(zeiten + offen, default=0),
        wechsel=v.wechsel,
        halt=v.letzte_bewegung if ruhe >= HALT else None,
    )


def karte(ordnung: str):
    """'frei' oder 'einbahn' auf der Standardfläche der Linie (26 x 16, 216 Felder)."""
    return K.standard_karte(ordnung)


def rechne(art: str, ordnung: str, n: int, vorrat: int, regel: str, seed: int, *, schritte: int = SCHRITTE, warm: int = WARM, spur: bool = False,
           protokoll: bool = False):
    """Ein Lauf; Rückgabe (Kennzahlen, Ergebnis des Kerns, Vergabe). `spur=True` liefert die Spur für die Draufsicht (mit Prüfung je Takt)."""
    k = karte(ordnung)
    v = Vergabe(k, n, seed, regel, vorrat, art, ab=warm, protokoll=protokoll)
    erg = lauf(k, "pibt", n, seed, schritte, warm, zielvergabe=v, spur=spur, pruefen=spur)
    return kennzahlen(erg, v, warm), erg, v


def erledigt_bis(fertig, von: int, bis: int) -> list:
    """Je Zustand t in von .. bis die Zahl der nach `von` und bis t erledigten Aufträge (Liste über alle Zustände ab 0)."""
    je = [0] * (bis + 1)
    for f in fertig:
        if f is not None and von < f <= bis:
            je[f] += 1
    stand, aus = 0, []
    for t in range(bis + 1):
        stand += je[t]
        aus.append(stand)
    return aus


def feld_der_draufsicht(art: str, erg, v: Vergabe, von: int, bis: int) -> dict:
    """Szene für die Zustände von .. bis aus Spur und Protokoll eines Laufs; dicker Ring = beladen, Zähler = erledigte Aufträge."""
    zustaende = len(erg.spur["pos"])
    spur = {"pos": erg.spur["pos"], "ziel": erg.spur["ziel"]}
    marken = None
    if art == "bringen":
        marken = [[[i, "hervor"] for i, voll in enumerate(eintrag[5]) if voll] for eintrag in v.protokoll]
    name = "Abgeliefert" if art == "bringen" else "Erledigt"
    zaehler = [[name, erledigt_bis(v.fertig, von, zustaende - 1)]]
    return szene(v.karte, spur, von, bis, marken=marken, zaehler=zaehler)


@dataclass(frozen=True)
class Seite:
    """Was die App von einer Regel zeigt: Kennzahlen des ganzen Laufs und die Szene eines Ausschnitts."""

    kennzahlen: Kennzahlen
    szene: dict


def klick(art: str, ordnung: str, n: int, vorrat: int, regel: str, seed: int, von: int, bis: int) -> Seite:
    """Die Live-Rechnung einer Regel: ein Lauf über SCHRITTE Takte mit Spur, daraus Kennzahlen und Draufsicht."""
    k, erg, v = rechne(art, ordnung, n, vorrat, regel, seed, spur=True, protokoll=True)
    return Seite(k, feld_der_draufsicht(art, erg, v, von, bis))
