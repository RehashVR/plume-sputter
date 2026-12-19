"""Tests for plume-sputter configuration models and material data."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from plume_sputter.config import SimConfig
from plume_sputter.constants import TARGET_MATERIALS

CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "configs"
    / "default_hall_plume.yaml"
)


@pytest.fixture
def raw_config() -> dict:
    """The default YAML as a mutable dictionary."""
    return yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))


def test_default_yaml_loads() -> None:
    config = SimConfig.from_yaml(CONFIG_PATH)
    assert config.thruster.propellant == "xe"
    assert config.target.material == "fused_silica"
    assert config.mission.firing_hours == 4000.0


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("thruster", "discharge_voltage_v", -300.0),
        ("thruster", "beam_current_a", -4.5),
        ("thruster", "divergence_half_angle_deg", 86.0),
        ("thruster", "propellant", "argon"),
        ("target", "material", "unobtainium"),
        ("thruster", "unexpected_key", 1.0),
    ],
)
def test_invalid_values_raise(
    raw_config: dict, section: str, key: str, value: object
) -> None:
    data = copy.deepcopy(raw_config)
    data[section][key] = value
    with pytest.raises(ValidationError):
        SimConfig.model_validate(data)


@pytest.mark.parametrize("material", sorted(TARGET_MATERIALS))
def test_target_material_data_positive(material: str) -> None:
    entry = TARGET_MATERIALS[material]
    assert entry.density_kg_m3 > 0
    assert entry.surface_binding_energy_ev > 0
    assert entry.threshold_energy_ev > 0
    assert entry.default_thickness_um > 0
