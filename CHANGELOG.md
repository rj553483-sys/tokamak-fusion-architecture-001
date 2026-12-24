# Changelog

## Peer-Reviewed Benchmark Dataset - 2026-12-24

### Added
- **`data/peer_benchmarks.json`**: verified published design-point reference tables, kept strictly separate from the implemented ARC-class model (`a = 1.10 m`):
  - ARC, Sorbom et al. (2015), *Fusion Eng. Des.* 100, 378-405, doi:10.1016/j.fusengdes.2015.07.008 (Table 1: `R0 = 3.3 m`, `a = 1.13 m`, `B0 = 9.2 T`, `Bmax = 23 T`, `Ip = 7.8 MA`, `q95 = 7.2`, `Pf = 525 MW`, `Pnet = 190 MW`, ...).
  - ARC power exhaust, Kuang et al. (2018), *Fusion Eng. Des.* 137, 221-242, doi:10.1016/j.fusengdes.2018.09.007 (`Ip = 8.0 MA`, `Q = 13.6`, divertor power balance).
  - SPARC V2, Creely et al. (2020), *J. Plasma Phys.* 86, 865860502, doi:10.1017/S0022377820001257 (Tables 1-2).
  - SPARC physics basis, Rodriguez-Fernandez et al. (2022), *Nucl. Fusion* 62, 042003, doi:10.1088/1741-4326/ac1654 (Table 1).
  - ITER baseline (`R0 = 6.2 m`, `a = 2.0 m`, `B0 = 5.3 T`, `Ip = 15 MA`, 500 MW, `Q = 10`), from Creely et al. (2020) Table 1 ITER column and Bigot (2019), *Nucl. Fusion* 59, 112001, doi:10.1088/1741-4326/ab0f84.
- **`tests/test_peer_benchmarks.py`** (6 tests): checks reference-data integrity and separation, compares solver outputs with the published ARC/SPARC/ITER values (differences are printed, not forced to agree), confirms the repo Greenwald/Troyon formulae reproduce the published ARC (`f_G = 0.67`, `beta_N = 2.59`) and SPARC (`f_G = 0.37`) fractions, and explicitly logs the `a = 1.10 m` vs `a = 1.13 m` ARC delta (`Ip` 11.655 -> 12.300 MA, `B_peak` 22.489 -> 23.000 T with the fixed 0.85 m inboard build).
- No solver code or solver output was changed. Test count: 9 -> 15.

### Known issue (documented, not changed in this commit)
- `data/reactor_design_point.csv` still lists the legacy pre-v2.0.0 hybrid values (`B0 = 12.2 T`, `Ip = 15.4557 MA`, `q95 = 3.2`) rather than the reconciled design point (`B0 = 9.2 T`, `Ip = 11.6551 MA`, `q_cyl = 3.2`, `q95 = 4.383`) in `data/system_verification.json`.

## Repository Metadata Polish - 2026-12-24

- Added live GitHub Actions CI badge to `README.md`.
- Synchronized `CITATION.cff` (author Jacob James Rasmussen, ORCID 0009-0009-7084-6523).
- Added `.zenodo.json` deposition metadata (used by Zenodo for any future archived release).

## Deterministic SVG Output — 2026-12-24 (Final Compliance Cleanup)

- **`scripts/generate_figures.py`**: set `matplotlib.rcParams['svg.hashsalt'] = 'tokamak-fusion-architecture-001'` so Matplotlib's internal SVG element IDs are stable across runs, and passed `metadata={"Date": None, "Creator": None}` to every `.svg` `savefig(...)` call so the generation timestamp and Matplotlib creator string are omitted.
- Regenerated the 4 committed `figures/*_vector.svg` file(s). Two consecutive runs produce byte-identical SVGs (identical SHA-256). Compared with the previous committed SVGs, the drawing content is unchanged after normalizing the Matplotlib timestamp/creator metadata and internal element IDs.
- No solver, physics, or numerical result was changed.

## Compliance Pass — 2026-12-24 (GitHub Repository Compliance Checklist)

### Added
- **Scope & Status banner** near the top of `README.md` (tier classification, explicit 0D/1D screening vs. 3D FEM/CFD/MHD validity boundary, MIT code vs. CC BY 4.0 prose/figures licensing note).
- **`pyproject.toml`** (setuptools, `requires-python = ">=3.10"`, CI baseline Python 3.12, `src` package) so `pip install -e .` works without `PYTHONPATH` hacks.
- **`.gitignore`** ignoring `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.venv/`, packaging artifacts, and locally generated `docs/*.pdf` and `figures/*_300dpi.png` (rebuilt via `scripts/build_docs.py` / `scripts/generate_figures.py`; distributed through release archives).
- **`src/constants_loader.py`** and **`tests/test_shared_constants.py`**: load `data/shared_physical_constants.json`, validate schema `v2.1.0`, required SI keys/units and unit conversions, confirm the file is byte-identical to the canonical mirror (SHA-256 `2e3ad1a0…aec`), and assert this repository's solver parameters match the shared reference. Implemented design-point values (ARC-class `a = 1.10 m`) are kept explicitly separate from literature reference values (published ARC `a = 1.13 m`). No solver output was changed.

### Changed
- **CI** (`.github/workflows/python-test.yml`): `actions/checkout@v4`, `actions/setup-python@v5` (`"3.12"`), `pip install -r requirements.txt` + `pip install -e . --no-deps`, shared-constants JSON schema check, `python -m src.constants_loader`, solver run, and `python -m pytest -v`.
- **README**: reproduction commands use `python -m pytest -v`; test count updated from 4/4 to 9/9 (adds 5 shared-constants compliance tests); added Artifact Policy & Licensing section.

## v2.0.0 — 2026-12-23 (MHD Safety Factor & REBCO Peak-Field Reconciliation)

### Fixed
- **Cylindrical $q_{\text{cyl}}$ vs. Toroidal $q_{95}$:** Added `calculate_toroidal_q95()` in `src/utils.py`, explicitly reconciling $q_{\text{cyl}} = 3.20$ with toroidal $q_{95} \approx 4.38$ (which yields $I_p = 15.46\text{ MA}$ at $B_0 = 12.2\text{ T}$).
- **ARC / SPARC Hybridization Limit:** Added `calculate_peak_coil_field()` flagging that $R_0 = 3.3\text{ m}$ (Sorbom et al. 2015) combined with $B_0 = 12.2\text{ T}$ (Creely et al. 2020) produces $B_{\text{peak}} = 29.8\text{ T} > 23\text{ T}$. Updated default design point to a self-consistent ARC-class baseline ($B_0 = 9.20\text{ T}$, $B_{\text{peak}} = 22.49\text{ T} \le 23\text{ T}$, $I_p = 11.66\text{ MA}$).
- **Operational Stability Checks:** Added `calculate_greenwald_fraction()` ($n/n_G \le 0.85$) and `calculate_troyon_beta_n()` ($\beta_N \le 2.8$) to `src/utils.py` and `src/reactor_system_model.py`.

### Added
- Unit test suite `tests/test_tokamak.py` and updated `data/system_verification.json`.
