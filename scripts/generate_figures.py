#!/usr/bin/env python3
"""
Publication-Grade Figure Generator for Fusion-Arch-001 (Paper VII, v3.0.0)
Generates 300-DPI PNG and deterministic Vector SVG figures directly from the
self-consistent 0-D Bosch & Hale (1992) + IPB98(y,2) solver in
src/reactor_system_model.py and src/utils.py.
"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# Deterministic SVG output: stable element IDs across runs (matplotlib >= 3.x)
matplotlib.rcParams["svg.hashsalt"] = "tokamak-fusion-architecture-001"
SVG_METADATA = {"Date": None, "Creator": None}

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from src.reactor_system_model import TokamakSystemModel
from src.utils import (
    calculate_ip_scaling,
    calculate_toroidal_q95,
    calculate_peak_coil_field,
)

FIG_DIR = os.path.join(REPO_ROOT, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.labelweight": "bold",
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linestyle": "--",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "svg.fonttype": "none",
})

C_BLUE = "#0072B2"
C_RED = "#D55E00"
C_GREEN = "#009E73"
C_ORANGE = "#E69F00"
C_PURPLE = "#CC79A7"
C_DARK = "#1F2937"
C_GRAY = "#6B7280"


def save_fig(fig, stem):
    png_path = os.path.join(FIG_DIR, f"{stem}_300dpi.png")
    svg_path = os.path.join(FIG_DIR, f"{stem}_vector.svg")
    fig.savefig(png_path, dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(svg_path, bbox_inches="tight", facecolor="white", metadata=SVG_METADATA)
    plt.close(fig)
    print(f"Saved {stem} (.png & .svg)")


def make_figure1():
    """Figure 1: Cylindrical q_cyl vs Toroidal q95 Reconciliation & Plasma Current Scaling."""
    arc = TokamakSystemModel().solve_power_balance()
    sens = TokamakSystemModel.sensitivity_a110().solve_power_balance()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"wspace": 0.28})

    eps_vals = np.linspace(0.18, 0.42, 200)
    R0 = 3.30
    a_vals = eps_vals * R0
    q95_arc_curve = [calculate_toroidal_q95(R0, a, q_cyl=arc["q_cyl"], kappa=1.84, delta=0.375) for a in a_vals]
    q95_sens_curve = [calculate_toroidal_q95(R0, a, q_cyl=3.20, kappa=1.85, delta=0.33) for a in a_vals]

    ax1.plot(eps_vals, q95_arc_curve, color=C_BLUE, lw=2.4, label=r"ARC ($q_{\mathrm{cyl}} = 5.004 \rightarrow q_{95}(\varepsilon)$)")
    ax1.plot(eps_vals, q95_sens_curve, color=C_PURPLE, lw=2.0, ls="--", label=r"Sensitivity ($q_{\mathrm{cyl}} = 3.20 \rightarrow q_{95}(\varepsilon)$)")
    ax1.axhspan(2.0, 3.0, color=C_RED, alpha=0.10, label=r"Disruption-prone zone ($q_{95} < 3.0$)")

    ax1.scatter([1.13 / 3.30], [arc["q95_toroidal"]], color=C_GREEN, s=85, zorder=5, edgecolor="black", lw=1.0)
    ax1.scatter([1.10 / 3.30], [sens["q95_toroidal"]], color=C_PURPLE, s=75, zorder=5, edgecolor="black", lw=1.0)
    ax1.annotate(
        f"Published ARC (a=1.13 m)\n" + r"$I_p = 7.80$ MA, $q_{95} = $" + f"{arc['q95_toroidal']:.2f}",
        xy=(1.13 / 3.30, arc["q95_toroidal"]),
        xytext=(0.19, 7.6),
        fontsize=8.1,
        bbox=dict(boxstyle="round,pad=0.32", fc="#F0FDF4", ec=C_GREEN, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.3),
    )
    ax1.annotate(
        f"Sensitivity (a=1.10 m)\n" + r"$I_p = 11.66$ MA, $q_{95} = $" + f"{sens['q95_toroidal']:.2f}",
        xy=(1.10 / 3.30, sens["q95_toroidal"]),
        xytext=(0.19, 3.45),
        fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.30", fc="#FDF4FF", ec=C_PURPLE, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=C_PURPLE, lw=1.2),
    )
    ax1.set_xlabel(r"Inverse Aspect Ratio $\varepsilon = a / R_0$")
    ax1.set_ylabel("MHD Safety Factor")
    ax1.set_title(r"(a) Toroidal Shaping Factor: $q_{\mathrm{cyl}}$ vs. $q_{95}$")
    ax1.set_xlim(0.18, 0.42)
    ax1.set_ylim(2.0, 9.2)
    ax1.legend(loc="lower right", frameon=True, framealpha=0.92, fontsize=7.6)

    B0_vals = np.linspace(6.0, 13.5, 200)
    Ip_arc_curve = [calculate_ip_scaling(3.30, 1.13, b, 1.84, arc["q_cyl"]) for b in B0_vals]
    Ip_sens_curve = [calculate_ip_scaling(3.30, 1.10, b, 1.85, 3.20) for b in B0_vals]
    B0_max_23T_arc = 23.0 * (3.30 - 1.13 - 0.85) / 3.30  # 9.200 T

    ax2.plot(B0_vals, Ip_arc_curve, color=C_BLUE, lw=2.4, label=r"ARC ($a=1.13$ m, $q_{95}=7.11$)")
    ax2.plot(B0_vals, Ip_sens_curve, color=C_PURPLE, lw=2.0, ls="--", label=r"Sensitivity ($a=1.10$ m, $q_{95}=4.38$)")
    ax2.axvspan(B0_max_23T_arc, 13.5, color=C_RED, alpha=0.10, label=r"Exceeds REBCO $B_{\mathrm{peak}} > 23\;\mathrm{T}$ (a=1.13 m)")
    ax2.axvline(B0_max_23T_arc, color=C_RED, ls=":", lw=1.6)

    Ip_hyb = calculate_ip_scaling(3.30, 1.10, 12.20, 1.85, 3.20)
    ax2.scatter([9.20], [arc["Ip_MA"]], color=C_GREEN, s=85, zorder=5, edgecolor="black", lw=1.0)
    ax2.scatter([9.20], [sens["Ip_MA"]], color=C_PURPLE, s=75, zorder=5, edgecolor="black", lw=1.0)
    ax2.scatter([12.20], [Ip_hyb], color=C_RED, marker="X", s=95, zorder=5, edgecolor="black", lw=1.0)

    ax2.annotate(
        f"Published ARC\n" + r"$B_0 = 9.20$ T, $I_p = 7.80$ MA" + "\n" + r"$B_{\mathrm{peak}} = 23.00$ T",
        xy=(9.20, arc["Ip_MA"]),
        xytext=(6.2, 5.4),
        fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.32", fc="#F0FDF4", ec=C_GREEN, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.3),
    )
    ax2.annotate(
        f"Legacy Hybrid\n" + r"$B_0 = 12.2$ T, $I_p = $" + f"{Ip_hyb:.2f} MA\n" + r"$B_{\mathrm{peak}} = 29.82$ T (INFEASIBLE)",
        xy=(12.20, Ip_hyb),
        xytext=(9.4, 13.8),
        fontsize=7.9,
        bbox=dict(boxstyle="round,pad=0.30", fc="#FEF2F2", ec=C_RED, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.3),
    )
    ax2.set_xlabel(r"On-Axis Toroidal Field $B_0$ (T)")
    ax2.set_ylabel(r"Plasma Current $I_p$ (MA)")
    ax2.set_title("(b) Plasma Current Scaling & Inboard REBCO Limit")
    ax2.set_xlim(6.0, 13.5)
    ax2.set_ylim(4.5, 17.5)
    ax2.legend(loc="upper left", frameon=True, framealpha=0.92, fontsize=7.5)

    fig.suptitle("Figure 1: MHD Safety Factor Reconciliation & REBCO Field-Limited Current Scaling", fontsize=12, fontweight="bold", y=1.02)
    save_fig(fig, "figure1")


def make_figure2():
    """Figure 2: Inboard Radial Build, 1/R Toroidal Field Profile & REBCO 23 T Stress Limit."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"wspace": 0.28})

    R = np.linspace(1.28, 4.60, 300)
    B_arc = 9.20 * (3.30 / R)
    B_hyb = 12.20 * (3.30 / R)
    R_inb_arc = 3.30 - 1.13 - 0.85   # 1.32 m
    R_inb_sens = 3.30 - 1.10 - 0.85  # 1.35 m

    ax1.plot(R, B_hyb, color=C_RED, lw=2.2, ls="--", label=r"Legacy Hybrid ($B_0 = 12.2$ T $\rightarrow 29.82$ T)")
    ax1.plot(R, B_arc, color=C_BLUE, lw=2.5, label=r"Published ARC ($B_0 = 9.20$ T $\rightarrow 23.00$ T at $R_{\mathrm{inb}}=1.32$ m)")
    ax1.axhline(23.0, color=C_RED, lw=1.6, ls=":", label=r"REBCO Engineering Peak Limit ($23.0$ T)")
    ax1.axhspan(23.0, 33.0, color=C_RED, alpha=0.09)
    ax1.axvline(R_inb_arc, color=C_DARK, lw=1.3, ls="-.", alpha=0.7)
    ax1.axvspan(3.30 - 1.13, 3.30 + 1.13, color=C_BLUE, alpha=0.07, label=r"ARC Plasma ($R_0 \pm 1.13$ m)")

    ax1.scatter([R_inb_arc, R_inb_sens, R_inb_sens], [23.0, 22.489, 29.822], color=[C_GREEN, C_PURPLE, C_RED], s=80, zorder=5, edgecolor="black")
    ax1.text(R_inb_arc + 0.05, 11.5, r"$R_{\mathrm{inb}} = 1.32$ m" + "\n(ARC TF Leg)", fontsize=8.0, color=C_DARK)
    ax1.annotate("29.82 T\n(+29.7% over limit)", xy=(R_inb_sens, 29.822), xytext=(2.10, 28.0),
                 fontsize=8.0, color=C_RED, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.2))
    ax1.annotate("ARC: 23.00 T (a=1.13 m)\nSens: 22.49 T (a=1.10 m)", xy=(R_inb_arc, 23.0), xytext=(2.05, 18.8),
                 fontsize=8.0, color=C_GREEN, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.2))

    ax1.set_xlabel("Major Radial Coordinate $R$ (m)")
    ax1.set_ylabel("Toroidal Magnetic Field $B_T(R)$ (T)")
    ax1.set_title("(a) $1/R$ Toroidal Field Profile Across Radial Build")
    ax1.set_xlim(1.25, 4.60)
    ax1.set_ylim(5.0, 33.0)
    ax1.legend(loc="upper right", fontsize=7.4, frameon=True, framealpha=0.92)

    B0_grid = np.linspace(6.0, 13.0, 200)
    stress_vals = [calculate_peak_coil_field(3.30, 1.13, b, 0.85)["coil_hoop_stress_MPa"] for b in B0_grid]
    p_mag_vals = [calculate_peak_coil_field(3.30, 1.13, b, 0.85)["magnetic_pressure_MPa"] for b in B0_grid]

    ax2.plot(B0_grid, stress_vals, color=C_BLUE, lw=2.5, label=r"Cryogenic Case Hoop Stress $\sigma_{\mathrm{hoop}}$ (MPa, a=1.13 m)")
    ax2.plot(B0_grid, p_mag_vals, color=C_ORANGE, lw=2.0, ls="--", label=r"Magnetic Pressure $P_{\mathrm{mag}} = B_{\mathrm{peak}}^2 / (2\mu_0)$")
    ax2.axhline(800.0, color=C_RED, lw=1.6, ls=":", label=r"Inconel 718 / Nitronic-50 Allowable ($800$ MPa)")
    ax2.axhspan(800.0, 1300.0, color=C_RED, alpha=0.09)

    c_arc = calculate_peak_coil_field(3.30, 1.13, 9.20, 0.85)
    c_hyb = calculate_peak_coil_field(3.30, 1.10, 12.20, 0.85)
    ax2.scatter([9.20], [c_arc["coil_hoop_stress_MPa"]], color=C_GREEN, s=85, zorder=5, edgecolor="black")
    ax2.scatter([12.20], [c_hyb["coil_hoop_stress_MPa"]], color=C_RED, marker="X", s=95, zorder=5, edgecolor="black")

    ax2.annotate(f"Published ARC\n{c_arc['coil_hoop_stress_MPa']:.1f} MPa\n(Margin: {100*(1-c_arc['coil_hoop_stress_MPa']/800):.1f}%)",
                 xy=(9.20, c_arc["coil_hoop_stress_MPa"]), xytext=(6.25, 860),
                 fontsize=8.0, bbox=dict(boxstyle="round,pad=0.3", fc="#F0FDF4", ec=C_GREEN),
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.2))
    ax2.annotate(f"Hybrid Violation\n{c_hyb['coil_hoop_stress_MPa']:.1f} MPa\n(Exceeds 800 MPa)",
                 xy=(12.20, c_hyb["coil_hoop_stress_MPa"]), xytext=(9.35, 1080),
                 fontsize=8.0, bbox=dict(boxstyle="round,pad=0.3", fc="#FEF2F2", ec=C_RED),
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.2))

    ax2.set_xlabel(r"On-Axis Toroidal Field $B_0$ (T)")
    ax2.set_ylabel("Stress / Magnetic Pressure (MPa)")
    ax2.set_title("(b) Inboard TF Coil Structural Stress & Magnetic Pressure")
    ax2.set_xlim(6.0, 13.0)
    ax2.set_ylim(0, 1280)
    ax2.legend(loc="upper left", fontsize=7.4, frameon=True, framealpha=0.92)

    fig.suptitle("Figure 2: Inboard REBCO Magnet Field Profile & Cryogenic Case Stress Envelope", fontsize=12, fontweight="bold", y=1.02)
    save_fig(fig, "figure2")


