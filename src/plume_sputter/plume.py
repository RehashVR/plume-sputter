"""Far-field axisymmetric ion-plume expansion model.

The plume is modelled in the far field as a super-Gaussian angular profile
with inverse-square radial falloff. SI units are used throughout: distances in
metres (m), current density in A/m^2, ion flux in ions/(m^2 s), and ion energy
in electron-volts (eV).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.integrate import quad

from plume_sputter.config import ThrusterConfig
from plume_sputter.constants import E_CHARGE


@dataclass(frozen=True)
class PlumePointState:
    """Local plume conditions at one point.

    Attributes:
        distance_m: Radial distance ``r`` from the thruster exit centre, in m.
        angle_deg: Polar angle ``theta`` off the plume centreline, in degrees.
        current_density_a_m2: Local ion current density ``j(r, theta)``, A/m^2.
        ion_flux_m2_s: Local ion particle flux, ions/(m^2 s).
        ion_energy_ev: Effective ion kinetic energy, in eV.
    """

    distance_m: float
    angle_deg: float
    current_density_a_m2: float
    ion_flux_m2_s: float
    ion_energy_ev: float


def angular_profile(
    theta_rad: float,
    half_angle_rad: float,
    flatness_exp: float,
) -> float:
    """Normalized super-Gaussian angular shape (unit value on centreline).

    Args:
        theta_rad: Polar angle off the centreline, in radians.
        half_angle_rad: Divergence half-angle, in radians.
        flatness_exp: Super-Gaussian shape exponent (>= 1).

    Returns:
        The dimensionless profile value, or ``0.0`` beyond ``pi/2`` (the
        baseline model has no backflow).
    """
    theta = abs(theta_rad)
    if theta > math.pi / 2:
        return 0.0
    return math.exp(
        -((theta / half_angle_rad) ** (2.0 * flatness_exp))
    )


def centerline_intensity_a_sr(thruster: ThrusterConfig) -> float:
    """Centreline intensity ``j_0`` that conserves the beam current.

    The total forward-hemisphere current is

    ``I_beam = 2 * pi * integral_0^(pi/2) j_0 * profile(theta) * sin(theta) dtheta``

    so ``j_0 = I_beam / norm_integral``.

    Args:
        thruster: Thruster operating point and plume shape.

    Returns:
        Centreline intensity ``j_0``, in A/sr.
    """
    half_angle_rad = math.radians(thruster.divergence_half_angle_deg)
    flatness_exp = thruster.beam_flatness_exp

    def integrand(theta_rad: float) -> float:
        return angular_profile(
            theta_rad, half_angle_rad, flatness_exp
        ) * math.sin(theta_rad)

    norm_integral, _ = quad(integrand, 0.0, math.pi / 2)
    norm_integral *= 2.0 * math.pi
    return thruster.beam_current_a / norm_integral


def ion_energy_ev(thruster: ThrusterConfig) -> float:
    """Monoenergetic baseline ion energy, in eV.

    Approximated as ``charge_state * discharge_voltage_v``. This neglects the
    acceleration-zone potential drop and charge-exchange (CEX) ions.

    Args:
        thruster: Thruster operating point.

    Returns:
        Effective ion kinetic energy, in eV.
    """
    return thruster.charge_state * thruster.discharge_voltage_v


def evaluate_plume(
    distance_m: float,
    angle_deg: float,
    thruster: ThrusterConfig,
) -> PlumePointState:
    """Evaluate the far-field plume at a point.

    Args:
        distance_m: Radial distance from the thruster exit centre, in m (> 0).
        angle_deg: Polar angle off the centreline, in degrees (0 to 180).
        thruster: Thruster operating point and plume shape.

    Returns:
        The local plume state.

    Raises:
        ValueError: If ``distance_m <= 0`` or ``angle_deg`` is outside
            ``[0, 180]``.
    """
    if distance_m <= 0:
        raise ValueError("distance_m must be positive")
    if not 0.0 <= angle_deg <= 180.0:
        raise ValueError("angle_deg must be between 0 and 180")

    theta_rad = math.radians(angle_deg)
    half_angle_rad = math.radians(thruster.divergence_half_angle_deg)
    profile = angular_profile(
        theta_rad, half_angle_rad, thruster.beam_flatness_exp
    )
    j_0 = centerline_intensity_a_sr(thruster)
    current_density = (j_0 / distance_m**2) * profile
    ion_flux = current_density / (
        thruster.charge_state * E_CHARGE
    )

    return PlumePointState(
        distance_m=distance_m,
        angle_deg=angle_deg,
        current_density_a_m2=current_density,
        ion_flux_m2_s=ion_flux,
        ion_energy_ev=ion_energy_ev(thruster),
    )


def integrate_beam_current_a(
    distance_m: float,
    thruster: ThrusterConfig,
    num_angles: int = 361,
) -> float:
    """Integrate the current over the forward hemisphere at a radius.

    Computes ``2 * pi * r^2 * integral j(r, theta) * sin(theta) dtheta`` with
    the trapezoidal rule, as a conservation check.

    Args:
        distance_m: Sphere radius from the thruster exit centre, in m (> 0).
        thruster: Thruster operating point and plume shape.
        num_angles: Number of angular samples from 0 to ``pi/2``.

    Returns:
        Integrated beam current, in A.
    """
    if distance_m <= 0:
        raise ValueError("distance_m must be positive")

    theta_rad = np.linspace(0.0, math.pi / 2, num_angles)
    half_angle_rad = math.radians(thruster.divergence_half_angle_deg)
    profile = np.array(
        [
            angular_profile(t, half_angle_rad, thruster.beam_flatness_exp)
            for t in theta_rad
        ]
    )
    j_0 = centerline_intensity_a_sr(thruster)
    # The r^2 factor cancels the inverse-square falloff of j(r, theta).
    integrand = (
        2.0 * math.pi * j_0 * profile * np.sin(theta_rad)
    )
    return float(np.trapezoid(integrand, theta_rad))
