"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import auf_constants as C
import auf_evaluation as ev
import auf_live as L

#: Art des Verdikts je Preset (Zufalls-Seed 1).
ERWARTET = {
    "Transport (Voreinstellung)": "success",
    "Nur hinfahren": "success",
    "Kein Vorrat": "success",
    "Einbahngänge": "success",
    "Stauaufschlag": "warning",          # 18,4 % weniger in diesem Lauf
}

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_die_erwartete_verdikt_art(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    p = C.PRESETS[name]
    a, b = (L.rechne(p["art"], p["ordnung"], p["n"], p["vorrat"], p[seite_], p["seed"])[0] for seite_ in ("a", "b"))
    kind, text = ev.verdikt_lauf(p["art"], p["a"], p["b"], a, b)
    assert kind == ERWARTET[name]
    assert any(text == el.value for el in getattr(at, kind)), [el.value for el in getattr(at, kind)]


def test_permalink_setzt_die_regler_und_begrenzt_werte():
    at = AppTest.from_file(APP_PATH)
    at.query_params.update({"art": "anfahrt", "ordnung": "einbahn", "n": "1000", "vorrat": "3", "a": "stau", "b": "quatsch", "seed": "7"})
    at.run(timeout=TIMEOUT)
    assert not at.exception
    werte = {key: at.session_state[key] for key in ("art_radio", "ordnung_radio", "n_slider", "vorrat_slider", "a_select", "b_select", "seed_input")}
    assert werte == {"art_radio": "anfahrt", "ordnung_radio": "einbahn", "n_slider": C.N_MAX, "vorrat_slider": 0, "a_select": "stau",
                     "b_select": C.DEFAULT_REGEL_B, "seed_input": 7}


def test_gleiche_regel_links_und_rechts_wird_benannt():
    at = _fresh_app()
    at.sidebar.selectbox(key="b_select").set_value("alt").run(timeout=TIMEOUT)
    assert not at.exception
    assert any("dieselbe Regel" in el.value for el in at.info)


def test_every_selectbox_and_radio_choice_does_not_raise():
    for art, key, werte in (("radio", "art_radio", C.ARTEN), ("radio", "ordnung_radio", C.ORDNUNGEN), ("selectbox", "a_select", C.REGELN),
                            ("selectbox", "b_select", C.REGELN)):
        for wert in werte:
            at = _fresh_app()
            getattr(at.sidebar, art)(key=key).set_value(wert).run(timeout=TIMEOUT)
            assert not at.exception, (key, wert, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])
