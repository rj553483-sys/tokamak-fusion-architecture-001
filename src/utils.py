"""
Utility Functions for Tokamak 0-D Systems Scaling, D-T Reactivity, Confinement,
Magnet Limits, Operational Stability, and Structural Mechanics.
Manuscript ID: Fusion-Arch-001 (Paper VII)

References:
- Bosch & Hale (1992), Improved formulas for fusion cross-sections and thermal
  reactivities, Nucl. Fusion 32, 611-631, doi:10.1088/0029-5515/32/4/I07.
- ITER Physics Expert Group (1999), Chapter 2: Plasma confinement and transport
  (IPB98(y,2)), Nucl. Fusion 39, 2175-2249, doi:10.1088/0029-5515/39/12/302.
- Sorbom et al. (2015), ARC: A compact, high-field, fusion nuclear science facility and
  demonstration power plant with demountable magnets, Fusion Eng. Des. 100, 378-405,
  doi:10.1016/j.fusengdes.2015.07.008.
- Kuang et al. (2018), Conceptual design study for heat exhaust management in the ARC
  fusion pilot plant, Fusion Eng. Des. 137, 221-242, doi:10.1016/j.fusengdes.2018.09.007.
- Creely et al. (2020), Overview of the SPARC tokamak, J. Plasma Phys. 86, 865860502,
  doi:10.1017/S0022377820001257.
- Greenwald (2002), Density limits in toroidal plasmas, Plasma Phys. Control. Fusion 44, R27,
  doi:10.1088/0741-3335/44/8/201.
- Troyon et al. (1984), MHD-limits to plasma confinement, Plasma Phys. Control. Fusion 26, 209,
  doi:10.1088/0741-3335/26/1A/319.
"""

import numpy as np

# Exact SI constants (matching data/shared_physical_constants.json v2.1.0)
MU0_SI = 4.0 * np.pi * 1e-7
ELEMENTARY_CHARGE_C = 1.602176634e-19
E_FUS_DT_MEV = 17.58
E_ALPHA_MEV = 3.52
E_NEUTRON_MEV = 14.06
E_FUS_DT_J = E_FUS_DT_MEV * 1.0e6 * ELEMENTARY_CHARGE_C
KEV_TO_J = 1.0e3 * ELEMENTARY_CHARGE_C

# Bremsstrahlung radiation coefficient [MW m^-3 (10^20 m^-3)^-2 keV^-1/2] (Wesson, Tokamaks)
C_BREM_MW = 5.35e-3


def bosch_hale_dt_reactivity(T_keV):
    """
    Computes Maxwellian-averaged D(t,n)alpha fusion reactivity <sigma*v>(T) in m^3/s
    using the Bosch & Hale (1992) Table IV parameterization (valid 0.2 <= T <= 100 keV).

    Reference:
        H.-S. Bosch and G. M. Hale, Nucl. Fusion 32, 611 (1992),
        doi:10.1088/0029-5515/32/4/I07.
    """
    BG = 34.3827       # Gamow constant [keV^(1/2)]
    mrc2 = 1124656.0   # Reduced mass energy [keV]
    C1 = 1.17302e-9    # [cm^3 / s]
    C2 = 1.51361e-2
    C3 = 7.51886e-2
    C4 = 4.60643e-3
    C5 = 1.35000e-2
    C6 = -1.06750e-4
    C7 = 1.36600e-5

    is_scalar = np.ndim(T_keV) == 0
    T = np.asarray(T_keV, dtype=float)
    T_safe = np.clip(T, 0.2, 100.0)
    num = T_safe * (C2 + T_safe * (C4 + T_safe * C6))
    den = 1.0 + T_safe * (C3 + T_safe * (C5 + T_safe * C7))
    theta = T_safe / (1.0 - num / den)
    xi = (BG ** 2 / (4.0 * theta)) ** (1.0 / 3.0)
    sv_cm3_s = C1 * theta * np.sqrt(xi / (mrc2 * (T_safe ** 3))) * np.exp(-3.0 * xi)
    sv_m3_s = np.where(T < 0.2, 0.0, sv_cm3_s * 1.0e-6)
    return float(sv_m3_s) if is_scalar else sv_m3_s


