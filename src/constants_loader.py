"""
Shared physical constants loader and cross-repository consistency validator.

Loads the canonical, versioned reference data/shared_physical_constants.json
(schema v2.1.0), validates its schema and required SI keys, and checks that this
repository's own solver parameters agree with the shared reference.

Design principles
-----------------
* Read-only: this module never modifies solver state, outputs, or the shared file.
* Explicit separation between the primary published ARC operating point (a = 1.13 m,
  Sorbom et al. 2015 Table 1) and the explicit a = 1.10 m inboard-margin sensitivity
  mode (TokamakSystemModel.sensitivity_a110()), matching the mirrored
  data/shared_physical_constants.json without altering its canonical SHA-256.
* Standard library only (json, hashlib, pathlib), so the check runs in CI
  without extra dependencies.

Usage::

    python -m src.constants_loader        # prints a compliance report; exit 1 on drift
    python -m pytest -v                   # tests/test_shared_constants.py runs the same checks
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
SHARED_CONSTANTS_PATH = REPO_ROOT / "data" / "shared_physical_constants.json"

EXPECTED_SCHEMA_VERSION = "v2.1.0"
EXPECTED_SCHEMA_NAME = "shared_physical_constants"

# SHA-256 of the canonical byte-identical mirror (schema v2.1.0) committed in all six
# fusion repositories. A mismatch means this copy drifted from the canonical file.
CANONICAL_SHA256 = "2e3ad1a09da92efa01712ce1b24ecf34c96b6448867d60fb4319528abfe60aec"

REQUIRED_TOP_LEVEL_KEYS = (
    "schema_version",
    "schema_name",
    "si_constants",
    "unit_conversions",
    "pb17li_martelli_2019",
    "rebco",
    "arc_reference_geometry",
    "structural_inconel_718_MPa",
)

# Required SI constants and their expected units (dimensional guard).
REQUIRED_SI_KEYS: Dict[str, str] = {
    "vacuum_permeability_mu0": "H/m",
    "vacuum_permittivity_eps0": "F/m",
    "speed_of_light_c": "m/s",
    "elementary_charge_e": "C",
    "boltzmann_constant_kB": "J/K",
    "standard_gravity_g0": "m/s^2",
}


class SharedConstantsError(AssertionError):
    """Raised when the shared constants file or a solver parameter fails validation."""


def load_shared_constants(path=SHARED_CONSTANTS_PATH) -> Dict[str, Any]:
    """Load and return the shared constants JSON."""
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def file_sha256(path=SHARED_CONSTANTS_PATH) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_schema(data: Dict[str, Any]) -> List[str]:
    """Validate schema version, name, required top-level keys and SI keys/units."""
    errors: List[str] = []
    if data.get("schema_version") != EXPECTED_SCHEMA_VERSION:
        errors.append(
            "schema_version is %r, expected %r" % (data.get("schema_version"), EXPECTED_SCHEMA_VERSION)
        )
    if data.get("schema_name") != EXPECTED_SCHEMA_NAME:
        errors.append("schema_name is %r, expected %r" % (data.get("schema_name"), EXPECTED_SCHEMA_NAME))
    for key in REQUIRED_TOP_LEVEL_KEYS:
        if key not in data:
            errors.append("missing top-level key: " + key)
    si = data.get("si_constants", {})
    for key, unit in REQUIRED_SI_KEYS.items():
        if key not in si:
            errors.append("missing SI constant: " + key)
            continue
        entry = si[key]
        if not isinstance(entry, dict) or "value" not in entry:
            errors.append("SI constant %s has no numeric 'value'" % key)
            continue
        if not isinstance(entry["value"], (int, float)):
            errors.append("SI constant %s value is not numeric" % key)
        if entry.get("unit") != unit:
            errors.append("SI constant %s unit is %r, expected %r" % (key, entry.get("unit"), unit))
    # Internal consistency: mu0 is the conventional 4*pi*1e-7 used by the solvers.
    mu0_entry = si.get("vacuum_permeability_mu0")
    if isinstance(mu0_entry, dict) and isinstance(mu0_entry.get("value"), (int, float)):
        if not math.isclose(mu0_entry["value"], 4.0 * math.pi * 1e-7, rel_tol=1e-15):
            errors.append("vacuum_permeability_mu0 differs from 4*pi*1e-7")
    # Unit-conversion dimensional guards.
    uc = data.get("unit_conversions", {})
    expected_uc = {"uohm_cm2_to_ohm_m2": 1e-10, "MPa_to_Pa": 1e6, "MJ_to_J": 1e6, "um_to_m": 1e-6}
    for key, val in expected_uc.items():
        if key not in uc:
            errors.append("missing unit conversion: " + key)
        elif not math.isclose(float(uc[key]["value"]), val, rel_tol=1e-15):
            errors.append("unit conversion %s = %s, expected %s" % (key, uc[key]["value"], val))
    return errors


def _check(label: str, implemented: Any, shared: Any, kind: str, rel_tol: float = 1e-12) -> Dict[str, Any]:
    if isinstance(implemented, (list, tuple)) or isinstance(shared, (list, tuple)):
        a_list, b_list = list(implemented), list(shared)
        ok = len(a_list) == len(b_list) and all(
            math.isclose(float(a), float(b), rel_tol=rel_tol, abs_tol=0.0) for a, b in zip(a_list, b_list)
        )
    elif isinstance(implemented, (int, float)) and isinstance(shared, (int, float))             and not isinstance(implemented, bool):
        ok = math.isclose(float(implemented), float(shared), rel_tol=rel_tol, abs_tol=0.0)
    else:
        ok = implemented == shared
    return {"parameter": label, "implemented": implemented, "shared": shared, "category": kind, "match": bool(ok)}


def design_point_literature_separation(data: Dict[str, Any]) -> Dict[str, Any]:
    """Return the explicit sensitivity-a110 vs published-ARC geometry separation."""
    arc = data["arc_reference_geometry"]
    impl = arc["implemented_design_point"]
    return {
        "implemented_design_point": {k: impl[k] for k in ("R0_m", "a_m", "B0_T", "kappa", "B_peak_T")},
        "published_arc_minor_radius_a_m": arc["published_arc_minor_radius_a_m"],
        "published_arc_source": arc["published_arc_source"],
        "note": (
            "Primary solver default matches published ARC a = %.2f m (Sorbom et al. 2015 Table 1); "
            "explicit sensitivity_a110() mode preserves a = %.2f m for inboard-field margin comparison."
            % (arc["published_arc_minor_radius_a_m"], impl["a_m"])
        ),
    }


REPOSITORY_NAME = "tokamak-fusion-architecture-001"


def solver_parameter_checks(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Compare the tokamak 0D systems model (primary ARC + sensitivity_a110) with the shared reference."""
    import inspect

    from . import utils as u
    from .reactor_system_model import TokamakSystemModel

    arc = data["arc_reference_geometry"]
    impl = arc["implemented_design_point"]
    rebco = data["rebco"]
    mu0_shared = data["si_constants"]["vacuum_permeability_mu0"]["value"]
    e_shared = data["si_constants"]["elementary_charge_e"]["value"]

    m_arc = TokamakSystemModel()
    m_sens = TokamakSystemModel.sensitivity_a110()

    mu0_default = inspect.signature(u.calculate_rebco_magnetic_energy_density).parameters["mu0"].default
    coil_arc = u.calculate_peak_coil_field(m_arc.R0, m_arc.a, m_arc.B0, m_arc.radial_build_inboard_m)
    coil_sens = u.calculate_peak_coil_field(m_sens.R0, m_sens.a, m_sens.B0, m_sens.radial_build_inboard_m)

    return [
        # Primary published ARC default (Sorbom et al. 2015 Table 1)
        _check("Primary ARC default R0 [m]", m_arc.R0, impl["R0_m"], "published ARC default"),
        _check("Primary ARC default a [m]", m_arc.a, arc["published_arc_minor_radius_a_m"], "published ARC default"),
        _check("Primary ARC default B0 [T]", m_arc.B0, impl["B0_T"], "published ARC default"),
        _check("Primary ARC B_peak <= REBCO 23 T limit", coil_arc["B_peak_within_limit"], True, "engineering limit"),
        # Explicit a = 1.10 m sensitivity mode matches mirrored shared implemented_design_point
        _check("Sensitivity a110 R0 [m]", m_sens.R0, impl["R0_m"], "sensitivity a110 mode"),
        _check("Sensitivity a110 a [m]", m_sens.a, impl["a_m"], "sensitivity a110 mode"),
        _check("Sensitivity a110 B0 [T]", m_sens.B0, impl["B0_T"], "sensitivity a110 mode"),
        _check("Sensitivity a110 kappa [-]", m_sens.kappa, impl["kappa"], "sensitivity a110 mode"),
        _check("Sensitivity a110 B_peak [T] (2 d.p.)", round(coil_sens["B_peak_T"], 2), impl["B_peak_T"], "sensitivity a110 mode"),
        # Engineering limits & SI constants
        _check("REBCO peak-field limit [T]", coil_arc["B_peak_limit_T"], rebco["peak_coil_field_limit_T"], "engineering limit"),
        _check("mu0 default in calculate_rebco_magnetic_energy_density [H/m]", mu0_default, mu0_shared, "SI constant"),
        _check("ELEMENTARY_CHARGE_C in src/utils.py [C]", u.ELEMENTARY_CHARGE_C, e_shared, "SI constant"),
        # Explicit separation guard: primary ARC a=1.13 m and sensitivity a=1.10 m are never conflated
        _check("Primary ARC a=1.13 m separated from sensitivity a=1.10 m", m_arc.a != m_sens.a, True, "design point vs sensitivity"),
    ]


