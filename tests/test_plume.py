"""Tests for the far-field axisymmetric plume model."""

from __future__ import annotations

import itertools
from pathlib import Path

import pytest

from plume_sputter.config import SimConfig
from plume_sputter.plume import (
    evaluate_plume,
    integrate_beam_current_a,
    ion_energy_ev,
)

CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "configs"
    / "default_hall_plume.yaml"
)


@pytest.fixture(scope="module")
def cfg() -> SimConfig:
    return SimConfig.from_yaml(CONFIG_PATH)


def test_beam_current_conserved(cfg: SimConfig) -> None:
    integrated = integrate_beam_current_a(1.0, cfg.thruster)
    assert integrated == pytest.approx(
        cfg.thruster.beam_current_a, rel=0.01
    )


def test_inverse_square_scaling(cfg: SimConfig) -> None:
    near = evaluate_plume(1.0, 20.0, cfg.thruster)
    far = evaluate_plume(2.0, 20.0, cfg.thruster)
    assert near.current_density_a_m2 / far.current_density_a_m2 == (
        pytest.approx(4.0)
    )
    assert near.ion_flux_m2_s / far.ion_flux_m2_s == pytest.approx(4.0)


def test_angular_monotonicity(cfg: SimConfig) -> None:
    angles = range(0, 61, 5)
    densities = [
        evaluate_plume(1.0, float(angle), cfg.thruster).current_density_a_m2
        for angle in angles
    ]
    assert all(a > b for a, b in itertools.pairwise(densities))


@pytest.mark.parametrize("angle_deg", [100.0, 135.0, 180.0])
def test_backflow_cutoff(cfg: SimConfig, angle_deg: float) -> None:
    state = evaluate_plume(1.0, angle_deg, cfg.thruster)
    assert state.current_density_a_m2 == 0.0
    assert state.ion_flux_m2_s == 0.0


def test_ion_energy_scales_with_charge_state(cfg: SimConfig) -> None:
    single = ion_energy_ev(cfg.thruster)
    double_thruster = cfg.thruster.model_copy(update={"charge_state": 2})
    assert ion_energy_ev(double_thruster) == pytest.approx(2.0 * single)


@pytest.mark.parametrize(
    ("distance_m", "angle_deg"),
    [
        (0.0, 0.0),
        (-1.0, 0.0),
        (1.0, -1.0),
        (1.0, 181.0),
    ],
)
def test_invalid_inputs_raise(
    cfg: SimConfig, distance_m: float, angle_deg: float
) -> None:
    with pytest.raises(ValueError):
        evaluate_plume(distance_m, angle_deg, cfg.thruster)
