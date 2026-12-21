# Wer bekommt welchen Auftrag? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-fahrzeug-auftraege-demo.streamlit.app/)**

Achtes Stück der Linie „Viele Fahrzeuge, eine Fläche“ in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“.
In den bisherigen Stücken der Linie waren die Ziele zufällig vorgegeben. Hier **vergibt eine Zentrale wartende Aufträge** auf einer Fläche mit
schmalen Gängen. Die App zeigt nebeneinander zwei Vergaberegeln mit denselben Startfeldern und derselben Folge der Aufträge.

## Warum dieses Problem

Wer welchen Auftrag bekommt, entscheidet, wie weit leer gefahren wird. Die Frage der Demo: **Wie viel macht die Vergabe aus, wovon hängt das ab, und ändert das Gedränge auf der
Fläche die Rangfolge der Regeln?** Dass die Wahl des nächsten Auftrags kürzere Anfahrten ergibt als „der Älteste zuerst“, überrascht nicht. Zu sehen ist, wie groß der
Unterschied ist, dass er an der Auftragsart und am Vorrat hängt, und dass „nächster“ den ältesten Auftrag länger liegen lassen kann, obwohl im Mittel kürzer gewartet wird.

## Modell

* **Fläche:** Raster 26 × 16 mit 216 befahrbaren Feldern und Gängen, die nur ein Fahrzeug breit sind, wahlweise frei in beide Richtungen oder als Einbahnen.
* **Auftrag:** bei **Abholen und bringen** ein Abholfeld und ein davon verschiedenes Abgabefeld; bei **Nur hinfahren** ein Zielfeld (wie in den anderen Stücken). Alle Felder
  zufällig und gleichmäßig gezogen (SplitMix64, Zufalls-Seed). Die Folge der Aufträge hängt nur am Zufalls-Seed, nicht an der Regel.
* **Vorrat:** so viele Aufträge warten immer auf ein Fahrzeug; für jeden erledigten kommt ein neuer. Jedes Fahrzeug hat höchstens einen Auftrag.
* **Fahren:** Bei allen Regeln gleich mit PIBT aus dem gemeinsamen Rechenkern (je Takt höchstens ein Feld, keine Zusammenstöße).
* **Lauf:** 800 Takte, gewertet ab Takt 200. Gemessen: erledigte Aufträge je Takt, leer und mit Last gefahrene Felder je Auftrag, Wartezeit vom Entstehen eines Auftrags bis zum
  Erreichen seines Abhol- oder Zielfelds, Anteil stehender Fahrzeug-Takte.

Formeln und Zeichen stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

| Regel | Welches freie Fahrzeug bekommt welchen Auftrag |
|---|---|
| Ältester zuerst | die freien Fahrzeuge in Nummernfolge nehmen je den ältesten wartenden Auftrag |
| Nächster Auftrag | je den Auftrag mit dem kürzesten Weg zum Abholfeld (bei Gleichstand den älteren) |
| Freie gemeinsam (Ungarisch) | die im selben Takt freien Fahrzeuge gemeinsam: kleinste Summe der Wege |
| Jeden Takt neu (Ungarisch) | in jedem Takt alle leeren Fahrzeuge und alle nicht abgeholten Aufträge neu; bei gleicher Summe behält jeder seinen Auftrag |
| Nächster mit Stauaufschlag | wie „nächster“, plus 2 Felder je fremdem Ziel im Gitterabstand höchstens 3 vom Abholfeld |

Ein Klick rechnet beide Regeln live; die fünf Experimente lesen `data/raster.json` (6000 Läufe: beide Auftragsarten, beide Fahrordnungen, 8, 16, 32, 48 oder 64 Fahrzeuge,
Vorrat 0, 8 oder 32, fünf Regeln, je 20 Läufe mit den Zufalls-Seeds 31800 bis 31819; erzeugt und mit `--check` geprüft von `tools/vorrechnen.py`).

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen gelten für diese Fläche, PIBT, 800 Takte ab Takt 200 gewertet und die Zufalls-Seeds 31800 bis 31819; wenn nicht anders genannt für „Abholen und bringen“ auf freien
Gängen mit 32 Fahrzeugen und Vorrat 32. Die Belege stehen in `tests/test_claims.py` (außer der Altersgrenze A8, siehe unten).

