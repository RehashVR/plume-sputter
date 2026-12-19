"""Thruster-to-panel surface geometry and impingement.

Coordinate convention (axial-radial plane):

* The thruster exit centre is the origin ``(z=0, r=0)`` and the plume axis
  points along ``+z`` (axial).
* The target panel starts at ``(offset_axial_m, offset_radial_m)`` and extends
  along its tangent, tilted by ``panel_cant_angle_deg`` from ``+r`` toward
  ``+z``: ``tangent = (sin(cant), cos(cant))`` in ``(z, r)``.
* ``cant = 0`` deg is perpendicular to the plume axis (the panel faces straight
  back toward ``-z`` / the thruster); ``cant = 90`` deg runs parallel to the
  plume axis (facing inward toward ``-r``).
* The inward-facing (thruster-side) unit normal is
  ``normal = (-cos(cant), sin(cant))``, which is orthogonal to the tangent.

All lengths are in metres (m) and angles in degrees unless a name says rad.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from plume_sputter.config import TargetPanelConfig, ThrusterConfig
from plume_sputter.plume import PlumePointState, evaluate_plume

#: Cosine threshold below which a ray is treated as grazing (not illuminated).
_GRAZING_EPS = 1e-12


@dataclass(frozen=True)
class PanelPointGeometry:
    """Geometry of one sampled point on the panel.

    Attributes:
        station_m: Position ``s`` along the panel from its root, in m.
        z_m: Axial coordinate, in m.
        r_m: Radial coordinate, in m.
        distance_m: Distance from the thruster exit centre, in m.
        plume_angle_deg: Polar angle off ``+z``, in degrees, in [0, 180].
        incidence_angle_deg: Angle between the incoming ion ray and the
            surface normal, in degrees, in [0, 90]. ``0`` is a normal hit,
            ``90`` is grazing or backside.
        is_illuminated: True iff the front face sees the thruster exit
            (``cos_incidence > 0`` and ``plume_angle_deg <= 90``).
    """

    station_m: float
    z_m: float
    r_m: float
    distance_m: float
    plume_angle_deg: float
    incidence_angle_deg: float
    is_illuminated: bool


def _panel_normal(cant_deg: float) -> tuple[float, float]:
    """Inward-facing unit normal ``(-cos(cant), sin(cant))`` in ``(z, r)``."""
    cant_rad = math.radians(cant_deg)
    return (-math.cos(cant_rad), math.sin(cant_rad))


def build_panel_geometry(
    target: TargetPanelConfig,
) -> tuple[PanelPointGeometry, ...]:
    """Sample the panel and compute per-station plume geometry.

    Args:
        target: Target panel configuration.

    Returns:
        One :class:`PanelPointGeometry` per station, ordered from the panel
        root (``s=0``) to its far edge.

    Raises:
        ValueError: If a sampled point coincides with the thruster origin.
    """
    cant_rad = math.radians(target.panel_cant_angle_deg)
    tangent = (math.sin(cant_rad), math.cos(cant_rad))
    normal = _panel_normal(target.panel_cant_angle_deg)

    stations = np.linspace(0.0, target.panel_length_m, target.grid_points)
    points: list[PanelPointGeometry] = []
    for station in stations:
        s = float(station)
        z = target.offset_axial_m + s * tangent[0]
        r = target.offset_radial_m + s * tangent[1]
        distance = math.hypot(z, r)
        if distance == 0.0:
            raise ValueError(
                "panel point coincides with the thruster origin"
            )

        plume_angle = math.degrees(math.atan2(r, z))
        ray_dir = (z / distance, r / distance)
        cos_incidence = -(
            ray_dir[0] * normal[0] + ray_dir[1] * normal[1]
        )

        # Guard against floating-point noise turning a grazing ray into a
        # tiny positive cosine (e.g. cos(90 deg) ~ 6e-17).
        if cos_incidence > _GRAZING_EPS and plume_angle <= 90.0:
            illuminated = True
            incidence = math.degrees(
                math.acos(min(max(cos_incidence, 0.0), 1.0))
            )
        else:
            illuminated = False
            incidence = 90.0

        points.append(
            PanelPointGeometry(
                station_m=s,
                z_m=z,
                r_m=r,
                distance_m=distance,
                plume_angle_deg=plume_angle,
                incidence_angle_deg=incidence,
                is_illuminated=illuminated,
            )
        )

    return tuple(points)


def evaluate_panel_impingement(
    target: TargetPanelConfig,
    thruster: ThrusterConfig,
) -> tuple[tuple[PanelPointGeometry, PlumePointState], ...]:
    """Pair each panel station with its local plume state.

    Args:
        target: Target panel configuration.
        thruster: Thruster operating point and plume shape.

    Returns:
        Tuples of ``(geometry, plume_state)`` for every panel station.
    """
    return tuple(
        (
            point,
            evaluate_plume(
                point.distance_m, point.plume_angle_deg, thruster
            ),
        )
        for point in build_panel_geometry(target)
    )
