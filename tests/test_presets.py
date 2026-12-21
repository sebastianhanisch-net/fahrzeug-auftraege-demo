"""Presets und Permalink: Werte in den Grenzen, unbrauchbare Adresswerte fallen auf den Standard."""

import pytest

import auf_constants as C
import auf_presets as P


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_ist_vollstaendig_und_in_den_grenzen(name):
    preset = C.PRESETS[name]
    assert set(preset) == set(P.PRESET_KEYS) and C.PRESET_HELP[name]
    for key, state_key in P.PRESET_KEYS.items():
        spec = P.SETTING_SPECS[state_key]
        wert = preset[key]
        if spec.choices is not None:
            assert wert in spec.choices
        else:
            assert spec.lo <= wert <= spec.hi and (wert - spec.lo) % spec.step == 0


def test_erstes_preset_ist_die_voreinstellung():
    erstes = next(iter(C.PRESETS.values()))
    assert all(erstes[key] == P.SETTING_SPECS[state_key].default for key, state_key in P.PRESET_KEYS.items())


def test_presets_sind_verschieden():
    assert len({tuple(sorted(p.items())) for p in C.PRESETS.values()}) == len(C.PRESETS)


@pytest.mark.parametrize("state_key,roh,erwartet", [
    ("n_slider", "1000", C.N_MAX), ("n_slider", "-3", C.N_MIN), ("n_slider", "35", 32), ("n_slider", "abc", None),
    ("vorrat_slider", "13", 16), ("seed_input", "12", 12), ("seed_input", "1e3", None),
    ("a_select", "um", "um"), ("a_select", "quatsch", None), ("art_radio", "anfahrt", "anfahrt"), ("ordnung_radio", "rechts", None),
])
def test_adresswerte_werden_begrenzt_und_eingerastet(state_key, roh, erwartet):
    assert P.aus_text(P.SETTING_SPECS[state_key], roh) == erwartet
