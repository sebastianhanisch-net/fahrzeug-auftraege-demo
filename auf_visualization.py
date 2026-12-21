"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.

Die Funktionen bekommen fertige Zeilen aus `auf_evaluation` (eine je Regel bzw. je Regel und x-Wert) und rechnen nichts."""

import plotly.graph_objects as go

import auf_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_linien(reihen, x_titel: str, y_titel: str = "Aufträge je Takt"):
    """reihen: {Regel: [(x, y), ...]}; eine Linie je Regel. Die x-Werte sind Kategorien, damit nur gerechnete Punkte auf der Achse stehen."""
    fig = go.Figure()
    for regel, punkte in reihen.items():
        fig.add_trace(go.Scatter(
            x=[str(x) for x, _ in punkte], y=[y for _, y in punkte], mode="lines+markers", name=C.REGEL_KURZ[regel],
            line=dict(color=C.REGEL_FARBEN[regel], width=3, dash="dot" if regel in ("ung", "stau") else "solid"),
            hovertemplate="%{x}: %{y:.3f}<extra>" + C.REGEL_KURZ[regel] + "</extra>"))
    fig.update_xaxes(title_text=x_titel, type="category")
    fig.update_yaxes(title_text=y_titel, rangemode="tozero")
    return _base(fig)


def build_strecke(zeilen):
    """zeilen: [(Regel, Leerfahrt, Lastfahrt)] in Feldern je erledigtem Auftrag; waagerechte gestapelte Balken."""
    namen = [C.REGEL_KURZ[r] for r, _, _ in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=namen, x=[leer for _, leer, _ in zeilen], orientation="h", name="leer zum Auftrag", marker_color="#e0a040",
                         hovertemplate="%{y}: %{x:.1f} Felder leer<extra></extra>"))
    fig.add_trace(go.Bar(y=namen, x=[last for _, _, last in zeilen], orientation="h", name="mit Last", marker_color="#4c78a8",
                         hovertemplate="%{y}: %{x:.1f} Felder mit Last<extra></extra>"))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title_text="gefahrene Felder je erledigtem Auftrag")
    return _base(fig, 300)


def build_karten(zeilen):
    """zeilen: [(Regel, Durchsatz frei, Durchsatz Einbahn)]; zwei Balken je Regel."""
    namen = [C.REGEL_KURZ[r] for r, _, _ in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=namen, y=[f for _, f, _ in zeilen], name=C.ORDNUNG_NAMEN["frei"], marker_color="#2F6B65",
                         hovertemplate="%{x}: %{y:.3f}<extra>freie Gänge</extra>"))
    fig.add_trace(go.Bar(x=namen, y=[e for _, _, e in zeilen], name=C.ORDNUNG_NAMEN["einbahn"], marker_color="#e0a040",
                         hovertemplate="%{x}: %{y:.3f}<extra>Einbahn</extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Aufträge je Takt", rangemode="tozero")
    return _base(fig)