| Frage | Befund |
|---|---|
| Wie viel macht die Regel aus? | Aufträge je Takt, Mittel aus 20 Läufen: 0,709 „ältester zuerst“, 1,146 „nächster“, 1,146 „gemeinsam“, 1,234 „jeden Takt neu“, 1,148 „Stauaufschlag“, also 61,6 bis 74,1 Prozent mehr als „ältester zuerst“. |
| Woher kommt das? | Aus der Leerfahrt: 21,0 Felder je Auftrag bei „ältester zuerst“, 5,9 bei „nächster“, 4,2 bei „jeden Takt neu“. Die Lastfahrt liegt bei allen fünf Regeln zwischen 19,8 und 20,9 Feldern. |
| Ohne wartende Aufträge (Vorrat 0)? | Die drei Regeln, die nur beim Freiwerden wählen, liegen 4,6 bis 7,4 Prozent über „ältester zuerst“, „jeden Takt neu“ 51,2 Prozent. Zu wählen gibt es auch dann noch etwas: In den 20 Läufen fällt bei „nächster“ die Hälfte der Vergaben in einen Takt, in dem mindestens zwei Fahrzeuge zugleich frei werden. |
| Und wenn ein Auftrag nur ein Zielfeld ist? | Dann ist die ganze Strecke Anfahrt: 1,437 Aufträge je Takt bei „ältester zuerst“, 9,436 bei „nächster“, 16,375 bei „jeden Takt neu“, das 11,4-Fache von „ältester zuerst“. |
| Lohnt die Ungarische Methode gegenüber „nächster“? | Beim Bringen über 8 bis 64 Fahrzeuge und Vorrat 0, 8, 32 nur zwischen −0,7 und +3,3 Prozent. Beim bloßen Hinfahren zwischen +1,2 und +12,7 Prozent. |
| Lohnt das Umhängen in jedem Takt? | Gegen „nächster“ mit Vorrat 32: 2,0 Prozent mehr Aufträge je Takt bei 8 Fahrzeugen, 7,6 bei 32, 12,7 bei 64. Dabei tauscht bei 32 Fahrzeugen im Mittel 417-mal je Lauf (über alle 800 Takte gezählt) ein leeres Fahrzeug seinen Auftrag. |
| Dreht sich die Rangfolge auf Einbahngängen? | Nein: In keiner der 15 Kombinationen aus Fahrzeugzahl und Vorrat, bei beiden Auftragsarten, tauschen zwei Regeln die Plätze, die auf beiden Karten um mehr als 2 Prozent auseinanderliegen. Bei 32 Fahrzeugen und Vorrat 32 auf Einbahnen: 0,693 „ältester zuerst“, 1,097 „nächster“, 1,122 „jeden Takt neu“. |
| Lohnt dieser Aufschlag (2 Felder je fremdem Ziel im Umkreis von 3) gegen Gedränge? | Beim Bringen nicht: zwischen −1,5 und +0,7 Prozent gegen „nächster“ (Vorrat 32, 8 bis 64 Fahrzeuge). Beim Hinfahren +8,6 Prozent bei 8 und +12,0 bei 16 Fahrzeugen, aber −1,4 bei 32, −12,7 bei 48 und −18,9 bei 64. Andere Umkreise und Zuschläge sind nicht gemessen. |
| Lässt eine Regel Aufträge liegen? | Ja. Im Mittel warten die Aufträge 67,7 Takte bei „ältester zuerst“, 34,3 bei „nächster“ und 30,4 bei „jeden Takt neu“. Die längste Wartezeit (Median der 20 Läufe) ist aber 105,5 Takte bei „ältester zuerst“, 310,5 bei „nächster“ und 326 bei „jeden Takt neu“. |
| Bleibt die Fläche stehen? | In keinem der 6000 Läufe (kein Lauf endet mit 100 oder mehr Takten ohne Bewegung). |

