# Tokamak Fusion Architecture 001 (`Fusion-Arch-001`)

<!-- SCOPE-BOX-START -->
> **Scope & Limitations (v3.0.1 — 0-D Systems-Code Screening):**
> - **Claim tested:** Whether an ARC-class compact tokamak ($R_0 = 3.30\text{ m}$, $a = 1.13\text{ m}$, $B_0 = 9.20\text{ T}$, $R_{\mathrm{inb}} = 1.32\text{ m}$) closes 0-D Bosch–Hale power balance, IPB98(y,2) confinement, and inboard REBCO field/hoop-stress bounds.
> - **Not proven:** 3-D Monte Carlo neutronics/TBR (TBR $\ge 1.1$ is an assumed Sorbom et al. target), 2-D/3-D MHD equilibrium or transport, or full balance-of-plant engineering.
> - **What would falsify it:** 1.5-D transport or 3-D OpenMC neutronics showing that $H_{98} = 1.8$ or TBR $\ge 1.1$ cannot be sustained within the 0.85 m inboard radial build.
<!-- SCOPE-BOX-END -->

![Version](https://img.shields.io/badge/version-3.0.0-0F4C81)
![Tests](https://img.shields.io/badge/pytest-19%2F19%20passing-16A34A)
![Status](https://img.shields.io/badge/verification-Self--Consistent%200D%20ARC-0072B2)
![License](https://img.shields.io/badge/license-MIT-4B5563)
[![CI](https://github.com/rj553483-sys/tokamak-fusion-architecture-001/actions/workflows/python-test.yml/badge.svg)](https://github.com/rj553483-sys/tokamak-fusion-architecture-001/actions/workflows/python-test.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25610739.svg)](https://doi.org/10.5281/zenodo.25610739) | Concept DOI: [`10.5281/zenodo.25610739`](https://doi.org/10.5281/zenodo.25610739)

> **Paper VII:** *"System Architecture and Multi-Physics Design of a Compact High-Field ARC-Class Tokamak Fusion Reactor"*  
> **Author:** Jacob J. Rasmussen — Independent Researcher, Wisconsin, USA (ORCID: `0009-0009-7084-6523`)  
> **Target Journal:** *Fusion Engineering and Design* (Elsevier)

> [!NOTE]
> **Scope & Status:** Tier 2 — Self-Consistent 0-D Tokamak Systems Code (ARC-class design point). **Validity boundary:** 0-D profile-averaged Bosch & Hale (1992) D–T reactivity, IPB98(y,2) thermal confinement closure, $1/R$ magnetics, Greenwald/Troyon MHD limits, and plant power balance. It is **not** a 2-D/3-D Grad–Shafranov equilibrium, gyrokinetic transport, 3-D Monte Carlo neutronics (OpenMC), or structural FEM analysis.
> **Licensing:** source code, tests and build scripts are released under the **MIT License** (`LICENSE`); manuscript prose, tables and figures are licensed under **CC BY 4.0** unless stated otherwise.
> **Shared constants:** solver parameters are checked against `data/shared_physical_constants.json` (schema v2.1.0, canonical SHA-256 `2e3ad1a09da9…`) by `src/constants_loader.py` and `tests/test_shared_constants.py`. The primary default matches published ARC (`a = 1.13 m`, Sorbom et al. 2015 Table 1), while `TokamakSystemModel.sensitivity_a110()` preserves the `a = 1.10 m` inboard-field margin sensitivity study without conflating the two geometries.

---

## Executive Summary & v3.0.1 First-Principles Physics Reconciliations

Version **3.0.0** expels all imposed performance outputs (`P_fus = 550 MW`, `Q = 11`, `TBR = 1.18`), hard-coded structural stresses, stale legacy CSV rows, and blanket mislabeling, replacing them with a **self-consistent 0-D plasma physics solver**:

1. **Self-Consistent Bosch & Hale (1992) + IPB98(y,2) Power Balance:** Computes Maxwellian-averaged $\langle \sigma v \rangle_{\mathrm{DT}}(T)$ via the Bosch & Hale (1992) Table IV parameterization (`10.1088/0029-5515/32/4/I07`), integrates profile-averaged fusion power $P_{\mathrm{fus}}$, thermal stored energy $W_{\mathrm{th}}$, thermal toroidal beta $\beta_{T,\mathrm{th}}$, and Bremsstrahlung radiation $P_{\mathrm{brem}}$ over parabolic profiles ($n(\rho), T(\rho)$) via 64-point Gauss–Legendre quadrature, and solves $P_{\mathrm{loss}} = W_{\mathrm{th}}/\tau_E(P_{\mathrm{loss}})$ via IPB98(y,2) (`10.1088/0029-5515/39/12/302`) using strict areal elongation $\kappa_a = V/(2\pi^2 R_0 a^2)$ to compute $P_{\mathrm{aux}}$ and $Q = P_{\mathrm{fus}}/P_{\mathrm{aux}}$.
2. **Published ARC (Sorbom et al. 2015, Table 1) Operating Point:** Reconciles the primary default to $R_0 = 3.30\text{ m}$, $a = 1.13\text{ m}$, $B_0 = 9.20\text{ T}$, $I_p = 7.80\text{ MA}$, $\kappa = 1.84$, $\delta = 0.375$ (Kuang et al. 2018), $V = 141.0\text{ m}^3$, $B_{\mathrm{peak}} = 23.00\text{ T}$, $\langle n_e \rangle = 1.30 \times 10^{20}\text{ m}^{-3}$, $\langle T \rangle = 14.0\text{ keV}$, $H_{98} = 1.80$ — reproducing $P_{\mathrm{fus}} = 527.27\text{ MW}$ (+0.4% vs. 525 MW), $f_G = 0.669$ (-0.2% vs. 0.67), $\beta_N = 2.598$ (+0.3% vs. 2.59), and $q_{95} = 7.11$ (-1.3% vs. 7.2). Retains an explicit `a = 1.10 m` sensitivity mode via `TokamakSystemModel.sensitivity_a110()`.
3. **FLiBe Blanket & Honest Uncomputed TBR:** Corrects the blanket label from `DCLL` to **FLiBe molten-salt immersion blanket** (matching Sorbom et al. 2015) and flags `TBR_assumed_target = 1.10` with `TBR_is_computed = False`, noting that tritium breeding requires 3-D Monte Carlo transport verification (e.g., OpenMC).
4. **Zero-Drift Data Artifacts:** Regenerates `data/reactor_design_point.csv` and `data/system_verification.json` directly from the solver and enforces exact agreement in `tests/test_tokamak.py`.

---

## Governing Equations

$$P_{\mathrm{fus}} = E_{\mathrm{fus}} V \int_0^1 \frac{1}{4}\left(f_{\mathrm{DT}} n_e(\rho)\right)^2 \langle \sigma v \rangle_{\mathrm{BH}}\!\left(T(\rho)\right) 2\rho\,d\rho, \qquad \beta_{T,\mathrm{th}} = \frac{2\mu_0 \langle p_{\mathrm{th}} \rangle}{B_0^2}$$

$$\tau_{E,98y2} = 0.0562\, H_{98}\, I_p^{0.93} B_0^{0.15} P_{\mathrm{loss}}^{-0.69} n_{e,19}^{0.41} M^{0.19} R_0^{1.97} \varepsilon^{0.58} \kappa_a^{0.78}, \qquad P_{\mathrm{loss}} = \left(\frac{W_{\mathrm{th}}}{\tau_{E,0}}\right)^{1/0.31}$$

$$P_{\mathrm{aux}} = P_{\mathrm{loss}} + P_{\mathrm{brem}} - P_\alpha, \qquad Q = \frac{P_{\mathrm{fus}}}{P_{\mathrm{aux}}}, \qquad P_{\mathrm{recirc}} = \frac{P_{\mathrm{aux}}}{\eta_{\mathrm{RF}}} + P_{\mathrm{BOP}}$$

$$I_p = \frac{5 a^2 B_0}{R_0 q_{\mathrm{cyl}}}\left(\frac{1 + \kappa^2}{2}\right), \qquad q_{95} = q_{\mathrm{cyl}} \frac{1.17 - 0.65\varepsilon}{(1-\varepsilon^2)^2}\frac{1 + \kappa^2(1 + 2\delta^2 - 1.2\delta^3)}{1+\kappa^2}$$

---

## Verified v3.0.1 Design Point (`data/system_verification.json` & `data/reactor_design_point.csv`)

| Parameter | Symbol | v3.0.1 Computed Value | Published ARC (Sorbom 2015 Table 1) | Status |
| :--- | :---: | :---: | :---: | :---: |
| Major / Minor Radius | $R_0 / a$ | `3.30 m` / `1.13 m` | `3.3 m` / `1.13 m` | MATCH |
| On-Axis / Peak Inboard Field | $B_0 / B_{\mathrm{peak}}$ | `9.20 T` / `23.000 T` | `9.2 T` / `23 T` ($\le 23\text{ T}$) | PASS |
| TF Cryogenic Case Hoop Stress | $\sigma_{\mathrm{hoop}}$ | `617.42 MPa` | $\le 800.0\text{ MPa}$ (Inconel 718) | PASS |
| Plasma Current / Safety Factor | $I_p / q_{95}$ | `7.800 MA` / `7.108` | `7.8 MA` / `7.2` ($q_{\mathrm{cyl}} = 5.004$) | PASS |
| Greenwald Density Fraction | $f_G$ | `0.6686` | `0.67` ($\le 0.85$, Greenwald 2002) | PASS |
| Thermal Beta / Troyon $\beta_N$ | $\beta_T / \beta_N$ | `1.949%` / `2.598` | `1.9%` / `2.59` ($\le 2.80$, Troyon 1984) | PASS |
| Fusion Power (Bosch–Hale 1992) | $P_{\mathrm{fus}}$ | `527.27 MW` | `525 MW` (+0.4%) | PASS |
| Confinement Time / Aux / Gain | $\tau_E / P_{\mathrm{aux}} / Q$ | `0.763 s` / `83.34 MW` / `6.327` | `0.64 s` / `38.6 MW` / `13.6`* | COMPUTED |
| Peak Divertor Heat Flux | $q_{\mathrm{div,peak}}$ | `9.01 MW/m²` | $\le 22.50\text{ MW/m}^2$ ($f_{\mathrm{rad,div}}=75\%$) | PASS |
| Coupled Tsai-Wu Structural Index | $\mathrm{FI} / \mathrm{FOS}$ | `0.58236` / `1.31` | $\mathrm{FI} \le 1.00$ | PASS |
| Net Electric Power ($\eta_{\mathrm{th}}=0.40$) | $P_{\mathrm{net}}$ | `77.87 MW` | `190 MW` (at $P_{\mathrm{aux}}=38.6\text{ MW}$) | COMPUTED |
| Blanket / Assumed Target TBR | FLiBe / $\mathrm{TBR}$ | `FLiBe` / `1.10` (**uncomputed**) | `FLiBe` / $\ge 1.1$ (requires OpenMC) | LABELED |

*Honest 0-D vs. 1-D transport note:* Using strict IPB98(y,2) areal elongation $\kappa_a = V/(2\pi^2 R_0 a^2) = 1.695$ at $H_{98} = 1.80$ yields $P_{\mathrm{loss}} = 182.1\text{ MW}$, $P_{\mathrm{aux}} = 83.3\text{ MW}$, and $Q = 6.33$ (rather than Sorbom et al.'s $Q_p \approx 13.6$ at $P_{\mathrm{aux}} = 38.6\text{ MW}$, which reflects 1-D transport profiles and higher effective shaping). The solver reports the exact 0-D IPB98(y,2) closure without tuning $H_{98}$ or $\kappa_a$.

---

## Publication-Grade Figures

| Figure 1: Safety Factor & Current Scaling | Figure 2: Inboard $1/R$ Field & Stress |
| :---: | :---: |
| ![Figure 1](figures/figure1_vector.svg) | ![Figure 2](figures/figure2_vector.svg) |

| Figure 3: Greenwald–Troyon & Divertor Margin | Figure 4: Self-Consistent Power Flow & Margin Audit |
| :---: | :---: |
| ![Figure 3](figures/figure3_vector.svg) | ![Figure 4](figures/figure4_vector.svg) |

---

## Reproduction & Verification

```bash
pip install -r requirements.txt
pip install -e . --no-deps           # editable install of the src/ package (pyproject.toml)
python -m src.constants_loader        # shared-constants schema (v2.1.0) + solver consistency report
python -m pytest -v                   # 19/19 physics, Bosch-Hale, IPB98(y,2), CSV-drift & peer tests
python src/reactor_system_model.py    # Print verified v3.0.1 self-consistent design point JSON
python scripts/generate_figures.py    # Regenerate deterministic vector SVG + 300-DPI PNG figures
python scripts/build_docs.py          # Rebuild journal-grade PDF deliverables
```

## Artifact Inventory

- **Solvers & Tests:** `src/reactor_system_model.py`, `src/utils.py`, `src/constants_loader.py`, `tests/test_tokamak.py`, `tests/test_shared_constants.py`, `tests/test_peer_benchmarks.py`
- **Data:** `data/system_verification.json`, `data/reactor_design_point.csv` (auto-generated from solver, zero drift), `data/peer_benchmarks.json`, `data/shared_physical_constants.json` (schema v2.1.0, byte-identical cross-repo mirror)
- **Figures:** `figures/figure{1..4}_vector.svg` (deterministic SVG output; 300-DPI PNGs generated locally)
- **References (DOIs):** Bosch & Hale (1992) `10.1088/0029-5515/32/4/I07`; ITER Physics Expert Group (1999) `10.1088/0029-5515/39/12/302`; Sorbom et al. (2015) `10.1016/j.fusengdes.2015.07.008`; Kuang et al. (2018) `10.1016/j.fusengdes.2018.09.007`; Creely et al. (2020) `10.1017/S0022377820001257`; Rodriguez-Fernandez et al. (2022) `10.1088/1741-4326/ac1654`; Greenwald (2002) `10.1088/0741-3335/44/8/201`; Troyon et al. (1984) `10.1088/0741-3335/26/1A/319`.
