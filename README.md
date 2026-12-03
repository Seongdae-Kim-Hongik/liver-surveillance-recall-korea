# How much does recall after liver cancer surveillance ultrasound vary across Korean districts?

Analysis code for a district-level study of recall after national liver cancer surveillance (ultrasound with serum alpha-fetoprotein) in South Korea: the proportion of judged examinations requiring follow-up within three months or further examination for suspected liver cancer, 229 districts (si-gun-gu), 2018–2024, analysed with Bayesian spatiotemporal models (R-INLA, BYM2).

Released under the MIT licence. Version 1.0.1. Archived copy: https://doi.org/10.5281/zenodo.24773970

## Contents

Code and model-settings files only. No data, adjacency graph, boundary file, assembled panel, model output or result table is included. All source statistics are public; the processed district-year data are available from the author on reasonable request.

| Path | What it is |
|---|---|
| `scripts/01_denominator_audit.py` | Checks units, national half-year shares and one district series in the official tables |
| `scripts/02_build_outcome.py` | Outcome (recall = follow-up within 3 months + suspected liver cancer), trials and expected counts (sex x half-year; person-based sensitivity version) |
| `scripts/03_panel_vif_spec.py` | Joins covariates by district code, variance inflation factors, writes the analytic panel, model list (39 models) and settings |
| `scripts/04_merge_summary.py` | Combines the two fitting runs (main run and continuation run), checks that the main model is identical, applies the fixed robustness rule with failed models removed from the denominators |
| `scripts/05_results_numbers.py`, `06_tables.py`, `07_figures.py`, `08_build_refs.py` | Descriptive numbers, tables, figures and numbered references for the manuscript |
| `scripts/09_supp_tables.py` | Supplementary Tables S3 (variable definitions), S4 (data checks), S5 (STROBE checklist) and S6 (variation and diagnostics) |
| `scripts/11_gate_extra.py` | Extra data checks without refitting (year-to-year changes, national table against district sums, boundary codes, adjacency graph) |
| `kit/` | Common fitting kit used by the series (prepare, fit, check, summarise; R-INLA), with this study's `models.csv` and `config.json`; `*_continuation` files are the settings of the continuation run |

Folder and file names written by the scripts are partly in Korean because the work folders are Korean.

## Data sources

- Statistics Korea (KOSIS) table DT_350007N_001, liver cancer screening results by district, sex and half-year, 2018–2024; DT_350007N_002, national results by age and sex.
- Public Data Portal dataset 15126846 (National Health Insurance Service), screened persons by district, sex and age group.
- A district covariate file shared by the study series (census, Korea Community Health Survey, health-care resources and local finance statistics), not included.

## Running

Set `LVJD_RAW_DIR` (official downloads), `LVJD_SHARED_DIR` (code table, common covariate file), `LVJD_WORK_DIR` (working folder) and `LVJD_SHP` (district boundary file, figures only). Run `scripts/01`–`03`, then the kit: `kit_prepare.py <folder>`, `kit_drive.py <folder> first|all`, `kit_check.py <folder> shape|freeze|complete`, `kit_summary.py <folder>`, then `scripts/04`–`09` (and `11` for the extra data checks).

Expected counts and offsets are computed from observed counts without adding any constant (no +1 or other offset constant is used).

Output map: `산출/` holds intermediate files, `키트/` and `키트_이어_261203/` hold the fitting inputs and results of the two fitting runs, `요약_합침/` holds the combined summary, and `MS/` holds tables, figures and the numbered manuscript.

Software: R 4.6.0, INLA 25.10.19; Python 3.9.6, pandas 2.3.3, numpy 2.0.2, scipy 1.13.1, geopandas 1.0.1, matplotlib 3.9.4, python-docx.

## Use of AI

Claude (Anthropic) was used to write and run this code under the author's direction; the author checked the outputs and takes responsibility for the code.

## Changes

- 1.0.1 (2026-12-03): table labels (rate ratios for negative binomial and Poisson models), half-up rounding, figure font and panel-letter sizes, sentence-case reference titles with DOIs, and new scripts for Supplementary Tables S3–S6 and extra data checks. Model specifications, fitted models and estimates are unchanged.
- 1.0.0 (2026-12-03): first release.
