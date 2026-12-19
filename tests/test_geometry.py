"""Tests for thruster-to-panel geometry and impingement."""

from __future__ import annotations

import itertools
import math
from pathlib import Path

import pytest

from plume_sputter.config import SimConfig, TargetPanelConfig
from plume_sputter.geometry import (
    build_panel_geometry,
    evaluate_panel_impingement,
)

CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "configs"
    / "default_hall_plume.yaml"
)


def _target(**overrides: object) -> TargetPanelConfig:
    data: dict[str, object] = {
        "material": "fused_silica",
        "thickness_um": 100.0,
        "offset_axial_m": 1.0,
        "offset_radial_m": 0.0,
        "panel_length_m": 1.0,
        "panel_cant_angle_deg": 0.0,
        "grid_points": 11,
    }
    data.update(overrides)
    return TargetPanelConfig.model_validate(data)


def test_station_sampling() -> None:
    target = _target()
    points = build_panel_geometry(target)
    assert len(points) == target.grid_points
    assert points[0].station_m == 0.0
    assert points[-1].station_m == pytest.approx(target.panel_length_m)


def test_normal_incidence_on_axis() -> None:
    point = build_panel_geometry(_target())[0]
    assert point.plume_angle_deg == pytest.approx(0.0)
    assert point.incidence_angle_deg == pytest.approx(0.0)
    assert point.is_illuminated is True


def test_distance_and_angle_monotonic() -> None:
    points = build_panel_geometry(_target(offset_axial_m=1.0))
    distances = [point.distance_m for point in points]
    angles = [point.plume_angle_deg for point in points]
    assert all(a < b for a, b in itertools.pairwise(distances))
    assert all(a < b for a, b in itertools.pairwise(angles))


def test_edge_on_panel_is_not_illuminated() -> None:
    target = _target(
        panel_cant_angle_deg=90.0,
        offset_axial_m=1.0,
        offset_radial_m=0.0,
    )
    for point in build_panel_geometry(target):
        assert point.is_illuminated is False
        assert point.incidence_angle_deg == pytest.approx(90.0)


def test_impingement_on_default_config() -> None:
    cfg = SimConfig.from_yaml(CONFIG_PATH)
    results = evaluate_panel_impingement(cfg.target, cfg.thruster)
    assert len(results) == cfg.target.grid_points
    for point, state in results:
        assert point.distance_m > 0.0
        assert math.isfinite(state.current_density_a_m2)
        assert math.isfinite(state.ion_flux_m2_s)
        assert state.current_density_a_m2 >= 0.0
        assert state.ion_flux_m2_s >= 0.0
        assert state.ion_energy_ev > 0.0