Je Lauf gilt exakt: Aufträge je Takt = Fahrzeuge × (1 − Stehanteil) / (leere + beladene Felder je Auftrag). Eine Regel gewinnt also nur über weniger Felder je Auftrag oder
weniger Stehen.

## Befunde und Korrekturen gegenüber dem Plan

Die Hypothesen standen vor der jeweiligen Messung fest:

* **A1 bestätigt:** Bei 32 Fahrzeugen und Vorrat 32 ändert die Regel den Durchsatz um mehr als 10 Prozent (beim Hinfahren das 11,4-Fache, beim Bringen das 1,74-Fache).
* **A2 widerlegt:** Die Rangfolge der Regeln dreht sich zwischen freien Gängen und Einbahn nicht.
* **A3 widerlegt:** Ohne Vorrat liegen „ältester“, „nächster“ und „gemeinsam“ nicht innerhalb von 2 Prozent: beim Hinfahren 28,6, beim Bringen 7,4 Prozent Abstand.
* **A4 widerlegt:** Auf freien Gängen liegt „gemeinsam“ beim Hinfahren nur in 1 von 15 Kombinationen weniger als 2 Prozent von „nächster“ weg, der
  größte Abstand ist 12,7 Prozent.
* **A5 bestätigt:** Ohne Vorrat bringt „jeden Takt neu“ beim Hinfahren das 6,5-Fache von „ältester zuerst“.
* **A6 widerlegt:** „Nächster“ lässt den ältesten Auftrag nicht mindestens 3-mal so lange liegen: beim Hinfahren 37,5 gegen 84 Takte (also kürzer), beim Bringen 310,5 gegen 105,5 (das 2,9-Fache).
* **A7 widerlegt:** Beim Hinfahren bringt der Stauaufschlag bei 16 Fahrzeugen 12,0 Prozent. Beim Bringen (Hypothese B5) bestätigt: höchstens 0,7 Prozent.
* **A8 nur beim Hinfahren widerlegt** (nicht im Test): Eine Altersgrenze von 100 Takten (wartet ein Auftrag länger, kommt er zuerst, sonst der
  nächste) griff in der Messung vor dem Bau beim bloßen Hinfahren bei 32 Fahrzeugen und Vorrat 32 nicht; die Läufe waren gleich denen von „nächster“.
  Beim Bringen ergibt eine spätere Nachrechnung dagegen 148 statt 310,5 Takte längste Wartezeit (Median der 20 Läufe) bei 2,5 Prozent weniger
  Durchsatz als „nächster“. Damit wären dort beide Schwellen der Hypothese erfüllt (höchstens halb so lange längste Wartezeit wie bei „nächster“,
  mindestens 10 Prozent mehr Durchsatz als „ältester zuerst“). Die Regel ist nicht in der App.
* **B1, B2, B4 bestätigt:** Beim Bringen ist die beste Regel das 1,74-Fache von „ältester zuerst“, die Rangfolge dreht sich nicht, und „jeden Takt neu“ liegt 7,6 Prozent über „nächster“.
* **B3 widerlegt:** siehe A3.

Die Auftragsart „Abholen und bringen“ kam erst nach der Vormessung hinzu: Mit nur einem Zielfeld je Auftrag bestimmt die Vergabe die ganze gefahrene Strecke, mit Lastfahrt nur
den leeren Teil.

## Ehrliche Grenzen

* Ein ausgedachtes Modell auf einer einzigen Fläche, keine Betriebsdaten; aus den Zahlen folgt nichts über ein wirkliches Lager.
* Auftragsorte sind gleichmäßig verteilt; häufige Übergabeplätze, Fristen und Vorrang gibt es nicht. Laden, Entladen und Drehen kosten keine Zeit.
* Nach der Formel oben wiegt die Leerfahrt umso weniger, je länger die Lastfahrt ist. Andere Lastfahrtlängen als die der zufälligen Abhol- und Abgabefelder sind nicht gemessen.
* Gefahren wird immer mit PIBT. Ob die Rangfolge mit anderer Absprache zwischen den Fahrzeugen dieselbe bliebe, ist nicht gemessen.
* „Jeden Takt neu“ setzt voraus, dass ein leeres Fahrzeug jederzeit umgehängt werden darf.
* Die längste Wartezeit zählt noch nicht abgeholte Aufträge am Ende des Laufs mit, ist also auch eine Frage der Lauflänge.

