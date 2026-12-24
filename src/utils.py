"""
Utility Functions for Tokamak System Scaling, Magnet Limits, Operational Stability,
and Structural Mechanics.
Manuscript ID: Fusion-Arch-001 (Paper VII)

References:
- Sorbom et al. (2015), ARC: A compact, high-field, fusion nuclear science facility and
  demonstration power plant with demountable magnets, Fusion Eng. Des. 100, 378-405.
- Creely et al. (2020), Overview of the SPARC tokamak, J. Plasma Phys. 86, 865860502.
- Greenwald (2002), Density limits in toroidal plasmas, Plasma Phys. Control. Fusion 44, R27.
- Troyon et al. (1984), MHD-limits to plasma confinement, Plasma Phys. Control. Fusion 26, 209.
"""

import numpy as np


def calculate_ip_scaling(R0: float, a: float, B0: float, kappa: float, q_cyl: float) -> float:
    """
    Calculates plasma current Ip (MA) from the cylindrical safety factor q_cyl:
        Ip = (5 * a^2 * B0 / (R0 * q_cyl)) * ((1 + kappa^2) / 2)

    Note: The right-hand side defines the *cylindrical* safety factor q_cyl, NOT
    the toroidal edge safety factor q95. For R0=3.3 m, a=1.1 m, B0=12.2 T, kappa=1.85,
    q_cyl = 3.20 yields Ip = 15.46 MA, corresponding to toroidal q95 ~ 4.38 via
    calculate_toroidal_q95().
    """
    return float((5.0 * (a ** 2) * B0 / (R0 * q_cyl)) * ((1.0 + kappa ** 2) / 2.0))


def calculate_toroidal_q95(R0: float, a: float, q_cyl: float, kappa: float = 1.85, delta: float = 0.33) -> float:
    """
    Converts cylindrical safety factor q_cyl to toroidal 95%-flux safety factor q95
    using the ITER Physics Basis / Uckan (1990) toroidal shaping factor:
        q95 = q_cyl * ((1.17 - 0.65 * eps) / (1 - eps^2)^2)
                    * ((1 + kappa^2 * (1 + 2*delta^2 - 1.2*delta^3)) / (1 + kappa^2))
    where eps = a / R0.

    For R0 = 3.3 m, a = 1.1 m (eps = 1/3), kappa = 1.85, delta = 0.33, q_cyl = 3.20:
        q95 = 4.383 (reconciling q_cyl = 3.2 vs q95 ~ 4.38 for Ip = 15.46 MA).
    """
    eps = a / R0
    toroidal_factor = (1.17 - 0.65 * eps) / ((1.0 - eps ** 2) ** 2)
    shaping_factor = (1.0 + (kappa ** 2) * (1.0 + 2.0 * (delta ** 2) - 1.2 * (delta ** 3))) / (1.0 + kappa ** 2)
    return float(q_cyl * toroidal_factor * shaping_factor)


def calculate_peak_coil_field(R0: float, a: float, B0: float, radial_build_inboard_m: float = 0.85) -> dict:
    """
    Computes peak toroidal field on the inboard REBCO TF coil leg (1/R law):
        R_inboard = R0 - a - radial_build_inboard_m
        B_peak    = B0 * (R0 / R_inboard)

    Checks against the ~23 T engineering peak-field limit for REBCO TF magnets
    (Sorbom et al. 2015; Creely et al. 2020) and estimates structural hoop stress
    sigma_hoop ~ (B_peak^2 / (2 * mu0)) * (R_inboard / t_case) in MPa.
    """
    mu0 = 4.0 * np.pi * 1e-7
    r_inboard = R0 - a - radial_build_inboard_m
    if r_inboard <= 0.0:
        raise ValueError("Inboard radial build exceeds R0 - a.")
    b_peak = B0 * (R0 / r_inboard)
    # Magnetic pressure B_peak^2 / (2*mu0) in MPa and thin-shell hoop stress proxy (t_case = 0.45 m)
    p_mag_mpa = (b_peak ** 2) / (2.0 * mu0) / 1.0e6
    sigma_hoop_mpa = p_mag_mpa * (r_inboard / 0.45)
    b_peak_limit_t = 23.0
    stress_limit_mpa = 800.0  # Inconel 718 / Nitronic-50 cryogenic case allowable
    return {
        "R_inboard_m": round(float(r_inboard), 4),
        "B_peak_T": round(float(b_peak), 3),
        "B_peak_limit_T": b_peak_limit_t,
        "B_peak_within_limit": bool(b_peak <= b_peak_limit_t),
        "magnetic_pressure_MPa": round(float(p_mag_mpa), 2),
        "coil_hoop_stress_MPa": round(float(sigma_hoop_mpa), 2),
        "stress_limit_MPa": stress_limit_mpa,
        "coil_stress_within_limit": bool(sigma_hoop_mpa <= stress_limit_mpa),
    }


