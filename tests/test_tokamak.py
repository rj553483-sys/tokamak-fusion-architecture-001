"""Unit tests for Tokamak Fusion Architecture 001 (v3.0.0 self-consistent 0-D solver)."""

import csv
import json
from pathlib import Path

import pytest

from src.utils import (
    bosch_hale_dt_reactivity,
    calculate_ip_scaling,
    calculate_q_cyl_from_ip,
    calculate_toroidal_q95,
    calculate_peak_coil_field,
    calculate_greenwald_fraction,
    calculate_troyon_beta_n,
    calculate_profile_averaged_fusion_power,
    calculate_thermal_stored_energy_and_beta,
    calculate_ipb98y2_confinement,
)
from src.reactor_system_model import TokamakSystemModel, build_design_point_csv_rows

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_bosch_hale_dt_reactivity_matches_table_vii():
    """Verify Bosch & Hale (1992) D(t,n)alpha reactivity against Table VII values."""
    expected = {
        5.0: 1.366e-23,
        10.0: 1.136e-22,
        20.0: 4.330e-22,
        50.0: 8.649e-22,
    }
    for T_keV, ref in expected.items():
        val = bosch_hale_dt_reactivity(T_keV)
        assert val == pytest.approx(ref, rel=5e-3), f"T={T_keV} keV"
    assert bosch_hale_dt_reactivity(0.1) == 0.0


def test_cylindrical_vs_toroidal_q95_reconciliation():
    """Verify q_cyl <-> Ip <-> q95 reconciliation for both legacy hybrid and ARC."""
    ip_hybrid = calculate_ip_scaling(3.30, 1.10, 12.20, 1.85, 3.20)
    assert ip_hybrid == pytest.approx(15.4602, rel=1e-3)
    q95_toroidal = calculate_toroidal_q95(3.30, 1.10, 3.20)
    assert q95_toroidal == pytest.approx(4.38, rel=0.02)

    q_cyl_arc = calculate_q_cyl_from_ip(3.30, 1.13, 9.20, 1.84, 7.80)
    assert calculate_ip_scaling(3.30, 1.13, 9.20, 1.84, q_cyl_arc) == pytest.approx(7.80, rel=1e-9)
    q95_arc = calculate_toroidal_q95(3.30, 1.13, q_cyl_arc, kappa=1.84, delta=0.375)
    assert q95_arc == pytest.approx(7.108, abs=0.05)


def test_arc_sparc_hybrid_flagged_over_23T_and_structural_limits():
    """Legacy ARC geometry + SPARC B0=12.2 T violates B_peak, hoop stress, and Tsai-Wu."""
    hybrid_coil = calculate_peak_coil_field(3.30, 1.10, 12.20, 0.85)
    assert hybrid_coil["B_peak_T"] > 23.0
    assert hybrid_coil["B_peak_within_limit"] is False
    assert hybrid_coil["coil_stress_within_limit"] is False

    hybrid_model = TokamakSystemModel(a=1.10, B0=12.20, q_cyl=3.20, Ip_MA=None, kappa=1.85, delta=0.33, plasma_volume_m3=None)
    res_hyb = hybrid_model.solve_power_balance()
    assert res_hyb["peak_coil_field_within_23T_limit"] is False
    assert res_hyb["structural_integrity_ok"] is False
    assert res_hyb["all_engineering_limits_ok"] is False


def test_self_consistent_published_arc_design_point():
    """Default solver reproduces ARC Table 1 geometry/fusion/MHD limits self-consistently."""
    res = TokamakSystemModel().solve_power_balance()
    assert res["R0_m"] == pytest.approx(3.30)
    assert res["a_m"] == pytest.approx(1.13)
    assert res["B0_T"] == pytest.approx(9.20)
    assert res["Ip_MA"] == pytest.approx(7.80)
    assert res["peak_coil_field_T"] == pytest.approx(23.0, abs=1e-3)
    assert res["peak_coil_field_within_23T_limit"] is True
    assert res["coil_stress_within_limit"] is True
    assert res["greenwald_fraction"] == pytest.approx(0.67, abs=0.01)
    assert res["greenwald_within_limit"] is True
    assert res["troyon_beta_N"] == pytest.approx(2.59, abs=0.02)
    assert res["troyon_within_limit"] is True
    assert res["P_fusion_MW"] == pytest.approx(525.0, rel=0.01)
    assert res["all_engineering_limits_ok"] is True


