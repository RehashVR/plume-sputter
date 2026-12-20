"""Command-line interface for plume-sputter."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from plume_sputter.config import SimConfig
from plume_sputter.mission import MissionResult, run_mission

DEFAULT_CONFIG = "configs/default_hall_plume.yaml"

CSV_COLUMNS = (
    "station_index",
    "station_m",
    "z_m",
    "r_m",
    "distance_m",
    "plume_angle_deg",
    "incidence_angle_deg",
    "is_illuminated",
    "current_density_a_m2",
    "ion_flux_m2_s",
    "ion_energy_ev",
    "sputter_yield_atoms_ion",
    "erosion_rate_um_hr",
    "erosion_depth_um",
    "remaining_thickness_um",
    "is_perforated",
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="plume-sputter",
        description=(
            "Ion-plume expansion and spacecraft surface sputtering "
            "erosion budget."
        ),
    )
    parser.add_argument(
        "-c",
        "--config",
        default=DEFAULT_CONFIG,
        help=f"YAML configuration path (default: {DEFAULT_CONFIG})",
    )
    parser.add_argument(
        "--json-out",
        help="Write the full mission result as formatted JSON.",
    )
    parser.add_argument(
        "--csv-out",
        help="Write the per-station table as CSV.",
    )
    return parser


def _print_summary(cfg: SimConfig, result: MissionResult) -> None:
    thruster = cfg.thruster
    target = cfg.target
    mission = cfg.mission
    peak = result.peak_station
    verdict = "PASS" if result.is_mission_feasible else "FAIL"

    print(
        f"Thruster: {thruster.propellant} | "
        f"{thruster.discharge_voltage_v:.1f} V | "
        f"{thruster.beam_current_a:.2f} A | "
        f"{thruster.divergence_half_angle_deg:.1f} deg half-angle"
    )
    print(
        f"Target panel: {target.material} | "
        f"{target.thickness_um:.1f} um | "
        f"axial {target.offset_axial_m:.2f} m | "
        f"radial {target.offset_radial_m:.2f} m | "
        f"length {target.panel_length_m:.2f} m | "
        f"cant {target.panel_cant_angle_deg:.1f} deg | "
        f"grid {target.grid_points}"
    )
    print(
        f"Mission: {mission.firing_hours:.1f} h firing | "
        f"allowable erosion {mission.max_allowable_erosion_um:.1f} um"
    )
    print()
    print(
        f"Peak station: s={peak.geometry.station_m:.3f} m | "
        f"plume {peak.geometry.plume_angle_deg:.1f} deg | "
        f"incidence {peak.geometry.incidence_angle_deg:.1f} deg | "
        f"erosion {peak.sputter.erosion_depth_um:.4f} um | "
        f"remaining {peak.sputter.remaining_thickness_um:.4f} um | "
        f"rate {peak.sputter.erosion_rate_um_hr:.4f} um/hr"
    )
    print(
        f"Mean erosion: {result.mean_erosion_um:.4f} um | "
        f"Margin: {result.margin_um:.4f} um"
    )
    perforated = "YES" if result.is_perforated else "NO"
    print(f"Perforated: {perforated} | Mission: {verdict}")


def _write_json(path: str, result: MissionResult) -> None:
    Path(path).write_text(
        json.dumps(result.to_dict(), indent=2), encoding="utf-8"
    )


def _write_csv(path: str, result: MissionResult) -> None:
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for station in result.stations:
            geom = station.geometry
            plume = station.plume
            sputter = station.sputter
            writer.writerow(
                {
                    "station_index": station.station_index,
                    "station_m": geom.station_m,
                    "z_m": geom.z_m,
                    "r_m": geom.r_m,
                    "distance_m": geom.distance_m,
                    "plume_angle_deg": geom.plume_angle_deg,
                    "incidence_angle_deg": geom.incidence_angle_deg,
                    "is_illuminated": geom.is_illuminated,
                    "current_density_a_m2": plume.current_density_a_m2,
                    "ion_flux_m2_s": plume.ion_flux_m2_s,
                    "ion_energy_ev": plume.ion_energy_ev,
                    "sputter_yield_atoms_ion": (
                        sputter.sputter_yield_atoms_ion
                    ),
                    "erosion_rate_um_hr": sputter.erosion_rate_um_hr,
                    "erosion_depth_um": sputter.erosion_depth_um,
                    "remaining_thickness_um": (
                        sputter.remaining_thickness_um
                    ),
                    "is_perforated": sputter.is_perforated,
                }
            )


def main(argv: list[str] | None = None) -> int:
    """Run the CLI.

    Args:
        argv: Argument list; defaults to ``sys.argv[1:]``.

    Returns:
        Process exit code (0 on success, 2 on a bad input file).
    """
    args = _build_parser().parse_args(argv)

    try:
        cfg = SimConfig.from_yaml(args.config)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    result = run_mission(cfg)
    _print_summary(cfg, result)

    if args.json_out:
        _write_json(args.json_out, result)
    if args.csv_out:
        _write_csv(args.csv_out, result)

    return 0
