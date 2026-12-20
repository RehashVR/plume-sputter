"""Tests for mission aggregation and the CLI."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from plume_sputter.cli import main
from plume_sputter.config import SimConfig
from plume_sputter.mission import run_mission

CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "configs"
    / "default_hall_plume.yaml"
)


def test_run_mission_aggregates() -> None:
    cfg = SimConfig.from_yaml(CONFIG_PATH)
    result = run_mission(cfg)

    assert len(result.stations) == cfg.target.grid_points
    assert result.max_erosion_um == (
        result.peak_station.sputter.erosion_depth_um
    )
    assert result.max_erosion_um == max(
        station.sputter.erosion_depth_um
        for station in result.stations
    )
    assert result.peak_station in result.stations

    payload = result.to_dict()
    assert json.loads(json.dumps(payload))["max_erosion_um"] == (
        result.max_erosion_um
    )


def test_long_firing_perforates_and_fails() -> None:
    cfg = SimConfig.from_yaml(CONFIG_PATH)
    long_cfg = cfg.model_copy(
        update={
            "mission": cfg.mission.model_copy(
                update={"firing_hours": 1e12}
            )
        }
    )
    result = run_mission(long_cfg)

    assert result.is_perforated is True
    assert result.is_mission_feasible is False
    assert result.min_remaining_thickness_um == 0.0


def test_cli_writes_json_and_csv(tmp_path: Path) -> None:
    json_out = tmp_path / "result.json"
    csv_out = tmp_path / "stations.csv"

    code = main(
        [
            "--config",
            "configs/default_hall_plume.yaml",
            "--json-out",
            str(json_out),
            "--csv-out",
            str(csv_out),
        ]
    )

    assert code == 0
    payload = json.loads(json_out.read_text(encoding="utf-8"))
    assert "stations" in payload
    assert payload["config"]["mission"]["mission_name"]

    with csv_out.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) > 1
    assert rows[0]["station_index"] == "0"


def test_cli_missing_config_returns_nonzero(tmp_path: Path) -> None:
    code = main(["--config", str(tmp_path / "missing.yaml")])
    assert code != 0