def make_figure3():
    """Figure 3: Operational Stability Envelope (Greenwald & Troyon) and Divertor Margin."""
    res = TokamakSystemModel().solve_power_balance()
    sens = TokamakSystemModel.sensitivity_a110().solve_power_balance()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"wspace": 0.28})

    ax1.axvspan(0.85, 1.15, color=C_RED, alpha=0.12, label=r"Greenwald Density Limit ($f_G > 0.85$)")
    ax1.axhspan(2.80, 3.80, color=C_ORANGE, alpha=0.14, label=r"Troyon Ideal-MHD Limit ($\beta_N > 2.80$)")
    rect = mpatches.Rectangle((0.20, 0.80), 0.65, 2.00, facecolor="#ECFDF5", edgecolor=C_GREEN, lw=1.5, ls="--", alpha=0.55, label="Safe Operating Window")
    ax1.add_patch(rect)

    ax1.scatter([res["greenwald_fraction"]], [res["troyon_beta_N"]], color=C_BLUE, s=125, zorder=6, edgecolor="black", lw=1.2, label="v3.0.0 ARC (a=1.13 m)")
    ax1.scatter([sens["greenwald_fraction"]], [sens["troyon_beta_N"]], color=C_PURPLE, marker="D", s=80, zorder=6, edgecolor="black", lw=1.0, label="Sensitivity (a=1.10 m)")
    ax1.scatter([0.67, 0.85, 0.37], [2.59, 1.80, 1.00], color=[C_GREEN, C_GRAY, C_DARK], marker="^", s=70, zorder=5)
    ax1.text(0.69, 2.66, "ARC Table 1 (Sorbom 2015)", fontsize=7.6, color=C_GREEN, fontweight="bold")
    ax1.text(0.86, 1.82, "ITER Q=10", fontsize=7.8, color=C_GRAY, fontweight="bold")
    ax1.text(0.38, 1.04, "SPARC (Creely 2020)", fontsize=7.8, color=C_DARK, fontweight="bold")

    ax1.annotate(
        f"v3.0.0 ARC Point\n" + r"$f_G = $" + f"{res['greenwald_fraction']:.3f}" + r" ($\leq 0.85$)" + "\n" + r"$\beta_N = $" + f"{res['troyon_beta_N']:.3f}" + r" ($\leq 2.80$)",
        xy=(res["greenwald_fraction"], res["troyon_beta_N"]),
        xytext=(0.24, 2.25),
        fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=C_BLUE, lw=1.2),
        arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.3),
    )

    ax1.set_xlabel(r"Greenwald Density Fraction $f_G = n_e / n_G$")
    ax1.set_ylabel(r"Normalized Toroidal Beta $\beta_N$ (%$\cdot$m$\cdot$T/MA)")
    ax1.set_title("(a) Greenwald-Troyon MHD Stability Envelope")
    ax1.set_xlim(0.20, 1.10)
    ax1.set_ylim(0.80, 3.60)
    ax1.legend(loc="lower left", fontsize=7.2, frameon=True, framealpha=0.92)

    f_rad_vals = np.linspace(0.40, 0.90, 200)
    P_loss = res["P_loss_MW"]
    R_div = 3.30 * 0.85
    A_wetted = 2.0 * np.pi * R_div * 0.0015 * 5.0 / np.sin(np.radians(1.5))
    q_div_vals = P_loss * (1.0 - f_rad_vals) / A_wetted

    ax2.plot(f_rad_vals * 100, q_div_vals, color=C_BLUE, lw=2.5, label=r"Peak Divertor Heat Flux $q_{\mathrm{div,peak}}$")
    ax2.axhline(22.5, color=C_RED, ls="--", lw=1.8, label=r"Dryout Limit ($22.5\;\mathrm{MW/m^2}$)")
    ax2.axhspan(22.5, 30.0, color=C_RED, alpha=0.10)
    ax2.scatter([75.0], [res["P_div_peak_MW_m2"]], color=C_GREEN, s=95, zorder=5, edgecolor="black")
    ax2.annotate(
        f"Assumed Detached Regime\n" + r"$f_{\mathrm{rad,div}} = 75\%$, $q_{\mathrm{div}} = $" + f"{res['P_div_peak_MW_m2']:.2f} " + r"$\mathrm{MW/m^2}$" + f"\n(Safety Factor: {22.5/res['P_div_peak_MW_m2']:.2f}x)",
        xy=(75.0, res["P_div_peak_MW_m2"]),
        xytext=(43.0, 15.0),
        fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.35", fc="#F0FDF4", ec=C_GREEN, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.3),
    )
    ax2.set_xlabel(r"Assumed SOL/Divertor Radiated Fraction $f_{\mathrm{rad,div}}$ (%)")
    ax2.set_ylabel(r"Peak Divertor Heat Flux $q_{\mathrm{div}}$ ($\mathrm{MW/m^2}$)")
    ax2.set_title("(b) Divertor Thermal Exhaust & Radiative Margin")
    ax2.set_xlim(40, 90)
    ax2.set_ylim(2, 28)
    ax2.legend(loc="upper right", fontsize=7.5, frameon=True, framealpha=0.92)

    fig.suptitle("Figure 3: Plasma Operational Stability Window & Divertor Power Exhaust Margin", fontsize=12, fontweight="bold", y=1.02)
    save_fig(fig, "figure3")