def calculate_greenwald_fraction(n_e20: float, Ip_MA: float, a: float) -> dict:
    """
    Computes Greenwald density limit n_G [10^20 m^-3] = Ip / (pi * a^2)
    and Greenwald fraction f_G = n_e20 / n_G (operational bound f_G <= 0.85).
    """
    n_g = Ip_MA / (np.pi * (a ** 2))
    f_g = n_e20 / n_g
    return {
        "n_e20": round(float(n_e20), 4),
        "n_G_20": round(float(n_g), 4),
        "greenwald_fraction": round(float(f_g), 4),
        "greenwald_ok": bool(f_g <= 0.85),
    }


def calculate_troyon_beta_n(beta_t_pct: float, a: float, B0: float, Ip_MA: float, limit: float = 2.8) -> dict:
    """
    Computes normalized toroidal beta (Troyon limit):
        beta_N = beta_t[%] * a[m] * B0[T] / Ip[MA]
    Operational stability bound: beta_N <= 2.8 (no-wall ideal kink limit).
    """
    beta_n = beta_t_pct * a * B0 / Ip_MA
    return {
        "beta_t_pct": round(float(beta_t_pct), 4),
        "beta_N": round(float(beta_n), 4),
        "beta_N_limit": limit,
        "troyon_ok": bool(beta_n <= limit),
    }


def evaluate_tsai_wu_structural_reserve(
    sigma_1: float,
    sigma_2: float,
    tau_12: float,
    F1: float = 1.2e-4,
    F2: float = 1.2e-4,
    F11: float = 1.5e-6,
    F22: float = 1.5e-6,
    F66: float = 4.0e-6,
    F12: float = -0.75e-6,
) -> dict:
    """
    Evaluates the 3D anisotropic Tsai-Wu structural failure criterion:
    FI = F1*sigma1 + F2*sigma2 + F11*sigma1^2 + F22*sigma2^2 + F66*tau12^2 + 2*F12*sigma1*sigma2 <= 1.0
    """
    fi = (
        F1 * sigma_1
        + F2 * sigma_2
        + F11 * (sigma_1 ** 2)
        + F22 * (sigma_2 ** 2)
        + F66 * (tau_12 ** 2)
        + 2.0 * F12 * sigma_1 * sigma_2
    )
    fos = 1.0 / np.sqrt(fi) if fi > 0 else 999.0
    srr = (1.0 - fi) / fi if fi > 0 else 999.0
    return {
        "failure_index": float(fi),
        "factor_of_safety": float(fos),
        "structural_reserve_ratio": float(srr),
        "is_safe": bool(fi <= 1.0),
    }


def calculate_rebco_magnetic_energy_density(B0: float, mu0: float = 4.0 * np.pi * 1e-7) -> float:
    """
    Calculates TF magnet loop magnetic energy density e_m = B0^2 / (2 * mu0) in MJ/m^3.
    """
    e_joules = (B0 ** 2) / (2.0 * mu0)
    return float(e_joules / 1.0e6)
