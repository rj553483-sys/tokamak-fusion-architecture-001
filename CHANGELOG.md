# Changelog

## v2.0.0 — 2026-12-23 (MHD Safety Factor & REBCO Peak-Field Reconciliation)

### Fixed
- **Cylindrical $q_{\text{cyl}}$ vs. Toroidal $q_{95}$:** Added `calculate_toroidal_q95()` in `src/utils.py`, explicitly reconciling $q_{\text{cyl}} = 3.20$ with toroidal $q_{95} \approx 4.38$ (which yields $I_p = 15.46\text{ MA}$ at $B_0 = 12.2\text{ T}$).
- **ARC / SPARC Hybridization Limit:** Added `calculate_peak_coil_field()` flagging that $R_0 = 3.3\text{ m}$ (Sorbom et al. 2015) combined with $B_0 = 12.2\text{ T}$ (Creely et al. 2020) produces $B_{\text{peak}} = 29.8\text{ T} > 23\text{ T}$. Updated default design point to a self-consistent ARC-class baseline ($B_0 = 9.20\text{ T}$, $B_{\text{peak}} = 22.49\text{ T} \le 23\text{ T}$, $I_p = 11.66\text{ MA}$).
- **Operational Stability Checks:** Added `calculate_greenwald_fraction()` ($n/n_G \le 0.85$) and `calculate_troyon_beta_n()` ($\beta_N \le 2.8$) to `src/utils.py` and `src/reactor_system_model.py`.

### Added
- Unit test suite `tests/test_tokamak.py` and updated `data/system_verification.json`.