def calculate_profile_averaged_fusion_power(
    V_m3: float,
    n_e20_avg: float,
    T_keV_avg: float,
    alpha_n: float = 0.385,
    alpha_T: float = 0.929,
    f_dt: float = 0.90,
    n_quad: int = 64,
) -> dict:
    """
    Integrates 50:50 D-T fusion power over parabolic density and temperature profiles:
        n_e(rho) = n0 * (1 - rho^2)^alpha_n,   n0 = n_e20_avg * (1 + alpha_n)
        T(rho)   = T0 * (1 - rho^2)^alpha_T,   T0 = T_keV_avg * (1 + alpha_T)
    using Gauss-Legendre quadrature over normalized minor radius rho in [0, 1]
    with dV / V = 2 * rho * drho and Bosch & Hale (1992) <sigma*v>(T).

    Parameters
    ----------
    f_dt : float
        D-T fuel ion fraction n_DT / n_e (default 0.90 -> 5% He2+ ash, quasineutral).
    """
    x, w = np.polynomial.legendre.leggauss(n_quad)
    rho = 0.5 * (x + 1.0)
    w_rho = 0.5 * w

    n0_20 = n_e20_avg * (1.0 + alpha_n)
    T0_keV = T_keV_avg * (1.0 + alpha_T)

    n_prof_m3 = (n0_20 * 1.0e20) * ((1.0 - rho ** 2) ** alpha_n)
    T_prof_keV = T0_keV * ((1.0 - rho ** 2) ** alpha_T)
    sv_prof = bosch_hale_dt_reactivity(T_prof_keV)

    # 50:50 D-T: n_D * n_T = (1/4) * (f_dt * n_e)^2
    rate_density_avg = float(np.sum(w_rho * 0.25 * ((f_dt * n_prof_m3) ** 2) * sv_prof * 2.0 * rho))
    P_fusion_mw = E_FUS_DT_J * V_m3 * rate_density_avg / 1.0e6
    P_alpha_mw = P_fusion_mw * (E_ALPHA_MEV / E_FUS_DT_MEV)
    P_neutron_mw = P_fusion_mw * (E_NEUTRON_MEV / E_FUS_DT_MEV)

    return {
        "P_fusion_MW": float(P_fusion_mw),
        "P_alpha_MW": float(P_alpha_mw),
        "P_neutron_MW": float(P_neutron_mw),
        "n0_20": float(n0_20),
        "T0_keV": float(T0_keV),
        "f_dt": float(f_dt),
    }


def calculate_thermal_stored_energy_and_beta(
    V_m3: float,
    B0_T: float,
    n_e20_avg: float,
    T_keV_avg: float,
    alpha_n: float = 0.385,
    alpha_T: float = 0.929,
    f_dt: float = 0.90,
) -> dict:
    """
    Computes profile-integrated thermal stored energy W_th [MJ] and self-consistent
    thermal toroidal beta beta_t_th [%] assuming T_i = T_e = T and quasineutrality
    with He2+ ash: n_He / n_e = (1 - f_dt) / 2 -> f_i = n_i / n_e = (1 + f_dt) / 2.
    """
    n0_m3 = n_e20_avg * (1.0 + alpha_n) * 1.0e20
    T0_J = T_keV_avg * (1.0 + alpha_T) * KEV_TO_J
    f_i = 0.5 * (1.0 + f_dt)

    # Integral of (1 - rho^2)^(alpha_n + alpha_T) * 2*rho drho on [0,1] = 1 / (1 + alpha_n + alpha_T)
    p_avg_pa = (1.0 + f_i) * n0_m3 * T0_J / (1.0 + alpha_n + alpha_T)
    W_th_mj = 1.5 * p_avg_pa * V_m3 / 1.0e6
    beta_t_pct = 100.0 * (2.0 * MU0_SI * p_avg_pa) / (B0_T ** 2)

    return {
        "W_th_MJ": float(W_th_mj),
        "p_avg_MPa": float(p_avg_pa / 1.0e6),
        "beta_t_pct": float(beta_t_pct),
        "f_i": float(f_i),
    }


def calculate_bremsstrahlung_power(
    V_m3: float,
    n_e20_avg: float,
    T_keV_avg: float,
    alpha_n: float = 0.385,
    alpha_T: float = 0.929,
    Z_eff: float = 1.20,
    n_quad: int = 64,
) -> float:
    """
    Computes profile-integrated core Bremsstrahlung radiated power P_brem [MW].
    """
    x, w = np.polynomial.legendre.leggauss(n_quad)
    rho = 0.5 * (x + 1.0)
    w_rho = 0.5 * w

    n0_20 = n_e20_avg * (1.0 + alpha_n)
    T0_keV = T_keV_avg * (1.0 + alpha_T)

    n_prof_20 = n0_20 * ((1.0 - rho ** 2) ** alpha_n)
    T_prof_keV = T0_keV * ((1.0 - rho ** 2) ** alpha_T)

    brem_avg = float(np.sum(w_rho * (n_prof_20 ** 2) * np.sqrt(np.maximum(T_prof_keV, 0.0)) * 2.0 * rho))
    return float(C_BREM_MW * Z_eff * V_m3 * brem_avg)


def calculate_ipb98y2_confinement(
    Ip_MA: float,
    B0_T: float,
    n_e20_avg: float,
    R0_m: float,
    a_m: float,
    kappa_a: float,
    P_loss_MW: float,
    H98: float = 1.0,
    M_amu: float = 2.5,
) -> float:
    """
    Computes IPB98(y,2) H-mode thermal energy confinement time tau_E [s]:
        tau_E = 0.0562 * H98 * Ip^0.93 * B0^0.15 * P_loss^(-0.69)
                * n_19^0.41 * M^0.19 * R0^1.97 * eps^0.58 * kappa_a^0.78
    where kappa_a = V / (2 * pi^2 * R0 * a^2) is the areal elongation.

    Reference:
        ITER Physics Expert Group (1999), Nucl. Fusion 39, 2175, Eq. (20),
        doi:10.1088/0029-5515/39/12/302.
    """
    if P_loss_MW <= 0.0:
        raise ValueError("P_loss_MW must be strictly positive for IPB98(y,2).")
    eps = a_m / R0_m
    n_19 = n_e20_avg * 10.0
    tau_e = (
        0.0562
        * H98
        * (Ip_MA ** 0.93)
        * (B0_T ** 0.15)
        * (P_loss_MW ** -0.69)
        * (n_19 ** 0.41)
        * (M_amu ** 0.19)
        * (R0_m ** 1.97)
        * (eps ** 0.58)
        * (kappa_a ** 0.78)
    )
    return float(tau_e)


