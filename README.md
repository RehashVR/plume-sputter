# plume-sputter

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
[![CI](https://github.com/RehashVR/plume-sputter/actions/workflows/ci.yml/badge.svg)](https://github.com/RehashVR/plume-sputter/actions)

An open-source Python simulator modeling **electric propulsion (EP) ion-plume expansion** and **spacecraft surface sputtering erosion**—quantifying local impingement, sputter yield, and end-of-life thickness margins across Hall/ion-thruster plumes.

## What It Models

Every stage feeds the next from a single YAML configuration:

1. **Far-Field Plume Expansion (`plume.py`)** — Normalized axisymmetric super-Gaussian angular profile with inverse-square radial falloff and hemispherical current conservation.
2. **Surface Geometry & Impingement (`geometry.py`)** — Thruster-to-panel coordinate transform, radial distance, plume polar angle, local incidence angle $\alpha$, and illumination/grazing cutoff.
3. **Sputtering Yield & Erosion (`sputtering.py`)** — Threshold-scaled Bohdansky-style normal yield combined with a Yamamura-style oblique-incidence enhancement factor, converted to recession rate ($\mu\text{m/hr}$) and depth ($\mu\text{m}$).
4. **Mission Coupling & CLI (`mission.py`, `cli.py`)** — Aggregates peak/mean erosion, remaining thickness, perforation status, and allowable-erosion margin via the `plume-sputter` CLI with JSON/CSV export and `PASS` / `FAIL` flagging.

## Core Equations

* **Normalized far-field current density:** $j(r, \theta) = \dfrac{j_0}{r^2} \exp\!\left[-\left(\dfrac{|\theta|}{\theta_{1/2}}\right)^{2p}\right]$
* **Projected ion flux:** $\Gamma_{\text{eff}} = \dfrac{j(r, \theta)}{q \, e} \cos\alpha$
* **Effective sputter yield:** $Y(E, \alpha) = Y_0(E) \cdot f_{\text{ang}}(\alpha)$
* **Surface recession rate:** $\dot{h} = \dfrac{\Gamma_{\text{eff}} \, Y(E, \alpha)}{n_{\text{target}}}$

## Quickstart

```bash
git clone [https://github.com/RehashVR/plume-sputter.git](https://github.com/RehashVR/plume-sputter.git)
cd plume-sputter
uv sync --dev

# Run the default 1.5 kW Hall thruster baseline
uv run plume-sputter --config configs/default_hall_plume.yaml

# Export full results to JSON and per-station CSV
uv run plume-sputter --config configs/default_hall_plume.yaml --json-out result.json --csv-out stations.csv

# Generate sweep figures (saved to outputs/)
uv run python examples/plume_sweep.py

# Run tests and linter
uv run pytest
uv run ruff check .