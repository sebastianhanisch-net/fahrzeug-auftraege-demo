"""Konstanten: Regler-Grenzen, Raster der Vorrechnung, Namen, Farben und Presets."""

from auf_vergabe import ARTEN, REGELN

ORDNUNGEN = ("frei", "einbahn")

# ------------------------------------------------------------ Regler
N_MIN, N_MAX, N_STEP, DEFAULT_N = 8, 64, 8, 32
VORRAT_MIN, VORRAT_MAX, VORRAT_STEP, DEFAULT_VORRAT = 0, 32, 8, 32
SEED_MAX, DEFAULT_SEED = 999999, 1
DEFAULT_ART, DEFAULT_ORDNUNG = "bringen", "frei"
DEFAULT_REGEL_A, DEFAULT_REGEL_B = "alt", "um"

# ------------------------------------------------------------ Vorrechnung
RASTER_N = (8, 16, 32, 48, 64)
RASTER_VORRAT = (0, 8, 32)
RASTER_SEEDS = tuple(range(31800, 31820))

# ------------------------------------------------------------ Draufsicht
FENSTER_VON, FENSTER_BIS = 200, 320        # gezeigte Takte

REGEL_NAMEN = {
    "alt": "Ältester zuerst",
    "nah": "Nächster Auftrag",
    "ung": "Freie gemeinsam (Ungarisch)",
    "um": "Jeden Takt neu (Ungarisch)",
    "stau": "Nächster mit Stauaufschlag",
}
REGEL_KURZ = {"alt": "Ältester", "nah": "Nächster", "ung": "Gemeinsam", "um": "Jeden Takt neu", "stau": "Stauaufschlag"}
REGEL_FARBEN = {"alt": "#8a8a8a", "nah": "#4c78a8", "ung": "#72b7b2", "um": "#2F6B65", "stau": "#e45756"}
ART_NAMEN = {"bringen": "Abholen und bringen", "anfahrt": "Nur hinfahren"}
ORDNUNG_NAMEN = {"frei": "Freie Gänge", "einbahn": "Einbahngänge"}
ORDNUNG_DATIV = {"frei": "auf freien Gängen", "einbahn": "auf Einbahngängen"}

_STANDARD = {"art": DEFAULT_ART, "ordnung": DEFAULT_ORDNUNG, "n": DEFAULT_N, "vorrat": DEFAULT_VORRAT, "a": DEFAULT_REGEL_A,
             "b": DEFAULT_REGEL_B, "seed": DEFAULT_SEED}
PRESETS = {
    "Transport (Voreinstellung)": _STANDARD,
    "Nur hinfahren": {**_STANDARD, "art": "anfahrt"},
    "Kein Vorrat": {**_STANDARD, "vorrat": 0, "b": "nah"},
    "Einbahngänge": {**_STANDARD, "ordnung": "einbahn"},
    "Stauaufschlag": {**_STANDARD, "art": "anfahrt", "n": 64, "a": "nah", "b": "stau"},
}
PRESET_HELP = {
    "Transport (Voreinstellung)": "32 Fahrzeuge holen und bringen, 32 Aufträge warten: der älteste zuerst gegen das Umhängen in jedem Takt.",
    "Nur hinfahren": "Ein Auftrag ist nur ein Zielfeld, wie in den anderen Stücken: Die Regel bestimmt die ganze Strecke.",
    "Kein Vorrat": "Kein Auftrag wartet: Gewählt werden kann nur unter Fahrzeugen, die im selben Takt frei werden.",
    "Einbahngänge": "Dasselbe wie die Voreinstellung, aber alle Gänge sind Einbahnen.",
    "Stauaufschlag": "64 Fahrzeuge, nur hinfahren: nächster Auftrag gegen den Aufschlag für Ziele in der Nachbarschaft.",
}

__all__ = ["ARTEN", "REGELN", "ORDNUNGEN"]
