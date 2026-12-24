"""Peer-reviewed benchmark comparisons for Tokamak Fusion Architecture 001.

Compares this repository's implemented ARC-class solver outputs (a = 1.10 m)
against verified published design points stored in data/peer_benchmarks.json
(ARC: Sorbom et al. 2015; SPARC: Creely et al. 2020, Rodriguez-Fernandez et al.
2022; ITER baseline: Creely et al. 2020 Table 1 / Bigot 2019).

Design principles
-----------------
* The published reference values are never used as solver inputs; the solver is
  run unchanged and its outputs are compared afterwards.
* Differences from published designs are *reported* (printed; visible with
  pytest -s), not forced to agree. Assertions only check (a) integrity and
  separation of the reference data, (b) limits that the published designs
  themselves respect, and (c) the explicitly logged a = 1.10 m vs a = 1.13 m
  ARC geometry delta.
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

IMPLEMENTED_A_M = 1.10
PUBLISHED_ARC_A_M = 1.13


@pytest.fixture(scope="module")
def peer():
    with PEER_PATH.open() as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def implemented():
    return TokamakSystemModel().solve_power_balance()


def _pct(model, ref):
    return 100.0 * (model - ref) / ref


def test_peer_benchmark_file_integrity_and_separation(peer):
    refs = peer["references"]
    for key in (
        "ARC_Sorbom_2015",
        "SPARC_Creely_2020",
        "SPARC_RodriguezFernandez_2022",
        "ITER_baseline",
    ):
        assert key in refs, key
    assert refs["ARC_Sorbom_2015"]["doi"] == "10.1016/j.fusengdes.2015.07.008"
    assert refs["SPARC_Creely_2020"]["doi"] == "10.1017/S0022377820001257"
    assert refs["SPARC_RodriguezFernandez_2022"]["doi"] == "10.1088/1741-4326/ac1654"
    # Published ARC minor radius (Table 1) is kept separate from the implemented value.
    assert refs["ARC_Sorbom_2015"]["values"]["a_m"] == pytest.approx(PUBLISHED_ARC_A_M)
    assert peer["implemented_model_reference"]["a_m"] == pytest.approx(IMPLEMENTED_A_M)
    # SPARC parameters agree between the two independent SPARC publications.
    s1 = refs["SPARC_Creely_2020"]["values"]
    s2 = refs["SPARC_RodriguezFernandez_2022"]["values"]
    for k in ("R0_m", "a_m", "B0_T", "Ip_MA"):
        assert s1[k] == pytest.approx(s2[k]), k


def test_implemented_design_point_unchanged(implemented):
    assert implemented["a_m"] == pytest.approx(IMPLEMENTED_A_M)
    assert implemented["R0_m"] == pytest.approx(3.30)
    assert implemented["B0_T"] == pytest.approx(9.20)
    assert implemented["Ip_MA"] == pytest.approx(11.6551, abs=1e-4)


def test_arc_minor_radius_delta_1p10_vs_1p13(peer, capsys):
    """Explicitly log the implemented a = 1.10 m vs published ARC a = 1.13 m delta."""
    arc = peer["references"]["ARC_Sorbom_2015"]["values"]
    base = TokamakSystemModel(a=IMPLEMENTED_A_M).solve_power_balance()
    alt = TokamakSystemModel(a=PUBLISHED_ARC_A_M).solve_power_balance()

    rows = [
        ("a [m]", IMPLEMENTED_A_M, PUBLISHED_ARC_A_M),
        ("aspect ratio R0/a", 3.30 / IMPLEMENTED_A_M, arc["R0_m"] / arc["a_m"]),
        ("Ip [MA] (repo q_cyl=3.20 scaling)", base["Ip_MA"], alt["Ip_MA"]),
        ("q95 (repo shaping formula)", base["q95_toroidal"], alt["q95_toroidal"]),
        ("plasma volume [m3]", base["plasma_volume_m3"], alt["plasma_volume_m3"]),
        ("B_peak [T] (repo 1/R, inboard build 0.85 m)", base["peak_coil_field_T"], alt["peak_coil_field_T"]),
        ("coil hoop stress [MPa]", base["coil_hoop_stress_MPa"], alt["coil_hoop_stress_MPa"]),
    ]
    lines = [
        "",
        "ARC minor-radius delta: implemented a = 1.10 m vs published ARC a = 1.13 m (Sorbom et al. 2015, Table 1)",
        "  (same repo model, only 'a' changed; all other repo inputs at defaults)",
    ]
    for name, v110, v113 in rows:
        lines.append(
            f"  {name:<44s} a=1.10: {v110:10.4f}   a=1.13: {v113:10.4f}   delta(1.13-1.10): {v113 - v110:+10.4f}"
        )
    lines.append(f"  published ARC plasma volume (Table 1): {arc['plasma_volume_m3']} m3")
    with capsys.disabled():
        print("\n".join(lines))

    assert base["a_m"] == pytest.approx(IMPLEMENTED_A_M)
    assert alt["a_m"] == pytest.approx(PUBLISHED_ARC_A_M)
    # Larger minor radius at fixed R0, B0 and inboard build raises Ip and moves the coil leg inward.
    assert alt["Ip_MA"] > base["Ip_MA"]
    assert alt["peak_coil_field_T"] > base["peak_coil_field_T"]
    # With the repo's fixed 0.85 m inboard build, a = 1.13 m puts B_peak exactly at the 23 T ARC limit.
    assert alt["peak_coil_field_T"] == pytest.approx(arc["B_peak_on_coil_T"], abs=5e-3)
    assert base["peak_coil_field_T"] < arc["B_peak_on_coil_T"]


def test_compare_implemented_outputs_with_published_arc(peer, implemented, capsys):
    arc = peer["references"]["ARC_Sorbom_2015"]["values"]
    kuang = peer["references"]["ARC_Kuang_2018_power_exhaust"]["values"]
    comparisons = [
        ("R0 [m]", implemented["R0_m"], arc["R0_m"]),
        ("a [m]", implemented["a_m"], arc["a_m"]),
        ("B0 [T]", implemented["B0_T"], arc["B0_T"]),
        ("B_peak [T]", implemented["peak_coil_field_T"], arc["B_peak_on_coil_T"]),
        ("Ip [MA]", implemented["Ip_MA"], arc["Ip_MA"]),
        ("q95", implemented["q95_toroidal"], arc["q95"]),
        ("plasma volume [m3]", implemented["plasma_volume_m3"], arc["plasma_volume_m3"]),
        ("Greenwald fraction", implemented["greenwald_fraction"], arc["greenwald_fraction"]),
        ("beta_N", implemented["troyon_beta_N"], arc["beta_N"]),
        ("P_fusion [MW]", implemented["P_fusion_MW"], arc["P_fusion_MW"]),
        ("Q (repo: imposed P_aux*Q)", implemented["Q_gain"], kuang["Q_gain"]),
        ("P_net electric [MW]", implemented["P_elec_net_MW"], arc["P_electric_net_MW"]),
        ("TBR (repo: imposed)", implemented["TBR"], arc["TBR_table"]),
    ]
    lines = ["", "Implemented ARC-class model (a = 1.10 m) vs published ARC (Sorbom et al. 2015):"]
    for name, mv, rv in comparisons:
        lines.append(
            f"  {name:<28s} model {mv:9.4f}   published {rv:8.3f}   diff {mv - rv:+9.4f} ({_pct(mv, rv):+6.1f} %)"
        )
    with capsys.disabled():
        print("\n".join(lines))

    # Same machine class: major radius and on-axis field agree with ARC.
    assert implemented["R0_m"] == pytest.approx(arc["R0_m"])
    assert implemented["B0_T"] == pytest.approx(arc["B0_T"])
    limits = peer["operational_limits_used_by_repo"]
    # Published ARC respects the limits the repo applies.
    assert arc["B_peak_on_coil_T"] <= limits["rebco_peak_field_max_T"]["value"]
    assert arc["greenwald_fraction"] <= limits["greenwald_fraction_max"]["value"]
    assert arc["beta_N"] <= limits["troyon_beta_N_no_wall_max"]["value"]
    # Implemented point respects the same limits.
    assert implemented["peak_coil_field_within_23T_limit"] is True
    assert implemented["greenwald_within_limit"] is True
    assert implemented["troyon_within_limit"] is True
    # Documented divergence: repo fixes q_cyl = 3.20, giving ~49 % more plasma current than published ARC.
    assert implemented["Ip_MA"] > arc["Ip_MA"]
    assert implemented["q95_toroidal"] < arc["q95"]


def test_repo_limit_formulae_reproduce_published_arc_and_sparc_fractions(peer):
    """Cross-check the repo's Greenwald/Troyon formulae against published fractions."""
    arc = peer["references"]["ARC_Sorbom_2015"]["values"]
    gw = calculate_greenwald_fraction(arc["n_avg_1e20_m3"], arc["Ip_MA"], arc["a_m"])
    bn = calculate_troyon_beta_n(arc["beta_toroidal_pct"], arc["a_m"], arc["B0_T"], arc["Ip_MA"])
    assert gw["greenwald_fraction"] == pytest.approx(arc["greenwald_fraction"], abs=0.01)
    assert bn["beta_N"] == pytest.approx(arc["beta_N"], abs=0.06)

    sp = peer["references"]["SPARC_RodriguezFernandez_2022"]["values"]
    gw_s = calculate_greenwald_fraction(sp["n_e_avg_1e20_m3"], sp["Ip_MA"], sp["a_m"])
    assert gw_s["greenwald_fraction"] == pytest.approx(sp["greenwald_fraction"], abs=0.01)


