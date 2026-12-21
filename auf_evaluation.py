"""Vorgerechnetes Raster lesen, Zeilen für die Diagramme bilden und die Verdikte (reine Funktionen: (Art, Text))."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from statistics import fmean, median

import auf_constants as C

RASTER_DATEI = Path(__file__).with_name("data") / "raster.json"
#: Unterschiede unter diesem Anteil nennt die App „praktisch gleich“.
GLEICH = 0.02


@dataclass(frozen=True)
class Einstellung:
    art: str = C.DEFAULT_ART
    ordnung: str = C.DEFAULT_ORDNUNG
    n: int = C.DEFAULT_N
    vorrat: int = C.DEFAULT_VORRAT
    a: str = C.DEFAULT_REGEL_A
    b: str = C.DEFAULT_REGEL_B
    seed: int = C.DEFAULT_SEED


# ------------------------------------------------------------ Zahlen
def zahl(x: float, stellen: int = 2) -> str:
    return ("%.*f" % (stellen, x)).replace(".", ",")


def zuwachs(wert: float, bezug: float) -> float:
    """Veränderung in Prozent des Bezugswerts; 0, wenn der Bezug 0 ist."""
    return 0.0 if bezug == 0 else 100.0 * (wert - bezug) / bezug


def prozent_text(wert: float, bezug: float) -> str:
    """„12,3 % mehr“ / „4,0 % weniger“, bezogen auf `bezug`."""
    z = zuwachs(wert, bezug)
    return "%s %% %s" % (zahl(abs(z), 1), "mehr" if z >= 0 else "weniger")


def gleich(wert: float, bezug: float) -> bool:
    return abs(wert - bezug) <= GLEICH * abs(bezug)


def naechstes(x, werte):
    """Nächstgelegener gerechneter Wert; bei Gleichstand der kleinere."""
    return min(werte, key=lambda w: (abs(w - x), w))


# ------------------------------------------------------------ Raster
@lru_cache(maxsize=1)
def raster() -> dict:
    return json.loads(RASTER_DATEI.read_text(encoding="utf-8"))


def werte(art: str, ordnung: str, n: int, vorrat: int, regel: str, feld: str) -> list:
    """Werte aller Läufe einer Zelle."""
    d = raster()
    k = d["felder"].index(feld)
    return [lauf[k] for lauf in d["zellen"]["%s|%s|%d|%d|%s" % (art, ordnung, n, vorrat, regel)]]


def mittel(art, ordnung, n, vorrat, regel, feld="durchsatz") -> float:
    return fmean(werte(art, ordnung, n, vorrat, regel, feld))


def reihen_vorrat(art, ordnung, n) -> dict:
    return {r: [(v, mittel(art, ordnung, n, v, r)) for v in C.RASTER_VORRAT] for r in C.REGELN}


def reihen_flotte(art, ordnung, vorrat) -> dict:
    return {r: [(n, mittel(art, ordnung, n, vorrat, r)) for n in C.RASTER_N] for r in C.REGELN}


def strecken(art, ordnung, n, vorrat) -> list:
    """[(Regel, Leerfahrt, Lastfahrt)] je erledigtem Auftrag (Mittel der Läufe)."""
    return [(r, mittel(art, ordnung, n, vorrat, r, "leer"), mittel(art, ordnung, n, vorrat, r, "last")) for r in C.REGELN]


def karten(art, n, vorrat) -> list:
    """[(Regel, Durchsatz freie Gänge, Durchsatz Einbahn)]."""
    return [(r, mittel(art, "frei", n, vorrat, r), mittel(art, "einbahn", n, vorrat, r)) for r in C.REGELN]


def warte_zeilen(art, ordnung, n, vorrat) -> list:
    """Je Regel: mittlere Wartezeit und 95-%-Wert (Mittel der Läufe), längste Wartezeit (Median der Läufe)."""
    return [{"regel": r,
             "wartezeit": mittel(art, ordnung, n, vorrat, r, "wartezeit"),
             "p95": mittel(art, ordnung, n, vorrat, r, "wartezeit_p95"),
             "aeltester": median(werte(art, ordnung, n, vorrat, r, "aeltester"))} for r in C.REGELN]


def stillstaende() -> int:
    """Zahl der Läufe im Raster, in denen sich am Ende mindestens 100 Takte lang nichts bewegte."""
    d = raster()
    k = d["felder"].index("halt")
    return sum(1 for zelle in d["zellen"].values() for lauf in zelle if lauf[k] is not None)


def vertauschte_paare(zeilen, schwelle: float = GLEICH) -> list:
    """Regelpaare (x, y), die auf beiden Karten um mehr als `schwelle` auseinanderliegen und deren Reihenfolge sich dreht; zeilen wie `karten`."""
    aus = []
    for i, (x, fx, ex) in enumerate(zeilen):
        for y, fy, ey in zeilen[i + 1:]:
            frei_klar = abs(fx - fy) > schwelle * min(fx, fy)
            einbahn_klar = abs(ex - ey) > schwelle * min(ex, ey)
            if frei_klar and einbahn_klar and (fx - fy) * (ex - ey) < 0:
                aus.append((x, y))
    return aus


# ------------------------------------------------------------ Bericht
def berichtszeilen(art: str, a, b) -> list:
    """Tabellenzeilen (Kennzahl, links, rechts) eines Laufs."""
    zeilen = [("Aufträge je Takt", zahl(a.durchsatz, 3), zahl(b.durchsatz, 3)),
              ("leer gefahrene Felder je Auftrag", zahl(a.leer, 1), zahl(b.leer, 1))]
    if art == "bringen":
        zeilen.append(("Felder mit Last je Auftrag", zahl(a.last, 1), zahl(b.last, 1)))
    zeilen += [("mittlere Wartezeit bis %s (Takte)" % ("zur Abholung" if art == "bringen" else "zur Ankunft"), zahl(a.wartezeit, 1),
                zahl(b.wartezeit, 1)),
               ("längste Wartezeit (Takte)", str(a.aeltester), str(b.aeltester)),
               ("Anteil stehender Fahrzeug-Takte", zahl(100 * a.stehanteil, 1) + " %", zahl(100 * b.stehanteil, 1) + " %")]
    return zeilen


# ------------------------------------------------------------ Verdikte
def verdikt_lauf(art: str, regel_a: str, regel_b: str, a, b) -> tuple:
    """Der eingestellte Lauf: rechts gegen links. `a`, `b` haben durchsatz, leer und halt."""
    na, nb = C.REGEL_NAMEN[regel_a], C.REGEL_NAMEN[regel_b]
    if a.halt is not None or b.halt is not None:
        return "warning", "In diesem Lauf bleibt die Fläche stehen (seit mindestens 100 Takten keine Bewegung); der Vergleich der Regeln gilt dafür nicht."
    if regel_a == regel_b:
        return "info", f"Links und rechts steht dieselbe Regel („{na}“): Wählen Sie rechts eine andere, um zu vergleichen."
    strecke = (f"Je erledigtem Auftrag fahren die Fahrzeuge {zahl(a.leer, 1)} Felder leer (links) und {zahl(b.leer, 1)} (rechts).")
    zahlen = f"{zahl(b.durchsatz, 3)} gegen {zahl(a.durchsatz, 3)} Aufträge je Takt"
    if gleich(b.durchsatz, a.durchsatz):
        return "info", f"„{nb}“ und „{na}“ liegen in diesem Lauf praktisch gleichauf: {zahlen} (höchstens 2 % Abstand). {strecke}"
    if b.durchsatz > a.durchsatz:
        return "success", f"„{nb}“ erledigt in diesem Lauf **{prozent_text(b.durchsatz, a.durchsatz)}** als „{na}“: {zahlen}. {strecke}"
    return "warning", f"„{nb}“ erledigt in diesem Lauf **{prozent_text(b.durchsatz, a.durchsatz)}** als „{na}“: {zahlen}. {strecke}"


def _beste(werte_je_regel: dict, regeln) -> str:
    return max(regeln, key=lambda r: werte_je_regel[r])


def verdikt_vorrat(reihen: dict) -> tuple:
    """Experiment 1: Was bringt die Wahl ohne und mit wartenden Aufträgen? `reihen` wie `reihen_vorrat`."""
    ohne = {r: p[0][1] for r, p in reihen.items()}
    mit = {r: p[-1][1] for r, p in reihen.items()}
    v0, v1 = reihen["alt"][0][0], reihen["alt"][-1][0]
    frei_werdend = ("nah", "ung", "stau")

    def spanne(je):
        z = [zuwachs(je[r], je["alt"]) for r in frei_werdend]
        return min(z), max(z)

    (a0, b0), (a1, b1) = spanne(ohne), spanne(mit)
    text = (f"Die drei Regeln, die nur beim Freiwerden wählen (nächster, gemeinsam, Stauaufschlag), liegen gegenüber „ältester zuerst“ ohne "
            f"wartende Aufträge (Vorrat {v0}) bei **{zahl(a0, 1)} bis {zahl(b0, 1)} % mehr** Aufträgen je Takt, mit Vorrat {v1} bei "
            f"**{zahl(a1, 1)} bis {zahl(b1, 1)} % mehr**. Das Umhängen in jedem Takt kommt auf {zahl(zuwachs(ohne['um'], ohne['alt']), 1)} % bzw. "
            f"{zahl(zuwachs(mit['um'], mit['alt']), 1)} % mehr: Es hat auch ohne Vorrat eine Wahl, weil es vergebene Aufträge neu verteilt.")
    return ("success" if b1 > b0 + 100 * GLEICH else "info"), text


def beste_gegen_alt(reihen_je_regel: dict) -> tuple:
    """(beste Regel, Zuwachs ihres Durchsatzes gegen „ältester zuerst“ in %) aus {Regel: Durchsatz}."""
    r = _beste(reihen_je_regel, reihen_je_regel)
    return r, zuwachs(reihen_je_regel[r], reihen_je_regel["alt"])


def verdikt_strecke(bringen: list, anfahrt: list, d_bringen: dict, d_anfahrt: dict) -> tuple:
    """Experiment 2: Welchen Teil der Strecke ändert die Regel? `bringen`, `anfahrt` wie `strecken`, `d_*` = {Regel: Durchsatz}."""
    leer = {r: l for r, l, _ in bringen}
    kurz = min(leer, key=leer.get)
    last = [w for _, _, w in bringen]
    rb, zb = beste_gegen_alt(d_bringen)
    ra, za = beste_gegen_alt(d_anfahrt)
    text = (f"Beim Abholen und Bringen liegt die Lastfahrt bei jeder Regel zwischen {zahl(min(last), 1)} und {zahl(max(last), 1)} Feldern je "
            f"Auftrag; die Regel ändert die Leerfahrt ({zahl(leer['alt'], 1)} Felder bei „ältester zuerst“, {zahl(leer[kurz], 1)} bei "
            f"„{C.REGEL_NAMEN[kurz]}“). Mehr Aufträge je Takt als „ältester zuerst“ bringt die beste Regel dort: **{zahl(zb, 0)} %** "
            f"(„{C.REGEL_NAMEN[rb]}“), beim bloßen Hinfahren, wo die ganze Strecke Anfahrt ist: **{zahl(za, 0)} %** („{C.REGEL_NAMEN[ra]}“).")
    return ("success" if za > zb else "info"), text


def verdikt_karten(zeilen: list) -> tuple:
    """Experiment 3: Dreht sich die Rangfolge zwischen freien Gängen und Einbahn? `zeilen` wie `karten`."""
    paare = vertauschte_paare(zeilen)
    frei = {r: f for r, f, _ in zeilen}
    ein = {r: e for r, _, e in zeilen}
    bf, be = _beste(frei, frei), _beste(ein, ein)
    spitze = (f"Vorn liegt auf freien Gängen „{C.REGEL_NAMEN[bf]}“ ({zahl(frei[bf], 3)} Aufträge je Takt), auf Einbahngängen "
              f"„{C.REGEL_NAMEN[be]}“ ({zahl(ein[be], 3)}).")
    if not paare:
        return "success", f"Die Rangfolge dreht sich nicht: Kein Regelpaar, das auf beiden Karten um mehr als 2 % auseinanderliegt, tauscht die Plätze. {spitze}"
    liste = ", ".join(f"„{C.REGEL_KURZ[x]}“ und „{C.REGEL_KURZ[y]}“" for x, y in paare)
    return "warning", f"Die Rangfolge dreht sich: {liste} tauschen zwischen den Karten die Plätze. {spitze}"


def verdikt_stau(reihen: dict) -> tuple:
    """Experiment 4: Stauaufschlag gegen nächsten Auftrag über die Fahrzeugzahlen. `reihen` wie `reihen_flotte`."""
    paare = [(n, s, w) for (n, s), (_, w) in zip(reihen["stau"], reihen["nah"])]
    besser = [n for n, s, w in paare if s > w * (1 + GLEICH)]
    schlechter = [n for n, s, w in paare if s < w * (1 - GLEICH)]
    von = round(min(zuwachs(s, w) for _, s, w in paare), 1) + 0.0   # ohne „-0,0“
    bis = round(max(zuwachs(s, w) for _, s, w in paare), 1) + 0.0
    spanne = f"Über die {len(paare)} Fahrzeugzahlen liegt er zwischen {zahl(von, 1)} und {zahl(bis, 1)} % gegenüber „Nächster Auftrag“."

    def liste(ns):
        return ", ".join(str(n) for n in ns)

    if not besser and not schlechter:
        return "info", f"Der Stauaufschlag macht praktisch keinen Unterschied (höchstens 2 %). {spanne}"
    if besser and not schlechter:
        return "success", f"Der Stauaufschlag hilft bei {liste(besser)} Fahrzeugen um mehr als 2 % und schadet nirgends. {spanne}"
    if schlechter and not besser:
        return "warning", f"Der Stauaufschlag hilft bei keiner Fahrzeugzahl um mehr als 2 % und kostet bei {liste(schlechter)} Fahrzeugen. {spanne}"
    return "warning", (f"Der Stauaufschlag hilft bei {liste(besser)} Fahrzeugen um mehr als 2 % und kostet bei {liste(schlechter)} Fahrzeugen "
                       f"mehr als 2 %. {spanne}")


def verdikt_warten(zeilen: list) -> tuple:
    """Experiment 5: Lässt eine Regel Aufträge liegen? `zeilen` wie `warte_zeilen`; Maß: längste Wartezeit gegen „ältester zuerst“."""
    je = {z["regel"]: z for z in zeilen}
    bezug = je["alt"]["aeltester"]
    laenger = [r for r in C.REGELN if r != "alt" and je[r]["aeltester"] > bezug * (1 + GLEICH)]
    werte_text = ", ".join(f"{C.REGEL_KURZ[r]} {zahl(je[r]['aeltester'], 0)}" for r in C.REGELN)
    if not laenger:
        return "success", (f"Keine Regel lässt den ältesten Auftrag um mehr als 2 % länger liegen als „ältester zuerst“ (längste Wartezeit in Takten, Median der Läufe: "
                           f"{werte_text}).")
    namen = ", ".join(f"„{C.REGEL_KURZ[r]}“" for r in laenger)
    text = (f"Länger als bei „ältester zuerst“ wartet der älteste Auftrag bei {namen} (längste Wartezeit in Takten, Median der Läufe: "
            f"{werte_text}).")
    mittel_bezug = je["alt"]["wartezeit"]
    kuerzer = [r for r in laenger if je[r]["wartezeit"] < mittel_bezug * (1 - GLEICH)]
    if len(kuerzer) == len(laenger):
        text += (f" Im Mittel warten die Aufträge bei jeder dieser Regeln trotzdem kürzer (ältester zuerst: {zahl(mittel_bezug, 1)} Takte, "
                 f"diese Regeln: {zahl(min(je[r]['wartezeit'] for r in laenger), 1)} bis {zahl(max(je[r]['wartezeit'] for r in laenger), 1)}).")
    return "warning", text
