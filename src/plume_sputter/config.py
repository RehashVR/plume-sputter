"""Validated configuration models for plume-sputter simulations.

SI units throughout: voltages in V, currents in A, lengths in m (panel
offsets and dimensions) or um (thickness/erosion), angles in degrees, and
time in hours. Ion and binding energies referenced by the material data are
in eV.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from plume_sputter.constants import PROPELLANTS, TARGET_MATERIALS


class ThrusterConfig(BaseModel):
    """Hall/thruster operating point and plume shape.

    Attributes:
        propellant: One of ``PROPELLANTS`` (``"xe"``, ``"kr"``, ``"n2"``).
        discharge_voltage_v: Discharge voltage, in V.
        beam_current_a: Beam current, in A.
        divergence_half_angle_deg: Plume divergence half-angle, in degrees.
        beam_flatness_exp: Super-Gaussian shape exponent (>= 1).
        charge_state: Ion charge state (>= 1).
    """

    model_config = ConfigDict(extra="forbid")

    propellant: str
    discharge_voltage_v: float = Field(gt=0)
    beam_current_a: float = Field(gt=0)
    divergence_half_angle_deg: float = Field(ge=1, le=85)
    beam_flatness_exp: float = Field(ge=1.0, default=2.0)
    charge_state: int = Field(ge=1, default=1)

    @field_validator("propellant")
    @classmethod
    def _known_propellant(cls, value: str) -> str:
        if value not in PROPELLANTS:
            raise ValueError(
                f"unknown propellant {value!r}; "
                f"expected one of {sorted(PROPELLANTS)}"
            )
        return value


class TargetPanelConfig(BaseModel):
    """A spacecraft surface panel exposed to the plume.

    Attributes:
        material: One of ``TARGET_MATERIALS``.
        thickness_um: Panel thickness, in um.
        offset_axial_m: Distance along the plume axis, in m (>= 0).
        offset_radial_m: Lateral offset from the plume axis, in m (>= 0).
        panel_length_m: Characteristic panel length, in m.
        panel_cant_angle_deg: Panel cant angle from the plume axis, in degrees.
        grid_points: Number of integration grid points per axis (>= 5).
    """

    model_config = ConfigDict(extra="forbid")

    material: str
    thickness_um: float = Field(gt=0)
    offset_axial_m: float = Field(ge=0)
    offset_radial_m: float = Field(ge=0)
    panel_length_m: float = Field(gt=0)
    panel_cant_angle_deg: float = Field(ge=0, le=90)
    grid_points: int = Field(ge=5, default=50)

    @field_validator("material")
    @classmethod
    def _known_material(cls, value: str) -> str:
        if value not in TARGET_MATERIALS:
            raise ValueError(
                f"unknown target material {value!r}; "
                f"expected one of {sorted(TARGET_MATERIALS)}"
            )
        return value


class MissionConfig(BaseModel):
    """Mission duration and erosion budget.

    Attributes:
        firing_hours: Thruster firing time, in hours.
        max_allowable_erosion_um: Erosion budget, in um.
        mission_name: Optional label for the simulation case.
    """

    model_config = ConfigDict(extra="forbid")

    firing_hours: float = Field(gt=0)
    max_allowable_erosion_um: float = Field(gt=0)
    mission_name: str = "unnamed"


class SimConfig(BaseModel):
    """Top-level simulation configuration.

    Attributes:
        thruster: Thruster operating point and plume shape.
        target: Exposed target panel.
        mission: Mission duration and erosion budget.
    """

    model_config = ConfigDict(extra="forbid")

    thruster: ThrusterConfig
    target: TargetPanelConfig
    mission: MissionConfig

    @model_validator(mode="after")
    def _erosion_budget_within_thickness(self) -> SimConfig:
        if (
            self.mission.max_allowable_erosion_um
            > self.target.thickness_um
        ):
            raise ValueError(
                "max_allowable_erosion_um must not exceed target thickness_um"
            )
        return self

    @classmethod
    def from_yaml(cls, path: str | Path) -> SimConfig:
        """Load and validate a simulation configuration from a YAML file."""
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return cls.model_validate(data)
