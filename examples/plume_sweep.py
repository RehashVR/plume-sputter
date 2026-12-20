"""Parameter sweep figures for the baseline Hall plume case.

Generates three publication-ready PNGs under ``outputs/``:

1. ``plume_profile.png`` - angular current density at several radii.
2. ``panel_erosion_profile.png`` - erosion and angles along the panel.
3. ``material_comparison.png`` - peak erosion across all target materials.

Run with ``uv run python examples/plume_sweep.py``.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from plume_sputter.config import SimConfig
from plume_sputter.constants import TARGET_MATERIALS
from plume_sputter.mission import run_mission
from plume_sputter.plume import evaluate_plume

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "configs" / "default_hall_plume.yaml"
OUTPUT_DIR = ROOT / "outputs"

plt.rcParams.update(
    {
        "axes.grid": True,
        "grid.alpha": 0.3,
        "grid.linewidth": 0.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def _plot_plume_profile(cfg: SimConfig) -> None:
    angles = np.linspace(0.0, 80.0, 240)
    fig, ax = plt.subplots(figsize=(7.0, 4.5))
    for distance in (0.5, 1.0, 2.0):
        density = [
            evaluate_plume(
                distance, float(angle), cfg.thruster
            ).current_density_a_m2
            for angle in angles
        ]
        ax.semilogy(angles, density, label=f"r = {distance:g} m")

    half_angle = cfg.thruster.divergence_half_angle_deg
    ax.axvline(
        half_angle,
        color="0.4",
        linestyle="--",
        linewidth=1.0,
        label=f"half-angle = {half_angle:g} deg",
    )
    ax.set_xlabel("Polar angle theta (deg)")
    ax.set_ylabel("Ion current density j (A/m$^2$)")
    ax.set_title("Far-field plume angular profile")
    ax.legend(frameon=False)
    fig.savefig(
        OUTPUT_DIR / "plume_profile.png",
        dpi=180,
        bbox_inches="tight",
    )
    plt.close(fig)


def _plot_panel_erosion(cfg: SimConfig) -> None:
    result = run_mission(cfg)
    station = np.array(
        [point.geometry.station_m for point in result.stations]
    )
    erosion = np.array(
        [point.sputter.erosion_depth_um for point in result.stations]
    )
    plume_angle = np.array(
        [point.geometry.plume_angle_deg for point in result.stations]
    )
    incidence = np.array(
        [point.geometry.incidence_angle_deg for point in result.stations]
    )

    fig, (ax_top, ax_bottom) = plt.subplots(
        2, 1, figsize=(7.0, 6.0), sharex=True
    )
    ax_top.plot(station, erosion, color="C3", label="Erosion depth")
    ax_top.axhline(
        cfg.mission.max_allowable_erosion_um,
        color="C2",
        linestyle="--",
        linewidth=1.0,
        label=(
            "Allowable "
            f"({cfg.mission.max_allowable_erosion_um:g} um)"
        ),
    )
    ax_top.axhline(
        cfg.target.thickness_um,
        color="0.4",
        linestyle=":",
        linewidth=1.0,
        label=f"Thickness ({cfg.target.thickness_um:g} um)",
    )
    ax_top.set_ylabel("Erosion depth (um)")
    ax_top.set_title("Panel erosion profile")
    ax_top.legend(frameon=False)

    ax_bottom.plot(station, plume_angle, color="C0", label="Plume angle")
    ax_bottom.plot(
        station, incidence, color="C1", label="Incidence angle"
    )
    ax_bottom.set_xlabel("Panel station s (m)")
    ax_bottom.set_ylabel("Angle (deg)")
    ax_bottom.set_ylim(0.0, 95.0)
    ax_bottom.legend(frameon=False)

    fig.savefig(
        OUTPUT_DIR / "panel_erosion_profile.png",
        dpi=180,
        bbox_inches="tight",
    )
    plt.close(fig)


def _plot_material_comparison(cfg: SimConfig) -> None:
    materials = list(TARGET_MATERIALS)
    peaks = []
    for material in materials:
        variant = cfg.model_copy(
            update={
                "target": cfg.target.model_copy(
                    update={"material": material}
                )
            }
        )
        peaks.append(run_mission(variant).max_erosion_um)

    fig, ax = plt.subplots(figsize=(7.0, 4.5))
    ax.bar(materials, peaks, color="C0", alpha=0.8)
    ax.set_yscale("log")
    ax.axhline(
        cfg.mission.max_allowable_erosion_um,
        color="C3",
        linestyle="--",
        linewidth=1.0,
        label=(
            "Allowable "
            f"({cfg.mission.max_allowable_erosion_um:g} um)"
        ),
    )
    ax.set_xlabel("Target material")
    ax.set_ylabel("Peak erosion depth (um)")
    ax.set_title("Peak 4000-hour erosion by material")
    ax.tick_params(axis="x", rotation=20)
    ax.legend(frameon=False)
    fig.savefig(
        OUTPUT_DIR / "material_comparison.png",
        dpi=180,
        bbox_inches="tight",
    )
    plt.close(fig)


def main() -> None:
    cfg = SimConfig.from_yaml(CONFIG_PATH)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    _plot_plume_profile(cfg)
    _plot_panel_erosion(cfg)
    _plot_material_comparison(cfg)

    print(
        "Wrote outputs/plume_profile.png, "
        "outputs/panel_erosion_profile.png, "
        "outputs/material_comparison.png"
    )


if __name__ == "__main__":
    main()