## Abgrenzung

`patiententransport-demo` vergleicht Zuweisungsregeln ohne Verkehr auf einer Fläche, `hungarian-demo` und `online-matching-demo` behandeln die Zuordnung ohne Bewegung,
`contract-net-demo` vergibt Aufträge dezentral. Hier geht es um das Zusammenspiel der Vergabe mit dem Fahren auf einer engen Fläche. Die Fahrzeuge fahren wie in
`takt-vorrang-demo`.

## Tests

`pytest tests/ -v` (160 Tests, lokal etwa eine Minute).

* **Orakel:** eine zweite, getrennt geschriebene Nachrechnung jeder Vergabe in kleinen Läufen (4 Fahrzeuge) aus dem Protokoll eines Laufs: Entfernungen aus networkx statt aus dem Rechenkern, die Zuordnungen
  durch Ausprobieren aller Möglichkeiten statt mit der Ungarischen Methode (dort wird die Wegsumme geprüft, nicht die Gleichstandsregel), dazu die
  Kennzahlen neu gezählt; alle fünf Regeln, beide Auftragsarten, beide Fahrordnungen.
* **Handfälle:** kleine Gänge mit von Hand ausgerechneten Vergaben, Grenzfälle, Gegenprobe zum Kern.
* **Kern:** die kopierten Dateien sind unverändert (Prüfsummen).
* **Aussagen:** die Zahlen dieser README in `tests/test_claims.py` aus `data/raster.json` nachgerechnet; Stichproben der Datei werden neu gerechnet. Die vollständige Neurechnung
  (`python tools/vorrechnen.py --check`) dauert viele Minuten und ist nicht Teil der Testläufe.
* **App:** AppTest (Standard, jeder Knopf, jede Auswahl, jeder Regler an beiden Grenzen, Permalink), Presets mit erwarteter Verdikt-Art, Verdikte, Layout, PDF, Draufsicht in Node.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `agv_rng.py`, `agv_karte.py`, `agv_bewegung.py`, `agv_verfahren.py`, `agv_szene.py`, `agv_draufsicht.html`, `ANIMATION.md` | gemeinsamer Rechenkern und Draufsicht der Linie, unverändert kopiert |
| `auf_vergabe.py` | die fünf Vergaberegeln |
| `auf_live.py` | die Rechnung eines Klicks, die Kennzahlen und die Szenen der Draufsicht |
| `tools/vorrechnen.py`, `data/raster.json` | erzeugt, speichert und prüft das Raster der Experimente |
| `auf_evaluation.py` | Raster lesen, Verdikte als reine Funktionen |
| `auf_constants.py`, `auf_presets.py`, `auf_layout.py` | Grenzen und Presets, Permalink, fester Kopf |
| `auf_visualization.py`, `auf_pdf_export.py` | Plotly-Abbildungen, PDF |
| `tests/` | siehe oben |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit, Tests |

## Bewusst nicht enthalten

* Verschiedene Fahrzeugarten, Ladestand, mehrere Aufträge je Fahrzeug, Fristen und Prioritäten.
* Eine dezentrale oder verzögerte Vergabe und lernende Vergaberegeln.
* Ein anderes Verfahren zum Fahren als PIBT, eine zweite Fläche, Beschleunigen, Drehen, Verspätungen.
* Jede Aussage über Neuheit oder über wirkliche Anlagen.

## Literatur

* H. W. Kuhn (1955): The Hungarian method for the assignment problem. Naval Research Logistics Quarterly 2, 83–97.
* H. Ma, J. Li, T. K. S. Kumar, S. Koenig (2017): Lifelong Multi-Agent Path Finding for Online Pickup and Delivery Tasks. AAMAS 2017, [arXiv:1705.10868](https://arxiv.org/abs/1705.10868).
* K. Okumura, M. Machida, X. Défago, Y. Tamura: Priority Inheritance with Backtracking for Iterative Multi-agent Path Finding, [arXiv:1901.11282](https://arxiv.org/abs/1901.11282).

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