def make_figure4():
    """Figure 4: Self-Consistent 0-D Power Balance & Multi-Physics Engineering Margin Audit."""
    res = TokamakSystemModel().solve_power_balance()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"wspace": 0.30})

    labels = [
        "Aux\n($P_{\\mathrm{aux}}$)",
        "Fusion\n($P_{\\mathrm{fus}}$)",
        "Thermal\n($P_{\\mathrm{th}}$)",
        "Gross Elec\n($P_{\\mathrm{gross}}$)",
        "Recirc\n($P_{\\mathrm{recirc}}$)",
        "Net Elec\n($P_{\\mathrm{net}}$)",
    ]
    vals = [
        res["P_aux_MW"],
        res["P_fusion_MW"],
        res["P_thermal_MW"],
        res["P_elec_gross_MW"],
        -res["P_recirc_MW"],
        res["P_elec_net_MW"],
    ]
    colors = [C_GRAY, C_BLUE, C_ORANGE, C_GREEN, C_RED, "#047857"]
    bars = ax1.bar(range(len(labels)), vals, color=colors, edgecolor="black", lw=0.8, width=0.60)
    ax1.axhline(0, color="black", lw=0.9)
    for bar, v in zip(bars, vals):
        y_pos = v + 14 if v >= 0 else v - 65
        ax1.text(bar.get_x() + bar.get_width() / 2, y_pos, f"{v:.1f}\nMW", ha="center", va="bottom", fontsize=7.8, fontweight="bold")
    ax1.set_xticks(range(len(labels)))
    ax1.set_xticklabels(labels, fontsize=7.8)
    ax1.set_ylabel("Power (MW)")
    ax1.set_title(f"(a) Self-Consistent 0-D Balance ($Q = {res['Q_gain']:.2f}$, FLiBe)")
    ax1.set_ylim(-275, 785)

    metrics = [
        (f"REBCO Peak Field\n({res['peak_coil_field_T']:.2f} / 23.0 T)", res["peak_coil_field_T"] / 23.0),
        (f"TF Coil Hoop Stress\n({res['coil_hoop_stress_MPa']:.1f} / 800 MPa)", res["coil_hoop_stress_MPa"] / 800.0),
        (f"Troyon $\\beta_N$\n({res['troyon_beta_N']:.3f} / 2.80)", res["troyon_beta_N"] / 2.80),
        (f"Greenwald $f_G$\n({res['greenwald_fraction']:.3f} / 0.85)", res["greenwald_fraction"] / 0.85),
        (f"Coupled Tsai-Wu FI\n({res['Tsai_Wu_FI']:.3f} / 1.00)", res["Tsai_Wu_FI"] / 1.0),
        (f"Divertor Heat Flux\n({res['P_div_peak_MW_m2']:.2f} / 22.5 MW/m$^2$)", res["P_div_peak_MW_m2"] / 22.5),
    ]
    y_idx = np.arange(len(metrics))
    utils = [m[1] * 100 for m in metrics]
    bar_colors = [C_ORANGE if u > 85 else C_BLUE if u > 60 else C_GREEN for u in utils]
    ax2.barh(y_idx, utils, color=bar_colors, edgecolor="black", lw=0.8, height=0.58)
    ax2.axvline(100.0, color=C_RED, ls="--", lw=1.8, label="Engineering Limit (100%)")
    for idx, u in enumerate(utils):
        ax2.text(u + 1.8, idx, f"{u:.1f}%", va="center", fontsize=8.2, fontweight="bold")
    ax2.set_yticks(y_idx)
    ax2.set_yticklabels([m[0] for m in metrics], fontsize=7.8)
    ax2.invert_yaxis()
    ax2.set_xlabel("Engineering Limit Utilization (%)")
    ax2.set_title(r"(b) Multi-Physics Design Margin Audit (All $\leq 100\%$)")
    ax2.set_xlim(0, 118)
    ax2.legend(loc="lower right", fontsize=7.8)

    fig.suptitle("Figure 4: Self-Consistent 0-D Plant Power Flow & Multi-Physics Margin Verification", fontsize=12, fontweight="bold", y=1.02)
    save_fig(fig, "figure4")


if __name__ == "__main__":
    make_figure1()
    make_figure2()
    make_figure3()
    make_figure4()
    print("All tokamak figures regenerated successfully.")
