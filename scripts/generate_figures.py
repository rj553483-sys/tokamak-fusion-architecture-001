#!/usr/bin/env python3
"""
Publication-Grade Figure Generator for Fusion-Arch-001 (Paper VII)
Generates 300-DPI PNG and Vector SVG figures directly from src/reactor_system_model.py
and src/utils.py.
"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Deterministic SVG output: stable element IDs across runs (matplotlib >= 3.x)
matplotlib.rcParams['svg.hashsalt'] = 'tokamak-fusion-architecture-001'
SVG_METADATA = {'Date': None, 'Creator': None}
import matplotlib.patches as mpatches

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
    "legend.fontsize": 8.3,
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
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"wspace": 0.28})

    eps_vals = np.linspace(0.18, 0.42, 200)
    R0 = 3.30
    a_vals = eps_vals * R0
    q95_vals = [calculate_toroidal_q95(R0, a, q_cyl=3.20, kappa=1.85, delta=0.33) for a in a_vals]

    ax1.plot(eps_vals, q95_vals, color=C_BLUE, lw=2.4, label=r"Toroidal $q_{95}(\varepsilon)$ for $q_{\mathrm{cyl}} = 3.20$")
    ax1.axhline(3.20, color=C_GRAY, ls="--", lw=1.6, label=r"Cylindrical $q_{\mathrm{cyl}} = 3.20$ (aspect-ratio blind)")
    ax1.axhspan(2.0, 3.0, color=C_RED, alpha=0.10, label=r"Disruption-prone zone ($q_{95} < 3.0$)")

    eps_nom = 1.10 / 3.30
    q95_nom = calculate_toroidal_q95(3.30, 1.10, 3.20, 1.85, 0.33)
    ax1.scatter([eps_nom], [q95_nom], color=C_GREEN, s=80, zorder=5, edgecolor="black", lw=1.0)
    ax1.annotate(
        f"ARC-Class Point\n" + r"$\varepsilon = 1/3$, $q_{95} = $" + f"{q95_nom:.3f}\n" + r"($q_{95}/q_{\mathrm{cyl}} = $" + f"{q95_nom/3.20:.2f})",
        xy=(eps_nom, q95_nom),
        xytext=(0.195, 5.15),
        fontsize=8.3,
        bbox=dict(boxstyle="round,pad=0.35", fc="#F0FDF4", ec=C_GREEN, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.3),
    )
    ax1.set_xlabel(r"Inverse Aspect Ratio $\varepsilon = a / R_0$")
    ax1.set_ylabel("MHD Safety Factor")
    ax1.set_title(r"(a) Toroidal Shaping Factor: $q_{\mathrm{cyl}}$ vs. $q_{95}$")
    ax1.set_xlim(0.18, 0.42)
    ax1.set_ylim(2.2, 6.2)
    ax1.legend(loc="lower right", frameon=True, framealpha=0.92)

    B0_vals = np.linspace(6.0, 13.5, 200)
    Ip_vals = [calculate_ip_scaling(3.30, 1.10, b, 1.85, 3.20) for b in B0_vals]
    B0_max_23T = 23.0 * (3.30 - 1.10 - 0.85) / 3.30  # 9.409 T

    ax2.plot(B0_vals, Ip_vals, color=C_BLUE, lw=2.4, label=r"$I_p(B_0)$ at $q_{\mathrm{cyl}}=3.20$ ($q_{95}=4.383$)")
    ax2.axvspan(B0_max_23T, 13.5, color=C_RED, alpha=0.11, label=r"Exceeds REBCO $B_{\mathrm{peak}} > 23\;\mathrm{T}$")
    ax2.axvline(B0_max_23T, color=C_RED, ls=":", lw=1.6)

    Ip_arc = calculate_ip_scaling(3.30, 1.10, 9.20, 1.85, 3.20)
    Ip_hyb = calculate_ip_scaling(3.30, 1.10, 12.20, 1.85, 3.20)
    ax2.scatter([9.20], [Ip_arc], color=C_GREEN, s=85, zorder=5, edgecolor="black", lw=1.0)
    ax2.scatter([12.20], [Ip_hyb], color=C_RED, marker="X", s=95, zorder=5, edgecolor="black", lw=1.0)

    ax2.annotate(
        f"Reconciled ARC-Class\n" + r"$B_0 = 9.20$ T, $I_p = $" + f"{Ip_arc:.2f} MA\n" + r"$B_{\mathrm{peak}} = 22.49$ T $\leq 23$ T",
        xy=(9.20, Ip_arc),
        xytext=(6.2, 14.3),
        fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.35", fc="#F0FDF4", ec=C_GREEN, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.3),
    )
    ax2.annotate(
        f"Legacy ARC/SPARC Hybrid\n" + r"$B_0 = 12.2$ T, $I_p = $" + f"{Ip_hyb:.2f} MA\n" + r"$B_{\mathrm{peak}} = 29.82$ T (INFEASIBLE)",
        xy=(12.20, Ip_hyb),
        xytext=(9.55, 9.4),
        fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.35", fc="#FEF2F2", ec=C_RED, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.3),
    )
    ax2.set_xlabel(r"On-Axis Toroidal Field $B_0$ (T)")
    ax2.set_ylabel(r"Plasma Current $I_p$ (MA)")
    ax2.set_title("(b) Plasma Current Scaling & Inboard REBCO Limit")
    ax2.set_xlim(6.0, 13.5)
    ax2.set_ylim(7.2, 17.5)
    ax2.legend(loc="lower right", frameon=True, framealpha=0.92)

    fig.suptitle("Figure 1: MHD Safety Factor Reconciliation & REBCO Field-Limited Current Scaling", fontsize=12, fontweight="bold", y=1.02)
    save_fig(fig, "figure1")

def make_figure2():
    """Figure 2: Inboard Radial Build, 1/R Toroidal Field Profile & REBCO 23 T Stress Limit."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"wspace": 0.28})

    R = np.linspace(1.30, 4.60, 300)
    B_arc = 9.20 * (3.30 / R)
    B_hyb = 12.20 * (3.30 / R)
    R_inb = 3.30 - 1.10 - 0.85

    ax1.plot(R, B_hyb, color=C_RED, lw=2.2, ls="--", label=r"Legacy Hybrid ($B_0 = 12.2$ T $\rightarrow B_{\mathrm{peak}} = 29.82$ T)")
    ax1.plot(R, B_arc, color=C_BLUE, lw=2.5, label=r"Reconciled ARC-Class ($B_0 = 9.20$ T $\rightarrow B_{\mathrm{peak}} = 22.49$ T)")
    ax1.axhline(23.0, color=C_RED, lw=1.6, ls=":", label=r"REBCO Engineering Peak Limit ($23.0$ T)")
    ax1.axhspan(23.0, 33.0, color=C_RED, alpha=0.09)
    ax1.axvline(R_inb, color=C_DARK, lw=1.3, ls="-.", alpha=0.7)
    ax1.axvspan(2.20, 4.40, color=C_BLUE, alpha=0.07, label=r"Plasma Cross-Section ($R_0 \pm a$)")

    ax1.scatter([R_inb, R_inb], [22.489, 29.822], color=[C_GREEN, C_RED], s=80, zorder=5, edgecolor="black")
    ax1.text(R_inb + 0.06, 12.0, r"$R_{\mathrm{inb}} = 1.35$ m" + "\n(TF Coil Leg)", fontsize=8.1, color=C_DARK)
    ax1.annotate("29.82 T\n(+29.7% over limit)", xy=(R_inb, 29.822), xytext=(2.10, 28.0),
                 fontsize=8.1, color=C_RED, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.2))
    ax1.annotate("22.49 T\n(Safe margin)", xy=(R_inb, 22.489), xytext=(2.10, 19.3),
                 fontsize=8.1, color=C_GREEN, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.2))

    ax1.set_xlabel("Major Radial Coordinate $R$ (m)")
    ax1.set_ylabel("Toroidal Magnetic Field $B_T(R)$ (T)")
    ax1.set_title("(a) $1/R$ Toroidal Field Profile Across Radial Build")
    ax1.set_xlim(1.25, 4.60)
    ax1.set_ylim(5.0, 33.0)
    ax1.legend(loc="upper right", fontsize=7.6, frameon=True, framealpha=0.92)

    B0_grid = np.linspace(6.0, 13.0, 200)
    stress_vals = [calculate_peak_coil_field(3.30, 1.10, b, 0.85)["coil_hoop_stress_MPa"] for b in B0_grid]
    p_mag_vals = [calculate_peak_coil_field(3.30, 1.10, b, 0.85)["magnetic_pressure_MPa"] for b in B0_grid]

    ax2.plot(B0_grid, stress_vals, color=C_BLUE, lw=2.5, label=r"Cryogenic Case Hoop Stress $\sigma_{\mathrm{hoop}}$ (MPa)")
    ax2.plot(B0_grid, p_mag_vals, color=C_ORANGE, lw=2.0, ls="--", label=r"Magnetic Pressure $P_{\mathrm{mag}} = B_{\mathrm{peak}}^2 / (2\mu_0)$")
    ax2.axhline(800.0, color=C_RED, lw=1.6, ls=":", label=r"Inconel 718 / Nitronic-50 Allowable ($800$ MPa)")
    ax2.axhspan(800.0, 1300.0, color=C_RED, alpha=0.09)

    c_arc = calculate_peak_coil_field(3.30, 1.10, 9.20, 0.85)
    c_hyb = calculate_peak_coil_field(3.30, 1.10, 12.20, 0.85)
    ax2.scatter([9.20], [c_arc["coil_hoop_stress_MPa"]], color=C_GREEN, s=85, zorder=5, edgecolor="black")
    ax2.scatter([12.20], [c_hyb["coil_hoop_stress_MPa"]], color=C_RED, marker="X", s=95, zorder=5, edgecolor="black")

    ax2.annotate(f"ARC-Class\n{c_arc['coil_hoop_stress_MPa']:.1f} MPa\n(Margin: 24.5%)",
                 xy=(9.20, c_arc["coil_hoop_stress_MPa"]), xytext=(6.25, 860),
                 fontsize=8.1, bbox=dict(boxstyle="round,pad=0.3", fc="#F0FDF4", ec=C_GREEN),
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.2))
    ax2.annotate(f"Hybrid Violation\n{c_hyb['coil_hoop_stress_MPa']:.1f} MPa\n(Exceeds 800 MPa)",
                 xy=(12.20, c_hyb["coil_hoop_stress_MPa"]), xytext=(9.35, 1080),
                 fontsize=8.1, bbox=dict(boxstyle="round,pad=0.3", fc="#FEF2F2", ec=C_RED),
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.2))

    ax2.set_xlabel(r"On-Axis Toroidal Field $B_0$ (T)")
    ax2.set_ylabel("Stress / Magnetic Pressure (MPa)")
    ax2.set_title("(b) Inboard TF Coil Structural Stress & Magnetic Pressure")
    ax2.set_xlim(6.0, 13.0)
    ax2.set_ylim(0, 1280)
    ax2.legend(loc="upper left", fontsize=7.6, frameon=True, framealpha=0.92)

    fig.suptitle("Figure 2: Inboard REBCO Magnet Field Profile & Cryogenic Case Stress Envelope", fontsize=12, fontweight="bold", y=1.02)
    save_fig(fig, "figure2")

