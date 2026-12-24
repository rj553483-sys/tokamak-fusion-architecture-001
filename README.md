# Tokamak Fusion Architecture 001 (`Fusion-Arch-001`)

![Version](https://img.shields.io/badge/version-2.0.0-0F4C81)
![Tests](https://img.shields.io/badge/pytest-15%2F15%20passing-16A34A)
![Status](https://img.shields.io/badge/verification-Literature--Reconciled-0072B2)
![License](https://img.shields.io/badge/license-MIT-4B5563)
[![CI](https://github.com/rj553483-sys/tokamak-fusion-architecture-001/actions/workflows/python-test.yml/badge.svg)](https://github.com/rj553483-sys/tokamak-fusion-architecture-001/actions/workflows/python-test.yml)

> **Paper VII:** *"System Architecture and Multi-Physics Design of a Compact High-Field ARC-Class Tokamak Fusion Reactor"*  
> **Author:** Jacob James Rasmussen (CVTC STEM Division; ORCID: `0009-0009-7084-6523`)  
> **Target Journal:** *Fusion Engineering and Design* (Elsevier)

> [!NOTE]
> **Scope & Status:** Tier 2 — 0D Systems Screening Model (ARC-class tokamak design point). **Validity boundary:** 0D systems-code screening (scaling laws, peak-field, Greenwald/Troyon margins, power balance). It is **not** a 3D equilibrium/transport or engineering FEM analysis and makes no claim of experimental validation.
> **Licensing:** source code, tests and build scripts are released under the **MIT License** (`LICENSE`); manuscript prose, tables and figures are licensed under **CC BY 4.0** unless stated otherwise.
> **Shared constants:** solver parameters are checked against `data/shared_physical_constants.json` (schema v2.1.0) by `src/constants_loader.py` and `tests/test_shared_constants.py`; the implemented ARC-class design point `a = 1.10 m` is recorded separately from the published ARC minor radius `a = 1.13 m` (Sorbom et al. 2015).
---

## Executive Summary & v2.0.0 Physics Reconciliations

This repository provides the complete, self-consistent multi-physics systems model, automated `pytest` verification suite, publication-grade vector figures, and journal-submission PDFs for **Fusion-Arch-001**. Version **2.0.0** resolves two foundational physics inconsistencies:

1. **Cylindrical $q_{\mathrm{cyl}}$ vs. Toroidal $q_{95}$ Reconciliation:** Explicitly separates cylindrical $q_{\mathrm{cyl}} = 3.20$ from the toroidal 95%-flux edge safety factor $q_{95} = 4.383$ via the ITER Physics Basis / Uckan (1990) shaping factor at $\varepsilon = 1/3$, $\kappa = 1.85$, $\delta = 0.33$.
2. **Resolution of the ARC/SPARC 29.8 T Hybridization Conflict:** Replaces the infeasible legacy hybrid ($R_0 = 3.30\text{ m}, B_0 = 12.2\text{ T} \Rightarrow B_{\mathrm{peak}} = 29.82\text{ T} > 23\text{ T}$) with a self-consistent ARC-class baseline ($R_0 = 3.30\text{ m}, a = 1.10\text{ m}, B_0 = 9.20\text{ T}, B_{\mathrm{peak}} = 22.49\text{ T} \le 23.0\text{ T}, I_p = 11.66\text{ MA}$) satisfying Greenwald ($f_G = 0.587 \le 0.85$) and Troyon ($\beta_N = 2.084 \le 2.80$) MHD operational limits.

---

## Governing Equations

$$I_p = \frac{5 a^2 B_0}{R_0 q_{\mathrm{cyl}}}\left(\frac{1 + \kappa^2}{2}\right), \qquad q_{95} = q_{\mathrm{cyl}} \frac{1.17 - 0.65\varepsilon}{(1-\varepsilon^2)^2}\frac{1 + \kappa^2(1 + 2\delta^2 - 1.2\delta^3)}{1+\kappa^2}$$

$$B_{\mathrm{peak}} = B_0 \frac{R_0}{R_0 - a - \Delta_{\mathrm{inb}}}, \qquad f_G = \frac{n_{e,20}}{I_p / (\pi a^2)} \le 0.85, \qquad \beta_N = \frac{\beta_T(\%)\, a B_0}{I_p} \le 2.80$$

---

## Verified Design Point Benchmark (`data/system_verification.json`)

| Parameter | Symbol | Verified v2.0.0 Value | Limit / Reference | Status |
| :--- | :---: | :---: | :---: | :---: |
| Major / Minor Radius | $R_0 / a$ | `3.30 m` / `1.10 m` | $\varepsilon = 1/3$ (Sorbom et al. 2015) | PASS |
| On-Axis / Peak Inboard Field | $B_0 / B_{\mathrm{peak}}$ | `9.20 T` / `22.489 T` | $\le 23.0\text{ T}$ REBCO limit | PASS |
| TF Cryogenic Case Hoop Stress | $\sigma_{\mathrm{hoop}}$ | `603.69 MPa` | $\le 800.0\text{ MPa}$ (Inconel 718) | PASS |
| MHD Safety Factor | $q_{\mathrm{cyl}} / q_{95}$ | `3.20` / `4.383` | $q_{95} \ge 3.0$ (Uckan 1990) | PASS |
| Plasma Current | $I_p$ | `11.6551 MA` | Reconciled Eq. (1) | PASS |
| Greenwald Density Fraction | $f_G$ | `0.5871` | $\le 0.85$ (Greenwald 2002) | PASS |
| Troyon Normalized Beta | $\beta_N$ | `2.0839` | $\le 2.80$ (Troyon et al. 1984) | PASS |
| Peak Divertor Heat Flux | $q_{\mathrm{div,peak}}$ | `7.92 MW/m²` | $\le 22.50\text{ MW/m}^2$ ($f_{\mathrm{rad}}=75\%$) | PASS |
| Vacuum Vessel Tsai-Wu Index | $\mathrm{FI} / \mathrm{FOS}$ | `0.42105` / `1.54` | $\mathrm{FI} \le 1.00$ | PASS |
| Fusion / Net Electric Power | $P_{\mathrm{fus}} / P_{\mathrm{net}}$ | `550.0 MW` / `222.12 MW` | $Q = 11.0$, $\mathrm{TBR} = 1.18$ | PASS |

---

## Publication-Grade Figures

| Figure 1: Safety Factor & Current Scaling | Figure 2: Inboard $1/R$ Field & Stress |
| :---: | :---: |
| ![Figure 1](figures/figure1_vector.svg) | ![Figure 2](figures/figure2_vector.svg) |

| Figure 3: Greenwald–Troyon & Divertor Margin | Figure 4: Power Flow & Margin Audit |
| :---: | :---: |
| ![Figure 3](figures/figure3_vector.svg) | ![Figure 4](figures/figure4_vector.svg) |

---

## Reproduction & Verification

```bash
pip install -r requirements.txt
pip install -e . --no-deps           # editable install of the src/ package (pyproject.toml)
python -m src.constants_loader        # shared-constants schema + solver-parameter consistency report
python -m pytest -v                             # 15/15 physics, margin & peer-benchmark tests
python src/reactor_system_model.py    # Print verified design point JSON
python scripts/generate_figures.py    # Regenerate 300-DPI PNG + vector SVG figures
python scripts/build_docs.py          # Rebuild journal-grade PDF deliverables
```

## Artifact Inventory

- **Solvers & Tests:** `src/reactor_system_model.py`, `src/utils.py`, `tests/test_tokamak.py`
- **Data:** `data/system_verification.json`, `data/reactor_design_point.csv`
- **Shared Physical Constants (schema v2.1.0):** `data/shared_physical_constants.json` — canonical, versioned SI constants, unit conversions, Martelli et al. (2019) Pb-17Li properties, REBCO 23 T peak-field limit, and the ARC-class reference geometry, mirrored byte-identically across `fusion-cross-domain-simulation-suite`, `paper-I`–`paper-IV`, and `tokamak-fusion-architecture-001` (Pass 4, 2026-12-24).
- **Figures:** `figures/figure{1..4}_vector.svg` (300-DPI PNGs `figures/figure{1..4}_300dpi.png` via `scripts/generate_figures.py`)
- **Manuscript Deliverables:** `docs/Main_Manuscript.pdf`, `docs/Supplementary_Information.pdf`, `docs/Highlights.pdf`, `docs/Cover_Letter.pdf` (generated locally via `scripts/build_docs.py`; not tracked in git)

> **Binary artifacts:** The repository tracks the vector SVG figures. The 300-DPI PNG figures and the `docs/*.pdf` manuscript deliverables are generated locally with the commands above (`scripts/build_docs.py` embeds the committed SVG figures) and are included in the accompanying release archive.
- **References (DOIs):** Sorbom et al. (2015) `10.1016/j.fusengdes.2015.07.008`; Creely et al. (2020) `10.1017/S0022377820001257`; Greenwald (2002) `10.1088/0741-3335/44/8/201`; Troyon et al. (1984) `10.1088/0741-3335/26/1A/319`.
- `pyproject.toml` — packaging metadata (setuptools, Python >= 3.10, CI baseline 3.12) enabling `pip install -e .`
- `src/constants_loader.py`, `tests/test_shared_constants.py` — shared-constants schema and solver-parameter consistency checks
- `.gitignore` — ignores caches, virtual environments, and locally generated `docs/*.pdf` and `figures/*_300dpi.png`

## Artifact Policy & Licensing
- **Generated binaries:** compiled `docs/*.pdf` deliverables and 300-DPI `figures/*_300dpi.png` figures are intentionally not tracked in git (see `.gitignore`). They are generated locally and deterministically from source with `python scripts/build_docs.py` and `python scripts/generate_figures.py`, and are distributed through the release archives.
- **Licensing:** MIT for code (`LICENSE`); CC BY 4.0 for manuscript prose, tables and figures.
- **Citation:** see `CITATION.cff` (ORCID `0009-0009-7084-6523`). No Zenodo DOI has been minted yet.
