"""PDF-Zusammenfassung des eingestellten Laufs (fpdf2, Standardschrift: nur Zeichen aus Latin-1)."""

from fpdf import FPDF

import auf_constants as C
import auf_evaluation as ev

_ERSATZ = {"–": "-", "—": "-", "„": '"', "“": '"', "‚": "'", "‘": "'", "…": "...", "≥": ">=", "≤": "<=", "×": "x"}


def latin1(text: str) -> str:
    """Zeichen ersetzen, die die Standardschrift nicht kennt; Fettdruck-Sternchen entfernen."""
    for alt, neu in _ERSATZ.items():
        text = text.replace(alt, neu)
    return text.replace("**", "").encode("latin-1", "replace").decode("latin-1")


def build_pdf(einstellung, links, rechts, verdikt: str) -> bytes:
    """`einstellung`: auf_evaluation.Einstellung; `links`, `rechts`: Kennzahlen der beiden Regeln."""
    e = einstellung
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, latin1("Wer bekommt welchen Auftrag?"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin1("Fläche 26 x 16 mit 216 befahrbaren Feldern, %s, Auftragsart „%s“, %d Fahrzeuge, %d wartende Aufträge, "
                                "Zufalls-Seed %d. Ausgedachtes Modell, keine Betriebsdaten."
                                % (C.ORDNUNG_NAMEN[e.ordnung], C.ART_NAMEN[e.art], e.n, e.vorrat, e.seed)), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    breiten = (80, 55, 55)
    pdf.set_font("Helvetica", "B", 9)
    for text, breite in zip(("Kennzahl (ein Lauf)", C.REGEL_NAMEN[e.a], C.REGEL_NAMEN[e.b]), breiten):
        pdf.cell(breite, 7, latin1(text), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for reihe in ev.berichtszeilen(e.art, links, rechts):
        for text, breite in zip(reihe, breiten):
            pdf.cell(breite, 7, latin1(text), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin1(verdikt), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