def test_power_balance_is_computed_not_imposed():
    """Changing T_avg_keV or H98 must physically change P_fusion, P_aux, and Q."""
    r_base = TokamakSystemModel(T_avg_keV=14.0, H98=1.80).solve_power_balance()
    r_cool = TokamakSystemModel(T_avg_keV=11.0, H98=1.80).solve_power_balance()
    r_lowH = TokamakSystemModel(T_avg_keV=14.0, H98=1.40).solve_power_balance()

    assert r_cool["P_fusion_MW"] < r_base["P_fusion_MW"]
    assert r_lowH["P_fusion_MW"] == pytest.approx(r_base["P_fusion_MW"])
    assert r_lowH["tau_E_s"] < r_base["tau_E_s"]
    assert r_lowH["P_aux_MW"] > r_base["P_aux_MW"]
    assert r_lowH["Q_gain"] < r_base["Q_gain"]


def test_flibe_blanket_and_uncomputed_tbr_honesty():
    """Blanket must be FLiBe (not DCLL) and TBR explicitly flagged as uncomputed assumption."""
    res = TokamakSystemModel().solve_power_balance()
    assert "FLiBe" in res["blanket_type"]
    assert "DCLL" not in res["blanket_type"]
    assert res["TBR_is_computed"] is False
    assert "OpenMC" in res["TBR_note"]
    assert res["TBR_assumed_target"] == pytest.approx(1.10)


def test_sensitivity_a110_mode_explicitly_separated():
    """sensitivity_a110() preserves a=1.10 m margin study without conflating with ARC a=1.13 m."""
    arc = TokamakSystemModel().solve_power_balance()
    sens = TokamakSystemModel.sensitivity_a110().solve_power_balance()
    assert arc["a_m"] == pytest.approx(1.13)
    assert sens["a_m"] == pytest.approx(1.10)
    assert sens["Ip_MA"] == pytest.approx(11.6551, abs=1e-4)
    assert sens["peak_coil_field_T"] == pytest.approx(22.489, abs=1e-3)
    assert sens["all_engineering_limits_ok"] is True


def test_committed_json_and_csv_match_live_solver_zero_drift():
    """Verify data/system_verification.json and data/reactor_design_point.csv have zero drift."""
    live = TokamakSystemModel().solve_power_balance()

    json_path = REPO_ROOT / "data" / "system_verification.json"
    committed_json = json.loads(json_path.read_text(encoding="utf-8"))
    assert committed_json == live

    csv_path = REPO_ROOT / "data" / "reactor_design_point.csv"
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == ["Parameter", "Value", "Unit", "Domain"]
    expected_rows = [[str(c) for c in r] for r in build_design_point_csv_rows(live)]
    assert rows[1:] == expected_rows


def test_greenwald_troyon_and_ipb98_unit_checks():
    gw = calculate_greenwald_fraction(n_e20=1.30, Ip_MA=7.80, a=1.13)
    assert gw["greenwald_fraction"] == pytest.approx(0.6686, abs=1e-3)
    assert gw["greenwald_ok"] is True

    tr = calculate_troyon_beta_n(beta_t_pct=1.90, a=1.13, B0=9.20, Ip_MA=7.80)
    assert tr["beta_N"] == pytest.approx(2.5324, abs=1e-3)
    assert tr["troyon_ok"] is True

    tau = calculate_ipb98y2_confinement(
        Ip_MA=7.80, B0_T=9.20, n_e20_avg=1.30, R0_m=3.30, a_m=1.13, kappa_a=1.6952, P_loss_MW=143.6, H98=1.0
    )
    assert tau == pytest.approx(0.499, abs=0.01)
