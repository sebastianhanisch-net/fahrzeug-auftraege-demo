"""Wer bekommt welchen Auftrag? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Achtes Stück der Linie „Viele Fahrzeuge, eine Fläche“: Die Ziele sind nicht mehr zufällig vorgegeben, sondern eine Zentrale vergibt wartende Aufträge
an die Fahrzeuge (ältester zuerst, nächster, gemeinsame Zuordnung mit der Ungarischen Methode, Umhängen in jedem Takt, Stauaufschlag).

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import auf_constants as C
import auf_evaluation as ev
import auf_live as L
from agv_szene import seite
from auf_layout import dunkles_design, kopf_css
from auf_pdf_export import build_pdf
from auf_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from auf_visualization import build_karten, build_linien, build_strecke

st.set_page_config(page_title="Wer bekommt welchen Auftrag? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner="Ein Lauf wird gerechnet ...", max_entries=48)
def _klick(art, ordnung, n, vorrat, regel, seed):
    return L.klick(art, ordnung, n, vorrat, regel, seed, C.FENSTER_VON, C.FENSTER_BIS)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in auf_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📦 Wer bekommt welchen Auftrag?")
st.markdown(
    """
Viele Fahrzeuge teilen sich eine Fläche mit **schmalen Gängen**. In den bisherigen Stücken der Linie waren die Ziele **zufällig
vorgegeben**. Hier **vergibt eine Zentrale wartende Aufträge**: den ältesten zuerst, den nächsten, alle gerade freien Fahrzeuge gemeinsam
(**Ungarische Methode**), in jedem Takt neu, oder mit einem Aufschlag gegen Gedränge. Die Frage ist, wie viel das ausmacht und wovon es abhängt.

