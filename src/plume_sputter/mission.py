"""Mission-level panel erosion integration.

Evaluates the plume and sputtering models over every panel station, then
aggregates the results into a mission erosion budget. Lengths are in metres
(m) for geometry, micrometres (um) for thickness and erosion, and hours for
mission duration.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from typing import Any

from plume_sputter.config import SimConfig
from plume_sputter.constants import TARGET_MATERIALS
from plume_sputter.geometry import (
    PanelPointGeometry,
    evaluate_panel_impingement,
)
from plume_sputter.plume import PlumePointState
from plume_sputter.sputtering import SputterPointState, compute_sputter_point


@dataclass(frozen=True)
class PanelSputterStation:
    """One panel station with its geometry, plume and sputter state.

    Attributes:
        station_index: Zero-based station index along the panel.
        geometry: Panel point geometry.
        plume: Local plume state.
        sputter: Local sputtering and erosion state.
    """

    station_index: int
    geometry: PanelPointGeometry
    plume: PlumePointState
    sputter: SputterPointState


@dataclass(frozen=True)
class MissionResult:
    """Aggregated mission erosion result.

    Attributes:
        config: The simulation configuration that produced the result.
        stations: Per-station results.
        peak_station: Station with the maximum erosion depth.
        max_erosion_um: Maximum erosion depth, in um.
        min_remaining_thickness_um: Smallest remaining thickness, in um.
        mean_erosion_um: Mean erosion depth over stations, in um.
        is_perforated: True if any station is perforated.
        is_mission_feasible: True if the erosion budget is respected and no
            station is perforated.
        margin_um: Allowable erosion minus maximum erosion, in um.
    """

    config: SimConfig
    stations: tuple[PanelSputterStation, ...]
    peak_station: PanelSputterStation
    max_erosion_um: float
    min_remaining_thickness_um: float
    mean_erosion_um: float
    is_perforated: bool
    is_mission_feasible: bool
    margin_um: float

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of the result."""
        return _to_jsonable(self)


def _to_jsonable(value: Any) -> Any:
    """Recursively convert dataclasses, tuples and the config to plain data."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: _to_jsonable(getattr(value, field.name))
            for field in dataclasses.fields(value)
        }
    if isinstance(value, tuple):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, SimConfig):
        return value.model_dump(mode="json")
    return value


def run_mission(cfg: SimConfig) -> MissionResult:
    """Evaluate and aggregate panel erosion for a mission.

    Args:
        cfg: Validated simulation configuration.

    Returns:
        The aggregated mission result.
    """
    material = TARGET_MATERIALS[cfg.target.material]
    stations = tuple(
        PanelSputterStation(
            station_index=index,
            geometry=geom,
            plume=plume,
            sputter=compute_sputter_point(
                geom,
                plume,
                material,
                cfg.target.thickness_um,
                cfg.mission.firing_hours,
            ),
        )
        for index, (geom, plume) in enumerate(
            evaluate_panel_impingement(cfg.target, cfg.thruster)
        )
    )

    peak = max(stations, key=lambda s: s.sputter.erosion_depth_um)
    max_erosion_um = peak.sputter.erosion_depth_um
    is_perforated = any(s.sputter.is_perforated for s in stations)
    margin_um = cfg.mission.max_allowable_erosion_um - max_erosion_um

    return MissionResult(
        config=cfg,
        stations=stations,
        peak_station=peak,
        max_erosion_um=max_erosion_um,
        min_remaining_thickness_um=min(
            s.sputter.remaining_thickness_um for s in stations
        ),
        mean_erosion_um=sum(
            s.sputter.erosion_depth_um for s in stations
        )
        / len(stations),
        is_perforated=is_perforated,
        is_mission_feasible=(
            max_erosion_um <= cfg.mission.max_allowable_erosion_um
            and not is_perforated
        ),
        margin_um=margin_um,
    )
