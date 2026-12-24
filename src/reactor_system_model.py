"""
Core Tokamak System Power Balance, Magnet Stress, & MHD Stability Solver.
Manuscript ID: Fusion-Arch-001 (Paper VII)

Resolves two peer-reviewed physics inconsistencies:
1. Reconciles cylindrical q_cyl = 3.20 vs toroidal q95 = 4.38 (for legacy B0=12.2 T, Ip=15.46 MA).
2. Resolves the ARC (R0=3.3 m, Sorbom et al. 2015) / SPARC (B0=12.2 T, Creely et al. 2020)
   hybridization that exceeded the ~23 T REBCO peak coil field limit (29.8 T inboard).
   Default design point is now a self-consistent ARC-class point:
     R0 = 3.30 m, a = 1.10 m, B0 = 9.20 T, kappa = 1.85, q_cyl = 3.20 (q95 = 4.38),
     Ip = 11.66 MA, B_peak = 22.49 T <= 23.0 T, f_G <= 0.85, beta_N <= 2.8.
"""

import numpy as np

try:
    from .utils import (
        calculate_ip_scaling,
        calculate_toroidal_q95,
        calculate_peak_coil_field,
        calculate_greenwald_fraction,
        calculate_troyon_beta_n,
        evaluate_tsai_wu_structural_reserve,
        calculate_rebco_magnetic_energy_density,
    )
except ImportError:
    from utils import (
        calculate_ip_scaling,
        calculate_toroidal_q95,
        calculate_peak_coil_field,
        calculate_greenwald_fraction,
        calculate_troyon_beta_n,
        evaluate_tsai_wu_structural_reserve,
        calculate_rebco_magnetic_energy_density,
    )


class TokamakSystemModel:
    """
    Self-Consistent Compact High-Field ARC-Class Tokamak Fusion Reactor Model.
    Default Design Point: R0 = 3.30 m, a = 1.10 m, B0 = 9.20 T (B_peak = 22.49 T <= 23 T),
    q_cyl = 3.20, q95 = 4.38, Ip = 11.66 MA, REBCO TF Coils, DCLL Blanket.
    """

    def __init__(
        self,
        R0: float = 3.30,
        a: float = 1.10,
        B0: float = 9.20,
        kappa: float = 1.85,
        q_cyl: float = 3.20,
        delta: float = 0.33,
        radial_build_inboard_m: float = 0.85,
        n_e20: float = 1.80,
        beta_t_pct: float = 2.40,
    ):
        self.R0 = R0
        self.a = a
        self.B0 = B0
        self.kappa = kappa
        self.q_cyl = q_cyl
        self.delta = delta
        self.radial_build_inboard_m = radial_build_inboard_m
        self.n_e20 = n_e20
        self.beta_t_pct = beta_t_pct

        # Reconciled MHD safety factor & plasma current
        self.q95 = calculate_toroidal_q95(self.R0, self.a, self.q_cyl, self.kappa, self.delta)
        self.Ip = calculate_ip_scaling(self.R0, self.a, self.B0, self.kappa, self.q_cyl)
        self.aspect_ratio = self.R0 / self.a
        self.volume = 2.0 * (np.pi ** 2) * self.R0 * (self.a ** 2) * self.kappa

    def solve_power_balance(self, P_aux_mw: float = 50.0, Q_target: float = 11.0) -> dict:
        P_fusion = P_aux_mw * Q_target
        P_alpha = P_fusion / 5.0
        P_neutron = P_fusion * 0.8

        P_loss = P_alpha + P_aux_mw
        f_rad = 0.75
        P_div = P_loss * (1.0 - f_rad)

        R_div = self.R0 * 0.85
        lambda_q = 0.0015
        f_exp = 5.0
        sin_alpha = np.sin(np.radians(1.5))
        A_wetted = 2.0 * np.pi * R_div * lambda_q * f_exp / sin_alpha

        q_div_peak = P_div / A_wetted
        q_dryout_limit = 22.50

        TBR = 1.18
        P_thermal = P_fusion * 1.15 + P_aux_mw
        eta_th = 0.45
        P_elec_gross = P_thermal * eta_th
        P_recirc = 85.0
        P_elec_net = P_elec_gross - P_recirc

        e_mag_mj_m3 = calculate_rebco_magnetic_energy_density(self.B0)
        coil = calculate_peak_coil_field(self.R0, self.a, self.B0, self.radial_build_inboard_m)
        greenwald = calculate_greenwald_fraction(self.n_e20, self.Ip, self.a)
        troyon = calculate_troyon_beta_n(self.beta_t_pct, self.a, self.B0, self.Ip)
        tsai_wu = evaluate_tsai_wu_structural_reserve(sigma_1=450.0, sigma_2=380.0, tau_12=120.0)

        return {
            "R0_m": self.R0,
            "a_m": self.a,
            "B0_T": self.B0,
            "q_cyl": self.q_cyl,
            "q95_toroidal": round(self.q95, 3),
            "Ip_MA": round(self.Ip, 4),
            "plasma_volume_m3": round(self.volume, 2),
            "P_fusion_MW": round(P_fusion, 2),
            "P_alpha_MW": round(P_alpha, 2),
            "P_neutron_MW": round(P_neutron, 2),
            "Q_gain": Q_target,
            "P_div_peak_MW_m2": round(q_div_peak, 2),
            "q_dryout_limit_MW_m2": q_dryout_limit,
            "divertor_margin_ok": bool(q_div_peak <= q_dryout_limit),
            "TBR": TBR,
            "P_elec_gross_MW": round(P_elec_gross, 2),
            "P_elec_net_MW": round(P_elec_net, 2),
            "REBCO_energy_density_MJ_m3": round(e_mag_mj_m3, 2),
            "peak_coil_field_T": coil["B_peak_T"],
            "peak_coil_field_within_23T_limit": coil["B_peak_within_limit"],
            "coil_hoop_stress_MPa": coil["coil_hoop_stress_MPa"],
            "coil_stress_within_limit": coil["coil_stress_within_limit"],
            "greenwald_fraction": greenwald["greenwald_fraction"],
            "greenwald_within_limit": greenwald["greenwald_ok"],
            "troyon_beta_N": troyon["beta_N"],
            "troyon_within_limit": troyon["troyon_ok"],
            "Tsai_Wu_FI": tsai_wu["failure_index"],
            "Tsai_Wu_FOS": tsai_wu["factor_of_safety"],
            "structural_integrity_ok": tsai_wu["is_safe"],
            "all_engineering_limits_ok": bool(
                coil["B_peak_within_limit"]
                and coil["coil_stress_within_limit"]
                and greenwald["greenwald_ok"]
                and troyon["troyon_ok"]
                and tsai_wu["is_safe"]
                and q_div_peak <= q_dryout_limit
            ),
        }


def solve_reactor_power_balance():
    model = TokamakSystemModel()
    return model.solve_power_balance()


if __name__ == "__main__":
    import json
    res = solve_reactor_power_balance()
    print("Tokamak Reactor Design System Verification Summary:")
    print(json.dumps(res, indent=2))