def solve_ipb98y2_power_balance(
    W_th_MJ: float,
    P_fusion_MW: float,
    P_alpha_MW: float,
    P_brem_MW: float,
    Ip_MA: float,
    B0_T: float,
    n_e20_avg: float,
    R0_m: float,
    a_m: float,
    kappa_a: float,
    H98: float = 1.80,
    M_amu: float = 2.5,
) -> dict:
    """
    Solves the steady-state 0-D thermal power balance coupled to IPB98(y,2):
        P_loss = W_th / tau_E(P_loss) = P_alpha + P_aux - P_brem

    Since tau_E = tau_0 * P_loss^(-0.69), the exact closed-form solution is:
        P_loss = (W_th / tau_0)^(1 / 0.31)
        P_aux  = P_loss + P_brem - P_alpha
        Q      = P_fusion / P_aux   (inf if P_aux <= 0, i.e., ignited)
    """
    tau_0 = calculate_ipb98y2_confinement(
        Ip_MA=Ip_MA,
        B0_T=B0_T,
        n_e20_avg=n_e20_avg,
        R0_m=R0_m,
        a_m=a_m,
        kappa_a=kappa_a,
        P_loss_MW=1.0,
        H98=H98,
        M_amu=M_amu,
    )
    P_loss_mw = (W_th_MJ / tau_0) ** (1.0 / 0.31)
    tau_e_s = tau_0 * (P_loss_mw ** -0.69)
    P_aux_mw = P_loss_mw + P_brem_MW - P_alpha_MW
    ignited = bool(P_aux_mw <= 0.0)
    Q_gain = float("inf") if ignited else float(P_fusion_MW / P_aux_mw)

    return {
        "tau_E_s": float(tau_e_s),
        "H98_y2": float(H98),
        "P_loss_MW": float(P_loss_mw),
        "P_brem_MW": float(P_brem_MW),
        "P_aux_MW": float(P_aux_mw),
        "Q_gain": Q_gain,
        "ignited": ignited,
    }


def calculate_ip_scaling(R0: float, a: float, B0: float, kappa: float, q_cyl: float) -> float:
    """
    Calculates plasma current Ip (MA) from the cylindrical safety factor q_cyl:
        Ip = (5 * a^2 * B0 / (R0 * q_cyl)) * ((1 + kappa^2) / 2)
    """
    return float((5.0 * (a ** 2) * B0 / (R0 * q_cyl)) * ((1.0 + kappa ** 2) / 2.0))


def calculate_q_cyl_from_ip(R0: float, a: float, B0: float, kappa: float, Ip_MA: float) -> float:
    """
    Inverse of calculate_ip_scaling: computes cylindrical safety factor q_cyl from Ip (MA).
    """
    return float((5.0 * (a ** 2) * B0 / (R0 * Ip_MA)) * ((1.0 + kappa ** 2) / 2.0))


def calculate_toroidal_q95(R0: float, a: float, q_cyl: float, kappa: float = 1.85, delta: float = 0.33) -> float:
    """
    Converts cylindrical safety factor q_cyl to toroidal 95%-flux safety factor q95
    using the ITER Physics Basis / Uckan (1990) toroidal shaping factor:
        q95 = q_cyl * ((1.17 - 0.65 * eps) / (1 - eps^2)^2)
                    * ((1 + kappa^2 * (1 + 2*delta^2 - 1.2*delta^3)) / (1 + kappa^2))
    where eps = a / R0.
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
    r_inboard = R0 - a - radial_build_inboard_m
    if r_inboard <= 0.0:
        raise ValueError("Inboard radial build exceeds R0 - a.")
    b_peak = B0 * (R0 / r_inboard)
    # Magnetic pressure B_peak^2 / (2*mu0) in MPa and thin-shell hoop stress proxy (t_case = 0.45 m)
    p_mag_mpa = (b_peak ** 2) / (2.0 * MU0_SI) / 1.0e6
    sigma_hoop_mpa = p_mag_mpa * (r_inboard / 0.45)
    b_peak_limit_t = 23.0
    stress_limit_mpa = 800.0  # Inconel 718 / Nitronic-50 cryogenic case allowable
    return {
        "R_inboard_m": round(float(r_inboard), 4),
        "B_peak_T": round(float(b_peak), 3),
        "B_peak_limit_T": b_peak_limit_t,
        "B_peak_within_limit": bool(b_peak <= b_peak_limit_t + 1e-9),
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