def make_figure3():
    """Figure 3: Operational Stability Envelope (Greenwald Density Fraction & Troyon Beta_N)."""
    model = TokamakSystemModel()
    res = model.solve_power_balance()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"wspace": 0.28})

    ax1.axvspan(0.85, 1.15, color=C_RED, alpha=0.12, label=r"Greenwald Density Limit ($f_G > 0.85$)")
    ax1.axhspan(2.80, 3.80, color=C_ORANGE, alpha=0.14, label=r"Troyon Ideal-MHD Limit ($\beta_N > 2.80$)")
    rect = mpatches.Rectangle((0.20, 0.80), 0.65, 2.00, facecolor="#ECFDF5", edgecolor=C_GREEN, lw=1.5, ls="--", alpha=0.55, label="Safe H-Mode Operating Window")
    ax1.add_patch(rect)

    ax1.scatter([res["greenwald_fraction"]], [res["troyon_beta_N"]], color=C_BLUE, s=120, zorder=6, edgecolor="black", lw=1.2, label="Fusion-Arch-001 (v2.0.0)")
    ax1.scatter([0.67, 0.85, 0.37], [2.59, 1.80, 1.05], color=[C_PURPLE, C_GRAY, C_DARK], marker="^", s=70, zorder=5)
    ax1.text(0.68, 2.63, "ARC (Sorbom 2015)", fontsize=7.9, color=C_PURPLE, fontweight="bold")
    ax1.text(0.86, 1.82, "ITER Q=10", fontsize=7.9, color=C_GRAY, fontweight="bold")
    ax1.text(0.38, 1.08, "SPARC (Creely 2020)", fontsize=7.9, color=C_DARK, fontweight="bold")

    ax1.annotate(
        f"Design Point\n" + r"$f_G = $" + f"{res['greenwald_fraction']:.3f}" + r" ($\leq 0.85$)" + "\n" + r"$\beta_N = $" + f"{res['troyon_beta_N']:.3f}" + r" ($\leq 2.80$)",
        xy=(res["greenwald_fraction"], res["troyon_beta_N"]),
        xytext=(0.24, 2.25),
        fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=C_BLUE, lw=1.2),
        arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.3),
    )

    ax1.set_xlabel(r"Greenwald Density Fraction $f_G = n_e / n_G$")
    ax1.set_ylabel(r"Normalized Toroidal Beta $\beta_N$ (%$\cdot$m$\cdot$T/MA)")
    ax1.set_title("(a) Greenwald-Troyon MHD Stability Envelope")
    ax1.set_xlim(0.20, 1.10)
    ax1.set_ylim(0.80, 3.60)
    ax1.legend(loc="lower left", fontsize=7.5, frameon=True, framealpha=0.92)

    f_rad_vals = np.linspace(0.40, 0.90, 200)
    P_loss = res["P_alpha_MW"] + 50.0
    R_div = 3.30 * 0.85
    A_wetted = 2.0 * np.pi * R_div * 0.0015 * 5.0 / np.sin(np.radians(1.5))
    q_div_vals = P_loss * (1.0 - f_rad_vals) / A_wetted

    ax2.plot(f_rad_vals * 100, q_div_vals, color=C_BLUE, lw=2.5, label=r"Peak Divertor Heat Flux $q_{\mathrm{div,peak}}$")
    ax2.axhline(22.5, color=C_RED, ls="--", lw=1.8, label=r"Dryout Limit ($22.5\;\mathrm{MW/m^2}$)")
    ax2.axhspan(22.5, 30.0, color=C_RED, alpha=0.10)
    ax2.scatter([75.0], [res["P_div_peak_MW_m2"]], color=C_GREEN, s=95, zorder=5, edgecolor="black")
    ax2.annotate(
        f"Nominal Detached Regime\n" + r"$f_{\mathrm{rad}} = 75\%$, $q_{\mathrm{div}} = $" + f"{res['P_div_peak_MW_m2']:.2f} " + r"$\mathrm{MW/m^2}$" + f"\n(Safety Factor: {22.5/res['P_div_peak_MW_m2']:.2f}x)",
        xy=(75.0, res["P_div_peak_MW_m2"]),
        xytext=(44.0, 14.5),
        fontsize=8.2,
        bbox=dict(boxstyle="round,pad=0.35", fc="#F0FDF4", ec=C_GREEN, lw=1.0),
        arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.3),
    )
    ax2.set_xlabel(r"Core + SOL Radiated Power Fraction $f_{\mathrm{rad}}$ (%)")
    ax2.set_ylabel(r"Peak Divertor Heat Flux $q_{\mathrm{div}}$ ($\mathrm{MW/m^2}$)")
    ax2.set_title("(b) Divertor Thermal Exhaust & Radiative Margin")
    ax2.set_xlim(40, 90)
    ax2.set_ylim(2, 28)
    ax2.legend(loc="upper right", fontsize=7.6, frameon=True, framealpha=0.92)

    fig.suptitle("Figure 3: Plasma Operational Stability Window & Divertor Power Exhaust Margin", fontsize=12, fontweight="bold", y=1.02)
    save_fig(fig, "figure3")

