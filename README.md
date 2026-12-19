# plume-sputter

Ion-plume expansion and spacecraft surface sputtering erosion budgeting for
electric propulsion (EP) systems.

`plume-sputter` models a thruster plume impinging on nearby spacecraft
surfaces, estimates the sputtered material flux, and reports an erosion budget
against a mission's allowable loss. Material and propellant data live in
`src/plume_sputter/constants.py`; validated inputs are defined with Pydantic v2
in `src/plume_sputter/config.py`.

SI units are used throughout. Ion and surface binding energies are in eV, and
material thicknesses and erosion budgets are in micrometres (um).

## Quickstart

Requires [uv](https://docs.astral.sh/uv/) and Python >= 3.11.

```bash
uv sync
uv run pytest
uv run ruff check .
```

Run a configuration through the library:

```python
from plume_sputter.config import SimConfig

config = SimConfig.from_yaml("configs/default_hall_plume.yaml")
print(config.mission.mission_name)
```

The baseline case in `configs/default_hall_plume.yaml` describes a 1.5 kW-class
Hall-effect thruster on xenon (300 V, 4.5 A, 25 degree divergence half-angle)
firing for 4000 hours near a canted fused-silica coverglass panel.

## License

MIT License. See the repository for the full license text.
