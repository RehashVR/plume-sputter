"""Tests for sputtering yield and erosion."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from plume_sputter.config import SimConfig
from plume_sputter.constants import TARGET_MATERIALS
from plume_sputter.geometry import (
    PanelPointGeometry,
    evaluate_panel_impingement,
)
from plume_sputter.plume import PlumePointState
from plume_sputter.sputtering import (
    angular_sputter_factor,
    compute_sputter_point,
    normal_sputter_yield,
)

CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "configs"
    / "default_hall_plume.yaml"
)


@pytest.fixture(scope="module")
def illuminated() -> tuple[PanelPointGeometry, PlumePointState]:
    cfg = SimConfig.from_yaml(CONFIG_PATH)
    for geom, plume in evaluate_panel_impingement(
        cfg.target, cfg.thruster
    ):
        if geom.is_illuminated:
            return geom, plume
    raise AssertionError("default config has no illuminated panel point")


def test_normal_yield_threshold_and_reference() -> None:
    material = TARGET_MATERIALS["fused_silica"]
    threshold = material.threshold_energy_ev
    assert normal_sputter_yield(threshold, material) == 0.0
    assert normal_sputter_yield(0.5 * threshold, material) == 0.0
    assert normal_sputter_yield(300.0, material) == pytest.approx(
        material.normal_yield_ref_atoms_ion
    )


def test_normal_yield_increases_with_energy() -> None:
    material = TARGET_MATERIALS["fused_silica"]
    low = normal_sputter_yield(100.0, material)
    mid = normal_sputter_yield(200.0, material)
    high = normal_sputter_yield(300.0, material)
    assert low < mid < high


def test_angular_factor_shape() -> None:
    material = TARGET_MATERIALS["fused_silica"]
    assert angular_sputter_factor(0.0, material) == pytest.approx(1.0)
    assert angular_sputter_factor(60.0, material) > 1.0
    assert angular_sputter_factor(90.0, material) == 0.0


def test_zero_hours_keeps_full_thickness(
    illuminated: tuple[PanelPointGeometry, PlumePointState],
) -> None:
    geom, plume = illuminated
    state = compute_sputter_point(
        geom, plume, TARGET_MATERIALS["fused_silica"], 100.0, 0.0
    )
    assert state.erosion_depth_um == 0.0
    assert state.remaining_thickness_um == 100.0
    assert state.is_perforated is False


def test_unilluminated_has_no_erosion(
    illuminated: tuple[PanelPointGeometry, PlumePointState],
) -> None:
    geom, plume = illuminated
    shadowed = dataclasses.replace(geom, is_illuminated=False)
    state = compute_sputter_point(
        shadowed, plume, TARGET_MATERIALS["fused_silica"], 100.0, 4000.0
    )
    assert state.sputtered_flux_atoms_m2_s == 0.0
    assert state.erosion_depth_um == 0.0
    assert state.remaining_thickness_um == 100.0


def test_gold_erodes_faster_than_fused_silica(
    illuminated: tuple[PanelPointGeometry, PlumePointState],
) -> None:
    geom, plume = illuminated
    gold = compute_sputter_point(
        geom, plume, TARGET_MATERIALS["gold"], 100.0, 1000.0
    )
    silica = compute_sputter_point(
        geom, plume, TARGET_MATERIALS["fused_silica"], 100.0, 1000.0
    )
    assert gold.erosion_rate_um_hr > silica.erosion_rate_um_hr


def test_perforation_clamps_thickness(
    illuminated: tuple[PanelPointGeometry, PlumePointState],
) -> None:
    geom, plume = illuminated
    state = compute_sputter_point(
        geom, plume, TARGET_MATERIALS["fused_silica"], 100.0, 1e12
    )
    assert state.remaining_thickness_um == 0.0
    assert state.is_perforated is True


def test_invalid_inputs_raise(
    illuminated: tuple[PanelPointGeometry, PlumePointState],
) -> None:
    geom, plume = illuminated
    material = TARGET_MATERIALS["fused_silica"]
    with pytest.raises(ValueError):
        normal_sputter_yield(-1.0, material)
    with pytest.raises(ValueError):
        angular_sputter_factor(100.0, material)
    with pytest.raises(ValueError):
        compute_sputter_point(geom, plume, material, 0.0, 1.0)
    with pytest.raises(ValueError):
        compute_sputter_point(geom, plume, material, 100.0, -1.0)
