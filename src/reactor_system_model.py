"""
Core Tokamak 0-D Systems Power Balance, Magnet Stress, & MHD Stability Solver.
Manuscript ID: Fusion-Arch-001 (Paper VII) — v3.0.0 Self-Consistent 0-D Physics Upgrade

Key v3.0.0 physical reconciliations (expelling all imposed outputs and stored constants):
1. Self-consistent 0-D plasma power balance: computes D-T reactivity <sigma*v>(T) via
   Bosch & Hale (1992) (doi:10.1088/0029-5515/32/4/I07), integrates profile-averaged
   fusion power P_fus, thermal stored energy W_th, thermal toroidal beta_t, and
   Bremsstrahlung radiation P_brem, and closes Q = P_fus / P_aux via IPB98(y,2)
   confinement scaling (ITER Physics Basis 1999, doi:10.1088/0029-5515/39/12/302).
2. Reconciled primary operating point with published ARC (Sorbom et al. 2015, Table 1;
   Kuang et al. 2018): R0 = 3.30 m, a = 1.13 m, B0 = 9.20 T, Ip = 7.80 MA, kappa = 1.84,
   delta = 0.375, V = 141.0 m^3, B_peak = 23.00 T, n_e = 1.30e20 m^-3, T_avg = 14.0 keV,
   H98 = 1.80 -> P_fus ~ 527 MW, f_G = 0.669, beta_N = 2.60.
   Retains an explicit a = 1.10 m sensitivity mode via TokamakSystemModel.sensitivity_a110(),
   never conflating the two geometries.
3. Corrected blanket label from DCLL to FLiBe molten-salt immersion blanket (matching
   Sorbom et al. 2015). TBR is explicitly labeled as an assumed neutronics target
   (TBR_is_computed = False) requiring 3-D Monte Carlo verification (e.g., OpenMC).
4. Coupled structural Tsai-Wu reserve directly to the computed TF coil hoop stress and
   coupled recirculating power to computed P_aux via explicit wall-plug efficiency.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
import numpy as np

try:
    from .utils import (
        calculate_ip_scaling,
        calculate_q_cyl_from_ip,
        calculate_toroidal_q95,
        calculate_peak_coil_field,
        calculate_greenwald_fraction,
        calculate_troyon_beta_n,
        evaluate_tsai_wu_structural_reserve,
        calculate_rebco_magnetic_energy_density,
        calculate_profile_averaged_fusion_power,
        calculate_thermal_stored_energy_and_beta,
        calculate_bremsstrahlung_power,
        solve_ipb98y2_power_balance,
    )
except ImportError:
    from utils import (
        calculate_ip_scaling,
        calculate_q_cyl_from_ip,
        calculate_toroidal_q95,
        calculate_peak_coil_field,
        calculate_greenwald_fraction,
        calculate_troyon_beta_n,
        evaluate_tsai_wu_structural_reserve,
        calculate_rebco_magnetic_energy_density,
        calculate_profile_averaged_fusion_power,
        calculate_thermal_stored_energy_and_beta,
        calculate_bremsstrahlung_power,
        solve_ipb98y2_power_balance,
    )


class TokamakSystemModel:
    """
    Self-Consistent 0-D High-Field ARC-Class Tokamak Systems Model.

    Primary default design point: published ARC (Sorbom et al. 2015, Table 1; Kuang et al. 2018):
      R0 = 3.30 m, a = 1.13 m, B0 = 9.20 T (B_peak = 23.00 T), Ip = 7.80 MA,
      kappa = 1.84, delta = 0.375, V = 141.0 m^3, n_e = 1.30e20 m^-3, T_avg = 14.0 keV,
      H98 = 1.80, REBCO TF coils, FLiBe molten-salt immersion blanket.

    Use TokamakSystemModel.sensitivity_a110() for the explicit a = 1.10 m inboard-margin
    sensitivity mode (never conflated with published ARC a = 1.13 m).
    """

    def __init__(
        self,
        R0: float = 3.30,
        a: float = 1.13,
        B0: float = 9.20,
        kappa: float = 1.84,
        delta: float = 0.375,
        Ip_MA: float | None = 7.80,
        q_cyl: float | None = None,
        plasma_volume_m3: float | None = 141.0,
        radial_build_inboard_m: float = 0.85,
        n_e20: float = 1.30,
        T_avg_keV: float = 14.0,
        alpha_n: float = 0.385,
        alpha_T: float = 0.929,
        f_dt: float = 0.90,
        Z_eff: float = 1.20,
        H98: float = 1.80,
        blanket_type: str = "FLiBe molten-salt immersion blanket",
        TBR_assumed_target: float = 1.10,
        mode_label: str = "ARC_Sorbom_2015_published_geometry",
    ):
        self.R0 = float(R0)
        self.a = float(a)
        self.B0 = float(B0)
        self.kappa = float(kappa)
        self.delta = float(delta)
        self.radial_build_inboard_m = float(radial_build_inboard_m)
        self.n_e20 = float(n_e20)
        self.T_avg_keV = float(T_avg_keV)
        self.alpha_n = float(alpha_n)
        self.alpha_T = float(alpha_T)
        self.f_dt = float(f_dt)
        self.Z_eff = float(Z_eff)
        self.H98 = float(H98)
        self.blanket_type = blanket_type
        self.TBR_assumed_target = float(TBR_assumed_target)
        self.mode_label = mode_label

        # Plasma current and safety factor reconciliation (either Ip_MA or q_cyl specified)
        if q_cyl is not None:
            self.q_cyl = float(q_cyl)
            self.Ip = calculate_ip_scaling(self.R0, self.a, self.B0, self.kappa, self.q_cyl)
        elif Ip_MA is not None:
            self.Ip = float(Ip_MA)
            self.q_cyl = calculate_q_cyl_from_ip(self.R0, self.a, self.B0, self.kappa, self.Ip)
        else:
            raise ValueError("Specify either Ip_MA or q_cyl.")

        self.q95 = calculate_toroidal_q95(self.R0, self.a, self.q_cyl, self.kappa, self.delta)
        self.aspect_ratio = self.R0 / self.a

        # Shaped plasma volume: explicit Table-1 value (141 m^3 for ARC) or elliptical proxy
        if plasma_volume_m3 is not None:
            self.volume = float(plasma_volume_m3)
        else:
            self.volume = float(2.0 * (np.pi ** 2) * self.R0 * (self.a ** 2) * self.kappa)

        # Effective areal elongation kappa_a = V / (2 * pi^2 * R0 * a^2) used by IPB98(y,2)
        self.kappa_a = float(self.volume / (2.0 * (np.pi ** 2) * self.R0 * (self.a ** 2)))

    @classmethod
    def sensitivity_a110(cls) -> "TokamakSystemModel":
        """
        Explicit a = 1.10 m inboard-field margin sensitivity mode (retaining the legacy
        repository geometry a = 1.10 m, kappa = 1.85, q_cyl = 3.20 -> Ip = 11.66 MA,
        B_peak = 22.49 T) evaluated with the same self-consistent Bosch & Hale + IPB98(y,2)
        0-D solver and FLiBe immersion blanket. Never conflated with published ARC (a = 1.13 m).
        """
        return cls(
            R0=3.30,
            a=1.10,
            B0=9.20,
            kappa=1.85,
            delta=0.33,
            Ip_MA=None,
            q_cyl=3.20,
            plasma_volume_m3=None,
            radial_build_inboard_m=0.85,
            n_e20=1.80,
            T_avg_keV=10.0,
            alpha_n=0.385,
            alpha_T=0.929,
            f_dt=0.90,
            Z_eff=1.20,
            H98=1.00,
            blanket_type="FLiBe molten-salt immersion blanket",
            TBR_assumed_target=1.10,
            mode_label="sensitivity_a110_inboard_margin",
        )

    def solve_power_balance(
        self,
        f_rad_div: float = 0.75,
        M_blanket: float = 1.15,
        eta_th: float = 0.40,
        eta_rf: float = 0.50,
        P_bop_mw: float = 25.0,
    ) -> dict:
        """
        Executes the self-consistent 0-D plasma power balance, magnet/structural limits,
        MHD stability margins, and plant balance of power.

        Parameters
        ----------
        f_rad_div : float
            Assumed SOL/divertor radiative detachment fraction (default 0.75).
        M_blanket : float
            FLiBe blanket neutron energy multiplication factor (default 1.15).
        eta_th : float
            Thermal-to-electric conversion efficiency (default 0.40, Sorbom 2015 conservative pilot).
        eta_rf : float
            Auxiliary heating (LHCD/ICRF) wall-plug efficiency (default 0.50).
        P_bop_mw : float
            Cryogenic + balance-of-plant parasitic electrical load [MW] (default 25.0).
        """
        # 1. Profile-averaged D-T fusion power (Bosch & Hale 1992)
        fus = calculate_profile_averaged_fusion_power(
            V_m3=self.volume,
            n_e20_avg=self.n_e20,
            T_keV_avg=self.T_avg_keV,
            alpha_n=self.alpha_n,
            alpha_T=self.alpha_T,
            f_dt=self.f_dt,
        )
        P_fusion = fus["P_fusion_MW"]
        P_alpha = fus["P_alpha_MW"]
        P_neutron = fus["P_neutron_MW"]

        # 2. Self-consistent thermal stored energy & toroidal beta
        thermo = calculate_thermal_stored_energy_and_beta(
            V_m3=self.volume,
            B0_T=self.B0,
            n_e20_avg=self.n_e20,
            T_keV_avg=self.T_avg_keV,
            alpha_n=self.alpha_n,
            alpha_T=self.alpha_T,
            f_dt=self.f_dt,
        )
        W_th_mj = thermo["W_th_MJ"]
        beta_t_pct = thermo["beta_t_pct"]

        # 3. Profile-integrated core Bremsstrahlung radiation
        P_brem = calculate_bremsstrahlung_power(
            V_m3=self.volume,
            n_e20_avg=self.n_e20,
            T_keV_avg=self.T_avg_keV,
            alpha_n=self.alpha_n,
            alpha_T=self.alpha_T,
            Z_eff=self.Z_eff,
        )

        # 4. Self-consistent IPB98(y,2) energy confinement closure -> tau_E, P_loss, P_aux, Q
        pb = solve_ipb98y2_power_balance(
            W_th_MJ=W_th_mj,
            P_fusion_MW=P_fusion,
            P_alpha_MW=P_alpha,
            P_brem_MW=P_brem,
            Ip_MA=self.Ip,
            B0_T=self.B0,
            n_e20_avg=self.n_e20,
            R0_m=self.R0,
            a_m=self.a,
            kappa_a=self.kappa_a,
            H98=self.H98,
        )
        P_loss = pb["P_loss_MW"]
        P_aux_eff = max(pb["P_aux_MW"], 0.0)

        # 5. Divertor power exhaust screening (with explicit detachment fraction assumption)
        P_div = P_loss * (1.0 - f_rad_div)
        R_div = self.R0 * 0.85
        lambda_q = 0.0015
        f_exp = 5.0
        sin_alpha = np.sin(np.radians(1.5))
        A_wetted = 2.0 * np.pi * R_div * lambda_q * f_exp / sin_alpha
        q_div_peak = P_div / A_wetted
        q_dryout_limit = 22.50

        # 6. Plant thermal & electrical balance (FLiBe molten-salt immersion blanket)
        P_thermal = M_blanket * P_neutron + P_alpha + P_aux_eff
        P_elec_gross = P_thermal * eta_th
        P_recirc = (P_aux_eff / eta_rf) + P_bop_mw
        P_elec_net = P_elec_gross - P_recirc

        # 7. Magnetics, MHD operational bounds, and coupled structural reserve
        e_mag_mj_m3 = calculate_rebco_magnetic_energy_density(self.B0)
        coil = calculate_peak_coil_field(self.R0, self.a, self.B0, self.radial_build_inboard_m)
        greenwald = calculate_greenwald_fraction(self.n_e20, self.Ip, self.a)
        troyon = calculate_troyon_beta_n(beta_t_pct, self.a, self.B0, self.Ip)

        # Couple Tsai-Wu structural check directly to computed TF coil hoop stress
        sigma_1 = coil["coil_hoop_stress_MPa"]
        sigma_2 = 0.30 * sigma_1
        tau_12 = 0.15 * sigma_1
        tsai_wu = evaluate_tsai_wu_structural_reserve(sigma_1=sigma_1, sigma_2=sigma_2, tau_12=tau_12)

        return {
            "mode_label": self.mode_label,
            "blanket_type": self.blanket_type,
            "R0_m": self.R0,
            "a_m": self.a,
            "B0_T": self.B0,
            "kappa": self.kappa,
            "kappa_a": round(self.kappa_a, 4),
            "delta": self.delta,
            "q_cyl": round(self.q_cyl, 4),
            "q95_toroidal": round(self.q95, 3),
            "Ip_MA": round(self.Ip, 4),
            "plasma_volume_m3": round(self.volume, 2),
            "n_e20_avg": self.n_e20,
            "n0_20_axis": round(fus["n0_20"], 3),
            "T_avg_keV": self.T_avg_keV,
            "T0_axis_keV": round(fus["T0_keV"], 2),
            "f_dt": self.f_dt,
            "Z_eff": self.Z_eff,
            "H98_y2": self.H98,
            "W_th_MJ": round(W_th_mj, 2),
            "beta_t_pct": round(beta_t_pct, 4),
            "tau_E_s": round(pb["tau_E_s"], 4),
            "P_fusion_MW": round(P_fusion, 2),
            "P_alpha_MW": round(P_alpha, 2),
            "P_neutron_MW": round(P_neutron, 2),
            "P_brem_MW": round(P_brem, 2),
            "P_loss_MW": round(P_loss, 2),
            "P_aux_MW": round(pb["P_aux_MW"], 2),
            "Q_gain": round(pb["Q_gain"], 3) if np.isfinite(pb["Q_gain"]) else float("inf"),
            "ignited": pb["ignited"],
            "P_div_peak_MW_m2": round(float(q_div_peak), 2),
            "q_dryout_limit_MW_m2": q_dryout_limit,
            "f_rad_div_assumed": f_rad_div,
            "divertor_margin_ok": bool(q_div_peak <= q_dryout_limit),
            "TBR_assumed_target": self.TBR_assumed_target,
            "TBR_is_computed": False,
            "TBR_note": (
                "Assumed neutronics target (Sorbom et al. 2015 Table 1: TBR >= 1.1 for FLiBe "
                "molten-salt immersion blanket); NOT computed by this 0-D solver — requires "
                "3-D Monte Carlo transport verification (e.g., OpenMC)."
            ),
            "P_thermal_MW": round(P_thermal, 2),
            "thermal_efficiency": eta_th,
            "P_elec_gross_MW": round(P_elec_gross, 2),
            "P_recirc_MW": round(P_recirc, 2),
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
            "Tsai_Wu_FI": round(tsai_wu["failure_index"], 5),
            "Tsai_Wu_FOS": round(tsai_wu["factor_of_safety"], 4),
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


def build_design_point_csv_rows(res: dict) -> list[tuple[str, object, str, str]]:
    """Constructs canonical CSV rows directly from a solve_power_balance() output dict."""
    return [
        ("Major Radius R0", res["R0_m"], "m", "Core Magnetics"),
        ("Minor Radius a", res["a_m"], "m", "Core Magnetics"),
        ("Toroidal Field B0", res["B0_T"], "T", "Core Magnetics"),
        ("Peak Inboard TF Field B_peak", res["peak_coil_field_T"], "T", "HTS Magnets"),
        ("Plasma Current Ip", res["Ip_MA"], "MA", "Core Magnetics"),
        ("Elongation kappa", res["kappa"], "-", "Core Magnetics"),
        ("Areal Elongation kappa_a", res["kappa_a"], "-", "Core Magnetics"),
        ("Triangularity delta", res["delta"], "-", "Core Magnetics"),
        ("Cylindrical Safety Factor q_cyl", res["q_cyl"], "-", "Core Magnetics"),
        ("Toroidal Safety Factor q95", res["q95_toroidal"], "-", "Core Magnetics"),
        ("Plasma Volume V", res["plasma_volume_m3"], "m^3", "Core Magnetics"),
        ("REBCO Magnetic Energy Density", res["REBCO_energy_density_MJ_m3"], "MJ/m^3", "HTS Magnets"),
        ("TF Coil Hoop Stress Proxy", res["coil_hoop_stress_MPa"], "MPa", "HTS Magnets"),
        ("Volume-Avg Electron Density n_e", res["n_e20_avg"], "1e20 m^-3", "Plasma Physics"),
        ("Volume-Avg Temperature T_avg", res["T_avg_keV"], "keV", "Plasma Physics"),
        ("Thermal Stored Energy W_th", res["W_th_MJ"], "MJ", "Plasma Physics"),
        ("Thermal Toroidal Beta beta_T", res["beta_t_pct"], "%", "MHD Stability"),
        ("Greenwald Fraction f_G", res["greenwald_fraction"], "-", "MHD Stability"),
        ("Troyon Normalized Beta beta_N", res["troyon_beta_N"], "%.m.T/MA", "MHD Stability"),
        ("IPB98(y,2) Confinement Time tau_E", res["tau_E_s"], "s", "Confinement"),
        ("IPB98(y,2) H-Factor H98", res["H98_y2"], "-", "Confinement"),
        ("Fusion Power Output P_fus (Bosch-Hale)", res["P_fusion_MW"], "MW", "Power Balance"),
        ("Alpha Heating Power P_alpha", res["P_alpha_MW"], "MW", "Power Balance"),
        ("Bremsstrahlung Radiated Power P_brem", res["P_brem_MW"], "MW", "Power Balance"),
        ("Conducted Loss Power P_loss", res["P_loss_MW"], "MW", "Power Balance"),
        ("Required Auxiliary Power P_aux", res["P_aux_MW"], "MW", "Power Balance"),
        ("Computed Fusion Gain Q", res["Q_gain"], "-", "Power Balance"),
        ("Peak Divertor Heat Flux", res["P_div_peak_MW_m2"], "MW/m^2", "PFC Exhaust"),
        ("CPS Dryout Heat Flux Limit", res["q_dryout_limit_MW_m2"], "MW/m^2", "PFC Exhaust"),
        ("Total Thermal Power P_th", res["P_thermal_MW"], "MW", "Plant Balance"),
        ("Gross Electric Power P_gross", res["P_elec_gross_MW"], "MW", "Plant Balance"),
        ("Recirculating Electric Power P_recirc", res["P_recirc_MW"], "MW", "Plant Balance"),
        ("Net Electric Power P_net", res["P_elec_net_MW"], "MW", "Plant Balance"),
        ("Assumed Neutronics Target TBR (Uncomputed)", res["TBR_assumed_target"], "-", "FLiBe Blanket"),
        ("Tsai-Wu Failure Index FI", res["Tsai_Wu_FI"], "-", "Structural Yield"),
    ]


def write_verification_artifacts(repo_root: Path | None = None) -> dict:
    """
    Runs the primary published-ARC 0-D solver and writes both data/system_verification.json
    and data/reactor_design_point.csv directly from the solver output (zero drift).
    """
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parents[1]
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    res = TokamakSystemModel().solve_power_balance()

    json_path = data_dir / "system_verification.json"
    with json_path.open("w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")

    csv_path = data_dir / "reactor_design_point.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Parameter", "Value", "Unit", "Domain"])
        for row in build_design_point_csv_rows(res):
            writer.writerow(row)

    return res


def solve_reactor_power_balance() -> dict:
    model = TokamakSystemModel()
    return model.solve_power_balance()


if __name__ == "__main__":
    res = solve_reactor_power_balance()
    print("Tokamak Reactor Design System Verification Summary (v3.0.0 Self-Consistent 0-D):")
    print(json.dumps(res, indent=2))