Weiter unten: fünf **🔬 Experimente** über viele Läufe, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die Auftragsvergabe", expanded=True):
    st.markdown(
        """
1. **Die Fläche** ist ein Raster von 26 mal 16 Feldern mit 216 befahrbaren Feldern und Gängen, die nur ein Fahrzeug breit sind, wahlweise frei in
   beide Richtungen oder als Einbahnen.
2. **Ein Auftrag** ist entweder „Abholfeld, dann Abgabefeld“ (**Abholen und bringen**) oder nur ein Zielfeld (**Nur hinfahren**, wie in den anderen
   Stücken). Es warten immer so viele Aufträge wie eingestellt (der **Vorrat**); für jeden erledigten kommt ein neuer. Die Folge der Aufträge ist
   bei gleichem Zufalls-Seed für jede Regel dieselbe.
3. **Die Regel** bestimmt, welches freie Fahrzeug welchen wartenden Auftrag bekommt. Beim Abholen und Bringen wählt sie nur, **wer abholt**;
   die Lastfahrt liegt fest.
4. **Gefahren** wird bei allen Regeln gleich: **PIBT** entscheidet in jedem Takt für alle Fahrzeuge, ohne Zusammenstoß (`takt-vorrang-demo`).
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Aufgabe**")
    art = st.radio("Auftragsart", C.ARTEN, format_func=C.ART_NAMEN.get, key="art_radio",
                   help="„Abholen und bringen“: Die Regel wählt nur den Abholer. „Nur hinfahren“: Ein Auftrag ist ein Zielfeld.")
    ordnung = st.radio("Gänge", C.ORDNUNGEN, format_func=C.ORDNUNG_NAMEN.get, key="ordnung_radio")
    st.markdown("**Flotte und Aufträge**")
    n = st.slider("Fahrzeuge", *bounds("n_slider"), step=C.N_STEP, key="n_slider", help="Wie viele Fahrzeuge gleichzeitig auf der Fläche sind.")
    vorrat = st.slider("Wartende Aufträge (Vorrat)", *bounds("vorrat_slider"), step=C.VORRAT_STEP, key="vorrat_slider",
                       help="So viele Aufträge warten immer auf ein Fahrzeug. Bei 0 stehen beim Freiwerden nur die eben entstandenen zur Wahl "
                            "(„Jeden Takt neu“ verteilt auch vergebene, noch nicht abgeholte Aufträge neu).")
    st.markdown("**Regeln im Vergleich**")
    regel_a = st.selectbox("Linkes Feld", C.REGELN, format_func=C.REGEL_NAMEN.get, key="a_select")
    regel_b = st.selectbox("Rechtes Feld", C.REGELN, format_func=C.REGEL_NAMEN.get, key="b_select")
    st.markdown("**Zufall**")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1,
                           help="Legt Startfelder und die Folge der Aufträge fest, für beide Regeln gleich.")
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)

sync_query_params({"art_radio": art, "ordnung_radio": ordnung, "n_slider": int(n), "vorrat_slider": int(vorrat), "a_select": regel_a,
                   "b_select": regel_b, "seed_input": int(seed)})

e = ev.Einstellung(art, ordnung, int(n), int(vorrat), regel_a, regel_b, int(seed))
links = _klick(e.art, e.ordnung, e.n, e.vorrat, e.a, e.seed)
rechts = _klick(e.art, e.ordnung, e.n, e.vorrat, e.b, e.seed)
ka, kb = links.kennzahlen, rechts.kennzahlen

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")


def _delta(wert, bezug, stellen):
    d = wert - bezug
    return ("+" if d >= 0 else "") + ev.zahl(d, stellen)


m1, m2, m3, m4 = st.columns(4)
m1.metric("Aufträge je Takt, links", ev.zahl(ka.durchsatz, 3))
m2.metric("Aufträge je Takt, rechts", ev.zahl(kb.durchsatz, 3), delta=_delta(kb.durchsatz, ka.durchsatz, 3))
m3.metric("Leere Felder je Auftrag, links", ev.zahl(ka.leer, 1))
m4.metric("Leere Felder je Auftrag, rechts", ev.zahl(kb.leer, 1), delta=_delta(kb.leer, ka.leer, 1), delta_color="inverse")
st.caption("Je Regel ein Lauf über %d Takte mit den Einstellungen der Seitenleiste; gezählt werden die Takte %d bis %d, alle Fahrzeuge zusammen. „Leer“ sind die Felder, "
           "die ohne Last gefahren werden, je erledigtem Auftrag." % (L.SCHRITTE, L.WARM, L.SCHRITTE - 1))

# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

felder = [(C.REGEL_NAMEN[regel], dict(s.szene, untertitel="%s, %s." % (C.ART_NAMEN[e.art], C.ORDNUNG_NAMEN[e.ordnung])))
          for regel, s in ((e.a, links), (e.b, rechts))]
st.iframe(seite(felder, dunkles_design()), height="content")
st.caption("Takt %d bis %d; in beiden Feldern gleiche Startfelder bei Takt 0 und gleiche Auftragsfolge. %sEin Tipp auf ein Fahrzeug zeigt sein Ziel. Der Zähler "
           "zählt die im Ausschnitt erledigten Aufträge."
           % (C.FENSTER_VON, C.FENSTER_BIS, "Ein dicker Ring („hervorgehoben“) heißt beladen. " if e.art == "bringen" else ""))

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie viel macht die Vergabe aus?")
kind, text = ev.verdikt_lauf(e.art, e.a, e.b, ka, kb)
getattr(st, kind)(text)
verdikt_text = text

st.download_button(
    "📄 Ergebnis als PDF", data=lambda: build_pdf(e, ka, kb, verdikt_text), file_name="wer-bekommt-welchen-auftrag.pdf", mime="application/pdf",
    key="pdf_button", on_click="ignore",
)

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

n_r = ev.naechstes(e.n, C.RASTER_N)
v_r = ev.naechstes(e.vorrat, C.RASTER_VORRAT)
st.caption("Die Experimente sind vorgerechnet: je Punkt Mittel (längste Wartezeit: Median) aus %d Läufen (Zufalls-Seeds %d bis %d). Sie folgen Ihren Reglern für Auftragsart, "
           "Gänge, Fahrzeuge und Vorrat, soweit vorgerechnet: Fahrzeuge %s, Vorrat %s. Hier gelten %d Fahrzeuge und Vorrat %d."
           % (len(C.RASTER_SEEDS), C.RASTER_SEEDS[0], C.RASTER_SEEDS[-1], ", ".join(map(str, C.RASTER_N)), ", ".join(map(str, C.RASTER_VORRAT)),
              n_r, v_r))

st.subheader("🔬 Experiment 1: Gibt es überhaupt etwas zu wählen?")
st.caption("%s, %s, %d Fahrzeuge: Aufträge je Takt nach Vorrat." % (C.ART_NAMEN[e.art], C.ORDNUNG_NAMEN[e.ordnung], n_r))
reihen = ev.reihen_vorrat(e.art, e.ordnung, n_r)
st.plotly_chart(build_linien(reihen, "wartende Aufträge (Vorrat)"), width="stretch", key="vorrat_chart")
kind, text = ev.verdikt_vorrat(reihen)
getattr(st, kind)(text)

st.subheader("🔬 Experiment 2: Welchen Teil der Strecke ändert die Regel?")
st.caption("%s, %d Fahrzeuge, Vorrat %d: gefahrene Felder je erledigtem Auftrag, links mit Lastfahrt, rechts nur Anfahrt."
           % (C.ORDNUNG_NAMEN[e.ordnung], n_r, v_r))
s_bringen, s_anfahrt = ev.strecken("bringen", e.ordnung, n_r, v_r), ev.strecken("anfahrt", e.ordnung, n_r, v_r)
c1, c2 = st.columns(2)
with c1:
    st.markdown("**Abholen und bringen**")
    st.plotly_chart(build_strecke(s_bringen), width="stretch", key="strecke_bringen_chart")
with c2:
    st.markdown("**Nur hinfahren**")
    st.plotly_chart(build_strecke(s_anfahrt), width="stretch", key="strecke_anfahrt_chart")
kind, text = ev.verdikt_strecke(
    s_bringen, s_anfahrt,
    {r: ev.mittel("bringen", e.ordnung, n_r, v_r, r) for r in C.REGELN},
    {r: ev.mittel("anfahrt", e.ordnung, n_r, v_r, r) for r in C.REGELN},
)
getattr(st, kind)(text)

st.subheader("🔬 Experiment 3: Dreht sich die Rangfolge auf Einbahngängen?")
st.caption("%s, %d Fahrzeuge, Vorrat %d: Aufträge je Takt auf beiden Fahrordnungen." % (C.ART_NAMEN[e.art], n_r, v_r))
karten_zeilen = ev.karten(e.art, n_r, v_r)
st.plotly_chart(build_karten(karten_zeilen), width="stretch", key="karten_chart")
kind, text = ev.verdikt_karten(karten_zeilen)
getattr(st, kind)(text)

st.subheader("🔬 Experiment 4: Lohnt der Aufschlag gegen Gedränge?")
st.caption("%s, %s, Vorrat %d: Aufträge je Takt über die Fahrzeugzahl. Der Aufschlag zählt für jedes fremde Ziel im Umkreis von 3 Feldern "
           "2 Felder zusätzlich." % (C.ART_NAMEN[e.art], C.ORDNUNG_NAMEN[e.ordnung], v_r))
flotte = ev.reihen_flotte(e.art, e.ordnung, v_r)
st.plotly_chart(build_linien({r: flotte[r] for r in ("nah", "stau")}, "Fahrzeuge"), width="stretch", key="stau_chart")
kind, text = ev.verdikt_stau(flotte)
getattr(st, kind)(text)

st.subheader("🔬 Experiment 5: Lässt eine Regel Aufträge liegen?")
st.caption("%s, %s, %d Fahrzeuge, Vorrat %d. Gezählt wird vom Entstehen eines Auftrags bis ein Fahrzeug am %s ist."
           % (C.ART_NAMEN[e.art], C.ORDNUNG_NAMEN[e.ordnung], n_r, v_r, "Abholfeld" if e.art == "bringen" else "Zielfeld"))
warte = ev.warte_zeilen(e.art, e.ordnung, n_r, v_r)
st.table({"Regel": [C.REGEL_NAMEN[z["regel"]] for z in warte],
          "mittlere Wartezeit (Takte)": [ev.zahl(z["wartezeit"], 1) for z in warte],
          "95 % warten höchstens": [ev.zahl(z["p95"], 0) for z in warte],
          "längste Wartezeit (Median der Läufe)": [ev.zahl(z["aeltester"], 0) for z in warte]})
kind, text = ev.verdikt_warten(warte)
getattr(st, kind)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Ein leeres Fahrzeug darf jederzeit umgehängt werden** („in jedem Takt neu“) | Ein Fahrzeug, das seinen Auftrag nicht mehr abgeben kann (etwa schon reserviert oder beladen), bleibt bei ihm; dann entfällt der Vorteil des Umhängens ganz oder teilweise (nicht gemessen). | - |
| **Alle Fahrzeuge können jeden Auftrag** | Verschiedene Fahrzeugarten, Ladestand und Ladekapazität schränken die Zuordnung ein; das ist hier nicht nachgebildet. | - |
| **Auftragsorte sind zufällig und gleichmäßig verteilt, ohne Frist und Vorrang** | Häufige Übergabeplätze, Fristen und Prioritäten sind nicht gemessen; „ältester zuerst“ dient dort anderen Zielen als dem Durchsatz. | `patiententransport-demo` (Regeln mit Notfällen, ohne Fläche) |
| **Ein Takt ist ein Feld; Laden, Entladen und Drehen kosten nichts** | Mit Übergabezeiten steigt der Anteil, den die Vergabe nicht ändern kann; nicht gemessen. | - |
| **Die Zentrale kennt alle Positionen sofort** | Verzögerte oder dezentrale Vergabe ist nicht nachgebildet. | `contract-net-demo` (dezentrale Vergabe) |
| **Ein Verfahren zum Fahren (PIBT)** | Mit anderer Absprache (Reservieren, Ausweichen, Warten) kann sich das Bild ändern; nicht gemessen. | `wege-absprache-demo` (Verfahrenswahl) |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Standorte der freien Fahrzeuge und die Abholfelder der wartenden Aufträge; gesucht ist, wer welchen Auftrag nimmt.
Die Zuordnung mit der kleinsten Wegsumme ist ein **lineares Zuordnungsproblem**.

| Zeichen | Bedeutung |
|---|---|
| $F$ | Fahrzeuge, die eine Wahl bekommen |
| $A$ | wartende (nicht abgeholte) Aufträge |
| $d_{ia}$ | kürzester Weg in Feldern vom Standort von $i$ zum Abholfeld von $a$, entlang der erlaubten Richtungen |
| $x_{ia}$ | 1, wenn $i$ den Auftrag $a$ bekommt |
| $N$ | Zahl der Fahrzeuge |
| $D$ | erledigte Aufträge je Takt |
| $s$ | Anteil der Fahrzeug-Takte ohne Bewegung |
| $L$, $B$ | leer und mit Last gefahrene Felder je erledigtem Auftrag |

**Zuordnung.** $\min \sum_{i \in F} \sum_{a \in A} d_{ia}\, x_{ia}$ mit $\sum_a x_{ia} \le 1$, $\sum_i x_{ia} \le 1$ und
$\sum_{i,a} x_{ia} = \min(|F|, |A|)$, $x_{ia} \in \{0,1\}$. Gerechnet wird mit `scipy.optimize.linear_sum_assignment`, einem exakten
Verfahren, das mit der Ungarischen Methode verwandt ist.

**Die Regeln.** *Ältester zuerst*: Die freien Fahrzeuge in ihrer Nummernfolge nehmen je den ältesten wartenden Auftrag. *Nächster Auftrag*: je den mit
kleinstem $d_{ia}$ (bei Gleichstand den älteren). *Freie gemeinsam*: die obige Zuordnung über die im selben Takt freien Fahrzeuge. *Jeden Takt neu*:
dieselbe Zuordnung über alle leeren Fahrzeuge und alle nicht abgeholten Aufträge, in jedem Takt; bei gleicher Summe behält jeder seinen Auftrag.
*Stauaufschlag*: $d_{ia} + 2 \cdot k_a$, wobei $k_a$ die Zahl der Ziele anderer Fahrzeuge im Gitterabstand höchstens 3 vom Abholfeld ist.

**Warum die Strecke zählt.** Jedes Fahrzeug fährt in einem Takt höchstens ein Feld. Über die gewerteten Takte gilt deshalb
$$D = \frac{N\,(1 - s)}{L + B}.$$
Mehr Aufträge je Takt bekommt eine Regel nur über weniger gefahrene Felder je Auftrag oder weniger Stehen. Bei der Lastfahrt legt die
Aufgabe Start und Ziel fest; die gefahrene Länge $B$ kann sich je Regel etwas unterscheiden.

**Literatur.** H. W. Kuhn (1955): The Hungarian method for the assignment problem. Naval Research Logistics Quarterly 2, 83–97. H. Ma, J. Li,
T. K. S. Kumar, S. Koenig (2017): Lifelong Multi-Agent Path Finding for Online Pickup and Delivery Tasks. AAMAS 2017; frei zugänglich als
[arXiv:1705.10868](https://arxiv.org/abs/1705.10868). K. Okumura, M. Machida, X. Défago, Y. Tamura: Priority Inheritance with Backtracking for
Iterative Multi-agent Path Finding, [arXiv:1901.11282](https://arxiv.org/abs/1901.11282) (PIBT).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
