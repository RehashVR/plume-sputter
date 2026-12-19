"""Physical constants and material/propellant data for plume-sputter.

All quantities are SI unless a field name says otherwise. Ion and surface
binding energies are in electron-volts (eV); material thicknesses are in
micrometres (um).
"""

from __future__ import annotations

from dataclasses import dataclass

# --- SI physical constants -------------------------------------------------

#: Elementary charge, in coulombs (C).
E_CHARGE: float = 1.602176634e-19

#: Atomic mass unit, in kilograms (kg).
AMU_KG: float = 1.66053906660e-27

#: Xenon ion mass (131.293 u), in kilograms (kg).
M_XE_KG: float = 131.293 * AMU_KG

#: Krypton ion mass (83.798 u), in kilograms (kg).
M_KR_KG: float = 83.798 * AMU_KG

#: Molecular nitrogen ion mass (N2, 28.0134 u), in kilograms (kg).
M_N2_KG: float = 28.0134 * AMU_KG


@dataclass(frozen=True)
class TargetMaterial:
    """Sputtering and physical properties of a spacecraft target material.

    Attributes:
        name: Human-readable material name.
        atomic_mass_amu: Effective atomic (or formula-unit) mass, in u.
        density_kg_m3: Bulk density, in kg/m^3.
        surface_binding_energy_ev: Surface binding energy, in eV.
        threshold_energy_ev: Sputtering threshold energy, in eV.
        normal_yield_ref_atoms_ion: Reference sputter yield at 300 eV Xe+,
            normal incidence, in atoms/ion.
        default_thickness_um: Default material thickness, in um.
        notes: Free-form context, including the source or placeholder status.
    """

    name: str
    atomic_mass_amu: float
    density_kg_m3: float
    surface_binding_energy_ev: float
    threshold_energy_ev: float
    normal_yield_ref_atoms_ion: float
    default_thickness_um: float
    notes: str


# TODO: replace these literature-order placeholders with experimental
# Yamamura/Bohdansky datasets before using them for mission predictions.
TARGET_MATERIALS: dict[str, TargetMaterial] = {
    "fused_silica": TargetMaterial(
        name="Fused silica (SiO2)",
        atomic_mass_amu=60.08,
        density_kg_m3=2200.0,
        surface_binding_energy_ev=4.7,
        threshold_energy_ev=25.0,
        normal_yield_ref_atoms_ion=0.30,
        default_thickness_um=100.0,
        notes="Solar-array coverglass. PLACEHOLDER values.",
    ),
    "silicon": TargetMaterial(
        name="Silicon",
        atomic_mass_amu=28.085,
        density_kg_m3=2329.0,
        surface_binding_energy_ev=4.7,
        threshold_energy_ev=20.0,
        normal_yield_ref_atoms_ion=0.50,
        default_thickness_um=200.0,
        notes="Cell substrate. PLACEHOLDER values.",
    ),
    "aluminum": TargetMaterial(
        name="Aluminum",
        atomic_mass_amu=26.982,
        density_kg_m3=2700.0,
        surface_binding_energy_ev=3.36,
        threshold_energy_ev=15.0,
        normal_yield_ref_atoms_ion=0.80,
        default_thickness_um=500.0,
        notes="Structural bus / frame. PLACEHOLDER values.",
    ),
    "gold": TargetMaterial(
        name="Gold",
        atomic_mass_amu=196.97,
        density_kg_m3=19300.0,
        surface_binding_energy_ev=3.8,
        threshold_energy_ev=20.0,
        normal_yield_ref_atoms_ion=0.70,
        default_thickness_um=5.0,
        notes="Thermal/electrical coating. PLACEHOLDER values.",
    ),
    "kapton_h": TargetMaterial(
        name="Kapton HN (polyimide)",
        atomic_mass_amu=382.33,
        density_kg_m3=1420.0,
        surface_binding_energy_ev=3.0,
        threshold_energy_ev=10.0,
        normal_yield_ref_atoms_ion=0.20,
        default_thickness_um=25.0,
        notes="MLI blanket film. PLACEHOLDER values.",
    ),
}


@dataclass(frozen=True)
class Propellant:
    """A propellant species and its singly charged ion mass.

    Attributes:
        name: Display name of the propellant.
        ion_mass_kg: Ion mass, in kilograms (kg).
    """

    name: str
    ion_mass_kg: float


PROPELLANTS: dict[str, Propellant] = {
    "xe": Propellant(name="Xenon", ion_mass_kg=M_XE_KG),
    "kr": Propellant(name="Krypton", ion_mass_kg=M_KR_KG),
    "n2": Propellant(name="Nitrogen", ion_mass_kg=M_N2_KG),
}