def make_figure4():
    """Figure 4: Reactor Power Balance & Multi-Physics Engineering Margin Audit."""
    model = TokamakSystemModel()
    res = model.solve_power_balance()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6), gridspec_kw={"wspace": 0.30})

    labels = [
        "Aux\n($P_{\\mathrm{aux}}$)",
        "Fusion\n($P_{\\mathrm{fus}}$)",
        "Thermal\n($P_{\\mathrm{th}}$)",
        "Gross Elec\n($P_{\\mathrm{gross}}$)",
        "Recirc\n($P_{\\mathrm{recirc}}$)",
        "Net Elec\n($P_{\\mathrm{net}}$)",
    ]
    vals = [50.0, res["P_fusion_MW"], res["P_fusion_MW"]*1.15 + 50.0, res["P_elec_gross_MW"], -85.0, res["P_elec_net_MW"]]
    colors = [C_GRAY, C_BLUE, C_ORANGE, C_GREEN, C_RED, "#047857"]
    bars = ax1.bar(range(len(labels)), vals, color=colors, edgecolor="black", lw=0.8, width=0.60)
    ax1.axhline(0, color="black", lw=0.9)
    for bar, v in zip(bars, vals):
        y_pos = v + 14 if v >= 0 else v - 55
        ax1.text(bar.get_x() + bar.get_width()/2, y_pos, f"{v:.1f}\nMW", ha="center", va="bottom", fontsize=7.9, fontweight="bold")
    ax1.set_xticks(range(len(labels)))
    ax1.set_xticklabels(labels, fontsize=7.9)
    ax1.set_ylabel("Power (MW)")
    ax1.set_title(r"(a) Steady-State Power Balance ($Q = 11$, $TBR = 1.18$)")
    ax1.set_ylim(-155, 785)

    metrics = [
        ("REBCO Peak Field\n(22.49 / 23.0 T)", res["peak_coil_field_T"] / 23.0),
        ("TF Coil Hoop Stress\n(603.7 / 800 MPa)", res["coil_hoop_stress_MPa"] / 800.0),
        (r"Troyon $\beta_N$" + "\n(2.084 / 2.80)", res["troyon_beta_N"] / 2.80),
        (r"Greenwald $f_G$" + "\n(0.587 / 0.85)", res["greenwald_fraction"] / 0.85),
        ("Tsai-Wu Vacuum Vessel\n(FI = 0.421 / 1.0)", res["Tsai_Wu_FI"] / 1.0),
        (r"Divertor Heat Flux" + "\n(7.92 / 22.5 MW/m$^2$)", res["P_div_peak_MW_m2"] / 22.5),
    ]
    y_idx = np.arange(len(metrics))
    utils = [m[1] * 100 for m in metrics]
    bar_colors = [C_ORANGE if u > 85 else C_BLUE if u > 60 else C_GREEN for u in utils]
    ax2.barh(y_idx, utils, color=bar_colors, edgecolor="black", lw=0.8, height=0.58)
    ax2.axvline(100.0, color=C_RED, ls="--", lw=1.8, label="Engineering Limit (100%)")
    for idx, u in enumerate(utils):
        ax2.text(u + 1.8, idx, f"{u:.1f}%", va="center", fontsize=8.3, fontweight="bold")
    ax2.set_yticks(y_idx)
    ax2.set_yticklabels([m[0] for m in metrics], fontsize=7.9)
    ax2.invert_yaxis()
    ax2.set_xlabel("Engineering Limit Utilization (%)")
    ax2.set_title(r"(b) Multi-Physics Design Margin Audit (All $\leq 100\%$)")
    ax2.set_xlim(0, 118)
    ax2.legend(loc="lower right", fontsize=7.9)

    fig.suptitle("Figure 4: Plant Power Flow & Multi-Physics Engineering Margin Verification", fontsize=12, fontweight="bold", y=1.02)
    save_fig(fig, "figure4")

if __name__ == "__main__":
    make_figure1()
    make_figure2()
    make_figure3()
    make_figure4()
    print("All tokamak figures regenerated successfully.")
