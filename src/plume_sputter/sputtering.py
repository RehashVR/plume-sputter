"""Energy- and angle-dependent sputtering yield and surface erosion.

The yield models here are simplified surrogates, not experimental fits. They
are calibrated so that the normal-incidence yield at the reference energy
matches the placeholder material data in :mod:`plume_sputter.constants`.

SI units are used for densities and rates; energies are in eV, angles in
degrees, thickness and erosion depths in micrometres (um), and erosion rates
in um/hr.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from plume_sputter.constants import AMU_KG, TargetMaterial
from plume_sputter.geometry import PanelPointGeometry
from plume_sputter.plume import PlumePointState

#: Normal-incidence reference energy for the yield surrogate, in eV.
_REF_ENERGY_EV = 300.0

#: Cosine below which an incidence is treated as grazing.
_GRAZING_COS = 1e-12


@dataclass(frozen=True)
class SputterPointState:
    """Sputtering and erosion at one panel point.

    Attributes:
        sputter_yield_atoms_ion: Effective yield ``Y(E, alpha)``, atoms/ion.
        sputtered_flux_atoms_m2_s: Target atoms ejected per area per second,
            atoms/(m^2 s).
        erosion_rate_um_hr: Local surface recession rate, in um/hr.
        erosion_depth_um: Cumulative erosion over the firing time, in um.
        remaining_thickness_um: Thickness left, clamped at >= 0, in um.
        is_perforated: True if the erosion depth reaches the thickness.
    """

    sputter_yield_atoms_ion: float
    sputtered_flux_atoms_m2_s: float
    erosion_rate_um_hr: float
    erosion_depth_um: float
    remaining_thickness_um: float
    is_perforated: bool


def _yield_shape(energy_ev: float, threshold_energy_ev: float) -> float:
    """Dimensionless threshold-scaled shape factor ``f(E)``."""
    ratio = threshold_energy_ev / energy_ev
    return (1.0 - ratio ** (2.0 / 3.0)) * (1.0 - ratio) ** 2


def normal_sputter_yield(
    energy_ev: float,
    material: TargetMaterial,
    ref_energy_ev: float = _REF_ENERGY_EV,
) -> float:
    """Normal-incidence sputter yield, in atoms/ion.

    Simplified threshold-scaled Bohdansky-style surrogate, calibrated so that
    ``normal_sputter_yield(300.0, material)`` equals the material reference
    yield. Pending experimental Yamamura/Bohdansky fits.

    Args:
        energy_ev: Incident ion energy, in eV (>= 0).
        material: Target material properties.
        ref_energy_ev: Calibration energy, in eV (must exceed the threshold).

    Returns:
        Yield in atoms/ion, or ``0.0`` at or below the threshold.

    Raises:
        ValueError: If ``energy_ev < 0`` or the reference is at/below the
            material threshold.
    """
    if energy_ev < 0.0:
        raise ValueError("energy_ev must be non-negative")
    if ref_energy_ev <= material.threshold_energy_ev:
        raise ValueError(
            "ref_energy_ev must exceed the material threshold energy"
        )
    if energy_ev <= material.threshold_energy_ev:
        return 0.0

    shape = _yield_shape(energy_ev, material.threshold_energy_ev)
    ref_shape = _yield_shape(ref_energy_ev, material.threshold_energy_ev)
    return material.normal_yield_ref_atoms_ion * (shape / ref_shape)


def angular_sputter_factor(
    incidence_angle_deg: float,
    material: TargetMaterial,
) -> float:
    """Generic Yamamura-style oblique-incidence yield enhancement.

    ``f = cos(a)^-1.6 * exp(-0.9 * (1/cos(a) - 1))``: 1 at normal incidence,
    peaks above 1 at oblique angles, and falls to 0 at grazing incidence.

    Args:
        incidence_angle_deg: Angle between the ion ray and the surface
            normal, in degrees, in [0, 90].
        material: Target material properties (reserved for material-specific
            angular fits).

    Returns:
        Dimensionless angular factor in [0, ~1.4].

    Raises:
        ValueError: If the angle is outside [0, 90].
    """
    if not 0.0 <= incidence_angle_deg <= 90.0:
        raise ValueError("incidence_angle_deg must be between 0 and 90")

    cos_a = math.cos(math.radians(incidence_angle_deg))
    if incidence_angle_deg == 90.0 or cos_a <= _GRAZING_COS:
        return 0.0

    return (cos_a**-1.6) * math.exp(-0.9 * (1.0 / cos_a - 1.0))


def _zero_state(thickness_um: float) -> SputterPointState:
    """No-erosion state that leaves the panel intact."""
    return SputterPointState(
        sputter_yield_atoms_ion=0.0,
        sputtered_flux_atoms_m2_s=0.0,
        erosion_rate_um_hr=0.0,
        erosion_depth_um=0.0,
        remaining_thickness_um=thickness_um,
        is_perforated=False,
    )


def compute_sputter_point(
    geom: PanelPointGeometry,
    plume: PlumePointState,
    material: TargetMaterial,
    thickness_um: float,
    firing_hours: float,
) -> SputterPointState:
    """Compute yield and erosion at one illuminated or shadowed point.

    Args:
        geom: Panel point geometry.
        plume: Local plume state at the point.
        material: Target material properties.
        thickness_um: Panel thickness, in um (> 0).
        firing_hours: Firing duration, in hours (>= 0).

    Returns:
        The local sputtering and erosion state.

    Raises:
        ValueError: If ``thickness_um <= 0`` or ``firing_hours < 0``.
    """
    if thickness_um <= 0.0:
        raise ValueError("thickness_um must be positive")
    if firing_hours < 0.0:
        raise ValueError("firing_hours must be non-negative")

    if not geom.is_illuminated or plume.ion_flux_m2_s <= 0.0:
        return _zero_state(thickness_um)

    flux_eff = plume.ion_flux_m2_s * math.cos(
        math.radians(geom.incidence_angle_deg)
    )
    yield_eff = normal_sputter_yield(
        plume.ion_energy_ev, material
    ) * angular_sputter_factor(geom.incidence_angle_deg, material)

    sputtered_flux = flux_eff * yield_eff
    n_target_m3 = material.density_kg_m3 / (
        material.atomic_mass_amu * AMU_KG
    )
    erosion_rate_m_s = sputtered_flux / n_target_m3
    erosion_rate_um_hr = erosion_rate_m_s * 1e6 * 3600.0
    erosion_depth_um = erosion_rate_um_hr * firing_hours

    return SputterPointState(
        sputter_yield_atoms_ion=yield_eff,
        sputtered_flux_atoms_m2_s=sputtered_flux,
        erosion_rate_um_hr=erosion_rate_um_hr,
        erosion_depth_um=erosion_depth_um,
        remaining_thickness_um=max(thickness_um - erosion_depth_um, 0.0),
        is_perforated=erosion_depth_um >= thickness_um,
    )