def test_compare_with_sparc_and_iter_baselines(peer, implemented, capsys):
    sparc = peer["references"]["SPARC_Creely_2020"]["values"]
    iter_ = peer["references"]["ITER_baseline"]["values"]
    lines = ["", "Implemented ARC-class model vs SPARC V2 (Creely et al. 2020) and ITER baseline:"]
    for name, mv, sv, iv in (
        ("R0 [m]", implemented["R0_m"], sparc["R0_m"], iter_["R0_m"]),
        ("a [m]", implemented["a_m"], sparc["a_m"], iter_["a_m"]),
        ("B0 [T]", implemented["B0_T"], sparc["B0_T"], iter_["B0_T"]),
        ("Ip [MA]", implemented["Ip_MA"], sparc["Ip_MA"], iter_["Ip_MA"]),
        ("P_fusion [MW]", implemented["P_fusion_MW"], sparc["P_fusion_MW"], iter_["P_fusion_MW"]),
        ("Q", implemented["Q_gain"], sparc["Q"], iter_["Q"]),
    ):
        lines.append(f"  {name:<14s} model {mv:8.3f}   SPARC {sv:8.3f}   ITER {iv:8.3f}")
    # Legacy ARC/SPARC hybrid check: ARC geometry + SPARC on-axis field.
    hybrid = calculate_peak_coil_field(3.30, IMPLEMENTED_A_M, sparc["B0_T"], 0.85)
    lines.append(
        f"  legacy hybrid (ARC R0=3.3 m, a=1.10 m + SPARC B0={sparc['B0_T']} T): B_peak = {hybrid['B_peak_T']} T"
    )
    with capsys.disabled():
        print("\n".join(lines))

    assert hybrid["B_peak_T"] > peer["operational_limits_used_by_repo"]["rebco_peak_field_max_T"]["value"]
    assert calculate_ip_scaling(3.30, IMPLEMENTED_A_M, sparc["B0_T"], 1.85, 3.20) == pytest.approx(15.4557, abs=1e-3)
    # SPARC and ITER are different machines; only ordering sanity is asserted.
    assert sparc["R0_m"] < implemented["R0_m"] < iter_["R0_m"]
    assert iter_["B0_T"] < implemented["B0_T"] < sparc["B0_T"]