def build_report() -> Dict[str, Any]:
    data = load_shared_constants()
    schema_errors = validate_schema(data)
    sha = file_sha256()
    checks = solver_parameter_checks(data)
    sep = design_point_literature_separation(data)
    ok = (
        not schema_errors
        and sha == CANONICAL_SHA256
        and all(c["match"] for c in checks)
        and math.isclose(sep["implemented_design_point"]["a_m"], 1.10, rel_tol=1e-12)
        and math.isclose(sep["published_arc_minor_radius_a_m"], 1.13, rel_tol=1e-12)
        and sep["implemented_design_point"]["a_m"] != sep["published_arc_minor_radius_a_m"]
    )
    return {
        "repository": REPOSITORY_NAME,
        "schema_version": data.get("schema_version"),
        "sha256": sha,
        "byte_identical_to_canonical": sha == CANONICAL_SHA256,
        "schema_errors": schema_errors,
        "solver_parameter_checks": checks,
        "design_point_vs_literature": sep,
        "status": "PASS" if ok else "FAIL",
    }


def validate_or_raise() -> Dict[str, Any]:
    report = build_report()
    if report["status"] != "PASS":
        raise SharedConstantsError(json.dumps(report, indent=2, default=str))
    return report


def main() -> int:
    report = build_report()
    print("Shared constants compliance: %s (schema %s, sha256 %s)" % (
        report["repository"], report["schema_version"], report["sha256"][:12]))
    for err in report["schema_errors"]:
        print("  SCHEMA ERROR:", err)
    for c in report["solver_parameter_checks"]:
        print("  [%s] %-58s implemented=%s shared=%s" % (
            "OK" if c["match"] else "DRIFT", c["parameter"], c["implemented"], c["shared"]))
    sep = report["design_point_vs_literature"]
    print("  Primary published ARC a = %.2f m vs sensitivity mode a = %.2f m" % (
        sep["published_arc_minor_radius_a_m"], sep["implemented_design_point"]["a_m"]))
    print("STATUS:", report["status"])
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
