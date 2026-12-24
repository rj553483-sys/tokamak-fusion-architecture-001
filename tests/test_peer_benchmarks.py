"""Peer-reviewed benchmark comparisons for Tokamak Fusion Architecture 001 (v3.0.0).

Compares this repository's self-consistent 0-D solver (primary published ARC geometry
a = 1.13 m and explicit a = 1.10 m inboard-margin sensitivity mode) against verified
published design points stored in data/peer_benchmarks.json:
  - ARC: Sorbom et al. (2015), Kuang et al. (2018)
  - SPARC V2: Creely et al. (2020), Rodriguez-Fernandez et al. (2022)
  - ITER baseline: Creely et al. (2020) Table 1 / Bigot (2019)
  - Bosch & Hale (1992) D-T reactivity, IPB98(y,2) (1999) confinement scaling
"""

import json
from pathlib import Path

import pytest

from src.reactor_system_model import TokamakSystemModel
from src.utils import (
    calculate_greenwald_fraction,
    calculate_ip_scaling,
    calculate_peak_coil_field,
    calculate_troyon_beta_n,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
PEER_PATH = REPO_ROOT / "data" / "peer_benchmarks.json"

SENSITIVITY_A_M = 1.10
PUBLISHED_ARC_A_M = 1.13


@pytest.fixture(scope="module")
def peer():
    with PEER_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def primary_arc():
    return TokamakSystemModel().solve_power_balance()


@pytest.fixture(scope="module")
def sensitivity_a110():
    return TokamakSystemModel.sensitivity_a110().solve_power_balance()


def _pct(model, ref):
    return 100.0 * (model - ref) / ref


def test_peer_benchmark_file_integrity_and_separation(peer):
    refs = peer["references"]
    for key in (
        "ARC_Sorbom_2015",
        "SPARC_Creely_2020",
        "SPARC_RodriguezFernandez_2022",
        "ITER_baseline",
        "Bosch_Hale_1992_DT",
        "IPB98_y2_1999",
    ):
        assert key in refs, key
    assert refs["ARC_Sorbom_2015"]["doi"] == "10.1016/j.fusengdes.2015.07.008"
    assert refs["SPARC_Creely_2020"]["doi"] == "10.1017/S0022377820001257"
    assert refs["SPARC_RodriguezFernandez_2022"]["doi"] == "10.1088/1741-4326/ac1654"
    assert refs["Bosch_Hale_1992_DT"]["doi"] == "10.1088/0029-5515/32/4/I07"
    assert refs["IPB98_y2_1999"]["doi"] == "10.1088/0029-5515/39/12/302"

    assert refs["ARC_Sorbom_2015"]["values"]["a_m"] == pytest.approx(PUBLISHED_ARC_A_M)
    assert peer["implemented_model_reference"]["primary_arc_a113"]["a_m"] == pytest.approx(PUBLISHED_ARC_A_M)
    assert peer["implemented_model_reference"]["sensitivity_a110"]["a_m"] == pytest.approx(SENSITIVITY_A_M)

    s1 = refs["SPARC_Creely_2020"]["values"]
    s2 = refs["SPARC_RodriguezFernandez_2022"]["values"]
    for k in ("R0_m", "a_m", "B0_T", "Ip_MA"):
        assert s1[k] == pytest.approx(s2[k]), k


def test_primary_arc_operating_point_matches_sorbom_2015_table1(peer, primary_arc, capsys):
    arc = peer["references"]["ARC_Sorbom_2015"]["values"]
    rows = [
        ("R0 [m]", primary_arc["R0_m"], arc["R0_m"]),
        ("a [m]", primary_arc["a_m"], arc["a_m"]),
        ("B0 [T]", primary_arc["B0_T"], arc["B0_T"]),
        ("B_peak [T]", primary_arc["peak_coil_field_T"], arc["B_peak_on_coil_T"]),
        ("Ip [MA]", primary_arc["Ip_MA"], arc["Ip_MA"]),
        ("q95", primary_arc["q95_toroidal"], arc["q95"]),
        ("plasma volume [m3]", primary_arc["plasma_volume_m3"], arc["plasma_volume_m3"]),
        ("Greenwald f_G", primary_arc["greenwald_fraction"], arc["greenwald_fraction"]),
        ("beta_T [%]", primary_arc["beta_t_pct"], arc["beta_toroidal_pct"]),
        ("beta_N", primary_arc["troyon_beta_N"], arc["beta_N"]),
        ("P_fusion [MW] (Bosch-Hale)", primary_arc["P_fusion_MW"], arc["P_fusion_MW"]),
        ("Q (0-D IPB98 kappa_a)", primary_arc["Q_gain"], arc["Q_plasma_abstract"]),
        ("TBR (assumed target)", primary_arc["TBR_assumed_target"], arc["TBR_table"]),
    ]
    lines = ["", "v3.0.0 Self-Consistent 0-D ARC Model vs Published ARC (Sorbom et al. 2015 Table 1):"]
    for name, mv, rv in rows:
        lines.append(f"  {name:<26s} model {mv:9.4f}   published {rv:8.3f}   diff {mv - rv:+8.4f} ({_pct(mv, rv):+6.1f} %)")
    with capsys.disabled():
        print("\n".join(lines))

    assert primary_arc["R0_m"] == pytest.approx(arc["R0_m"])
    assert primary_arc["a_m"] == pytest.approx(arc["a_m"])
    assert primary_arc["B0_T"] == pytest.approx(arc["B0_T"])
    assert primary_arc["Ip_MA"] == pytest.approx(arc["Ip_MA"])
    assert primary_arc["peak_coil_field_T"] == pytest.approx(arc["B_peak_on_coil_T"], abs=1e-3)
    assert primary_arc["P_fusion_MW"] == pytest.approx(arc["P_fusion_MW"], rel=0.01)
    assert primary_arc["greenwald_fraction"] == pytest.approx(arc["greenwald_fraction"], abs=0.01)
    assert primary_arc["troyon_beta_N"] == pytest.approx(arc["beta_N"], abs=0.02)
    assert primary_arc["q95_toroidal"] == pytest.approx(arc["q95"], rel=0.02)


def test_arc_minor_radius_sensitivity_1p13_vs_1p10(primary_arc, sensitivity_a110, capsys):
    """Explicitly log primary published ARC (a=1.13 m) vs sensitivity mode (a=1.10 m)."""
    rows = [
        ("a [m]", primary_arc["a_m"], sensitivity_a110["a_m"]),
        ("Ip [MA]", primary_arc["Ip_MA"], sensitivity_a110["Ip_MA"]),
        ("q95", primary_arc["q95_toroidal"], sensitivity_a110["q95_toroidal"]),
        ("plasma volume [m3]", primary_arc["plasma_volume_m3"], sensitivity_a110["plasma_volume_m3"]),
        ("B_peak [T]", primary_arc["peak_coil_field_T"], sensitivity_a110["peak_coil_field_T"]),
        ("coil hoop stress [MPa]", primary_arc["coil_hoop_stress_MPa"], sensitivity_a110["coil_hoop_stress_MPa"]),
        ("P_fusion [MW]", primary_arc["P_fusion_MW"], sensitivity_a110["P_fusion_MW"]),
        ("Q_gain (IPB98)", primary_arc["Q_gain"], sensitivity_a110["Q_gain"]),
    ]
    lines = ["", "Published ARC (a=1.13 m) vs Explicit Sensitivity Mode (a=1.10 m):"]
    for name, v113, v110 in rows:
        lines.append(f"  {name:<24s} a=1.13: {v113:9.4f}   a=1.10: {v110:9.4f}   delta: {v110 - v113:+9.4f}")
    with capsys.disabled():
        print("\n".join(lines))

    assert primary_arc["a_m"] == pytest.approx(PUBLISHED_ARC_A_M)
    assert sensitivity_a110["a_m"] == pytest.approx(SENSITIVITY_A_M)
    assert sensitivity_a110["peak_coil_field_T"] < primary_arc["peak_coil_field_T"]


def test_repo_limit_formulae_reproduce_published_arc_and_sparc_fractions(peer):
    arc = peer["references"]["ARC_Sorbom_2015"]["values"]
    gw = calculate_greenwald_fraction(arc["n_avg_1e20_m3"], arc["Ip_MA"], arc["a_m"])
    bn = calculate_troyon_beta_n(arc["beta_toroidal_pct"], arc["a_m"], arc["B0_T"], arc["Ip_MA"])
    assert gw["greenwald_fraction"] == pytest.approx(arc["greenwald_fraction"], abs=0.01)
    assert bn["beta_N"] == pytest.approx(arc["beta_N"], abs=0.06)

    sp = peer["references"]["SPARC_RodriguezFernandez_2022"]["values"]
    gw_s = calculate_greenwald_fraction(sp["n_e_avg_1e20_m3"], sp["Ip_MA"], sp["a_m"])
    assert gw_s["greenwald_fraction"] == pytest.approx(sp["greenwald_fraction"], abs=0.01)


def test_compare_with_sparc_and_iter_baselines(peer, primary_arc, capsys):
    sparc = peer["references"]["SPARC_Creely_2020"]["values"]
    iter_ = peer["references"]["ITER_baseline"]["values"]
    lines = ["", "v3.0.0 ARC-Class Model vs SPARC V2 (Creely et al. 2020) and ITER baseline:"]
    for name, mv, sv, iv in (
        ("R0 [m]", primary_arc["R0_m"], sparc["R0_m"], iter_["R0_m"]),
        ("a [m]", primary_arc["a_m"], sparc["a_m"], iter_["a_m"]),
        ("B0 [T]", primary_arc["B0_T"], sparc["B0_T"], iter_["B0_T"]),
        ("Ip [MA]", primary_arc["Ip_MA"], sparc["Ip_MA"], iter_["Ip_MA"]),
        ("P_fusion [MW]", primary_arc["P_fusion_MW"], sparc["P_fusion_MW"], iter_["P_fusion_MW"]),
        ("Q", primary_arc["Q_gain"], sparc["Q"], iter_["Q"]),
    ):
        lines.append(f"  {name:<14s} model {mv:8.3f}   SPARC {sv:8.3f}   ITER {iv:8.3f}")
    hybrid = calculate_peak_coil_field(3.30, SENSITIVITY_A_M, sparc["B0_T"], 0.85)
    lines.append(
        f"  legacy hybrid (ARC R0=3.3 m, a=1.10 m + SPARC B0={sparc['B0_T']} T): B_peak = {hybrid['B_peak_T']} T"
    )
    with capsys.disabled():
        print("\n".join(lines))

    assert hybrid["B_peak_T"] > peer["operational_limits_used_by_repo"]["rebco_peak_field_max_T"]["value"]
    assert calculate_ip_scaling(3.30, SENSITIVITY_A_M, sparc["B0_T"], 1.85, 3.20) == pytest.approx(15.4557, abs=1e-3)
    assert sparc["R0_m"] < primary_arc["R0_m"] < iter_["R0_m"]
    assert iter_["B0_T"] < primary_arc["B0_T"] < sparc["B0_T"]
