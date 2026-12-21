"""Permalink (Begrenzen und Einrasten), Presets und Zufalls-Seed-Knopf (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import auf_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: int = None
    hi: int = None
    step: int = None
    choices: tuple = None


SETTING_SPECS = {
    "art_radio": SettingSpec("art", str, C.DEFAULT_ART, choices=C.ARTEN),
    "ordnung_radio": SettingSpec("ordnung", str, C.DEFAULT_ORDNUNG, choices=C.ORDNUNGEN),
    "n_slider": SettingSpec("n", int, C.DEFAULT_N, C.N_MIN, C.N_MAX, C.N_STEP),
    "vorrat_slider": SettingSpec("vorrat", int, C.DEFAULT_VORRAT, C.VORRAT_MIN, C.VORRAT_MAX, C.VORRAT_STEP),
    "a_select": SettingSpec("a", str, C.DEFAULT_REGEL_A, choices=C.REGELN),
    "b_select": SettingSpec("b", str, C.DEFAULT_REGEL_B, choices=C.REGELN),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX, 1),
}
PRESET_KEYS = {"art": "art_radio", "ordnung": "ordnung_radio", "n": "n_slider", "vorrat": "vorrat_slider", "a": "a_select", "b": "b_select",
               "seed": "seed_input"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def aus_text(spec: SettingSpec, roh: str):
    """Wert aus der Adresszeile: Auswahl nur, wenn sie vorkommt; Zahlen auf die Grenzen begrenzt und auf die Schrittweite eingerastet.
    None, wenn der Text nicht brauchbar ist."""
    if spec.choices is not None:
        return roh if roh in spec.choices else None
    try:
        wert = spec.caster(roh)
    except (ValueError, TypeError, OverflowError):
        return None
    wert = min(spec.hi, max(spec.lo, wert))
    return spec.lo + round((wert - spec.lo) / spec.step) * spec.step


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            wert = aus_text(spec, qp[spec.url_param])
            if wert is not None:
                st.session_state[state_key] = wert
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert (wie `aktives_preset`)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
