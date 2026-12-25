# Reproducibility & Artifact Lineage — Tokamak Fusion Architecture 001 (v3.0.1)

**Author:** Jacob J. Rasmussen — Independent Researcher, Wisconsin, USA (ORCID: 0009-0009-7084-6523)
**Concept DOI:** 10.5281/zenodo.25610739

## Environment
Install dependencies with `python3 -m pip install -r requirements.txt`.

## Script-to-Artifact Map
| Artifact | Generator Script | Primary Inputs | Deterministic / Seed | Runtime |
|---|---|---|---|---|
| `figures/figure1_vector.svg` – `figure4_vector.svg` | `scripts/generate_figures.py` | `src/` + `data/reactor_design_point.csv`, `data/system_verification.json` | Deterministic (no RNG) | ~3 s |
| `docs/Main_Manuscript.pdf`, `Cover_Letter.pdf`, `Highlights.pdf`, `Supplementary_Information.pdf` | `scripts/build_docs.py` | `data/*.json`, `data/*.csv`, `figures/*` | Deterministic | ~4 s |
| Verification test suite | `pytest -q` | `tests/` + `data/shared_physical_constants.json` | Deterministic | ~1 s |

## Full Reproduction
Run `pytest -q && python3 scripts/generate_figures.py && python3 scripts/build_docs.py`.
