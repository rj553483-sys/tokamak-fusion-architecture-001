"""Unit tests for Tokamak Fusion Architecture 001 physical consistency."""

import pytest
from src.utils import (
    calculate_ip_scaling,
    calculate_toroidal_q95,
    calculate_peak_coil_field,
    calculate_greenwald_fraction,
    calculate_troyon_beta_n,
)
from src.reactor_system_model import TokamakSystemModel


def test_cylindrical_vs_toroidal_q95_reconciliation():
    # Legacy hybrid point (R0=3.3, a=1.1, B0=12.2, kappa=1.85, q_cyl=3.20)
    ip_hybrid = calculate_ip_scaling(3.30, 1.10, 12.20, 1.85, 3.20)
    assert ip_hybrid == pytest.approx(15.4602, rel=1e-3)
    q95_toroidal = calculate_toroidal_q95(3.30, 1.10, 3.20)
    assert q95_toroidal == pytest.approx(4.38, rel=0.02)


def test_arc_sparc_hybrid_flagged_over_23T_limit():
    # ARC geometry (R0=3.3, a=1.1, inboard=0.85 m) + SPARC B0=12.2 T exceeds 23 T REBCO limit
    hybrid_coil = calculate_peak_coil_field(3.30, 1.10, 12.20, 0.85)
    assert hybrid_coil["B_peak_T"] > 23.0
    assert hybrid_coil["B_peak_within_limit"] is False


def test_self_consistent_arc_class_design_point():
    model = TokamakSystemModel()
    res = model.solve_power_balance()
    assert res["B0_T"] == pytest.approx(9.20)
    assert res["peak_coil_field_T"] <= 23.0
    assert res["peak_coil_field_within_23T_limit"] is True
    assert res["coil_stress_within_limit"] is True
    assert res["greenwald_within_limit"] is True
    assert res["troyon_within_limit"] is True
    assert res["all_engineering_limits_ok"] is True


def test_greenwald_and_troyon_bounds():
    gw = calculate_greenwald_fraction(n_e20=1.80, Ip_MA=11.66, a=1.10)
    assert gw["greenwald_fraction"] < 0.85
    assert gw["greenwald_ok"] is True

    tr = calculate_troyon_beta_n(beta_t_pct=2.40, a=1.10, B0=9.20, Ip_MA=11.66)
    assert tr["beta_N"] < 2.8
    assert tr["troyon_ok"] is True
