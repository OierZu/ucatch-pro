# U-CATCH PRO - MVP Roadmap

## 0. Assumptions (confirm before week 1)
| Item | Assumption | Owner |
|---|---|---|
| Team size | **2 members** (P1, P2, see `ARCHITECTURE.md`) | Confirmed |
| Poster / defence date | Week of 2027-01-12 -> poster finished **Fri 2027-01-08** (print buffer) | Confirmed by lecturer (approx.) |
| Poster style | Formal scientific poster, easy to present | Confirmed |
| Study region | One region with 20-50 gauged catchments (proposed: Duero + Ebro, CAMELS-ES) | Pending team decision |
| Compute | Laptops, CPU only | - |

With 2 people and ~4 weeks (including Christmas), the plan below is the realistic maximum.
Anything marked **Stretch** is dropped first. GUI scope is reduced to what the demo needs.

| Week | Dates | Phase |
|---|---|---|
| 1 | 15-21 Dec | Phase 1 - data and baselines |
| 2 | 22-28 Dec (holidays: plan ~50 %) | Phase 2 - core experiment |
| 3 | 29 Dec - 4 Jan | Phase 2 - core experiment + GUI demo |
| 4 | 5-8 Jan | Phase 3 - figures, poster, rehearsal |

## 1. Key shortcut: do not build a data pipeline for the MVP
Use a **ready-made large-sample dataset** instead of downloading CHIRPS/ERA5/NASA POWER yourselves:

- **Caravan** (Kratzert et al., 2023): ~13,000 catchments worldwide, daily ERA5-Land forcing
  1981-2020, HydroATLAS attributes, observed streamflow, uniform format.
- **CAMELS-ES** (JRC, Zenodo 15040948): Spanish catchments in Caravan format, plus EFAS simulated
  discharge (a free external benchmark for the poster).
- Other CAMELS subsets (GB, US, BR...) are in Caravan too.

This removes weeks of work: forcing, observed flow and static descriptors already exist and are
consistent. CHIRPS / NASA POWER readers become **Stretch** features for the "new catchment" demo.

Known caveat to state on the poster: Caravan's ERA5-Land PET is biased high (Clerc-Schwarzenbach
et al., 2024, HESS 28:4219). Prefer Hargreaves PET from temperature (`hydro/pet.py`).

## 2. Phases

**Where we are (31 Dec):** phases 1 and 2 are finished, and so are 3.1 to 3.3. The poster (3.4) is laid out and
waits for the second author and the print size. The code of 3.5 is frozen, except for bugs that show up while
rehearsing. The `v1.0` tag goes on once the poster has both names.

From the stretch list, the eight modules of the app work and Catchment Setup delineates a catchment from a DEM.
We checked it with real terrain (`docs/DATA.md`).
LSTM and the CHIRPS and NASA POWER readers were not done, and their empty files are gone from the code.

### Phase 1 - Data and baselines (week 1)
| # | Task | Package | Owner | Done when |
|---|---|---|---|---|
| 1.1 | Choose region and 20-50 catchments (>= 15 years of flow, < 10 % gaps) | - | Both | List in `data/catchments.csv` |
| 1.2 | Caravan/CAMELS reader -> long parquet (`date, catchment_id, forcings, q_mm`) | `data/` | P1 | `data/processed/dataset_v1.parquet` |
| 1.3 | Static descriptor table from dataset attributes (area, elevation, slope, forest, aridity) | `data/` | P1 | One row per catchment |
| 1.4 | CN per catchment from land cover + soil group (or attribute proxy) | `hydro/` | P1 | `cn_mean` filled |
| 1.5 | Wire `run_experiment.py` to the real dataset | `scripts/` | P2 | Runs SCS-CN in LOCO |
| 1.6 | Catchment Setup view: manual descriptors + CSV forcing upload | `gui/` | P2 | Demo-able |
| 1.7 | Rehearsal-ready demo script (which catchment, which clicks) drafted | - | P2 | `docs/DEMO.md` |

### Phase 2 - Core experiment (weeks 2-3) - **this is the MVP**
| # | Task | Owner |
|---|---|---|
| 2.1 | Regional SCS-CN: calibrate `k` on donors, transfer by inverse-distance weighting | P1 |
| 2.2 | RF + XGBoost under `loco_temporal`; nested `GroupKFold` tuning (small grid) | P2 |
| 2.3 | Hybrid physics-as-feature (SCS-CN + RF) | P1 + P2 |
| 2.4 | Applicability domain on real descriptors; KGE vs distance analysis | P1 |
| 2.5 | Results view: hydrograph, FDC, metrics table, reliability banner | P2 |
| 2.6 | Simulation service: "ungauged catchment" end-to-end from the GUI | P2 |
| 2.7 | Export CSV / Excel / PDF | P2 |

**MVP definition (demo for the defence):** load a catchment the models never saw, enter its
descriptors, run SCS-CN, RF and Hybrid, see hydrographs + metrics + reliability warning, export.

### Phase 3 - Comparison and poster (week 4)
| # | Task | Owner |
|---|---|---|
| 3.1 | SVR and ANN (via `sklearn.neural_network.MLPRegressor`, no TensorFlow) | P2 |
| 3.2 | Generate all poster figures with `scripts/make_figures.py` | P2 |
| 3.3 | Architecture diagram + GUI screenshots | P1 |
| 3.4 | Poster text and layout (see `POSTER.md`) | Both (P1 leads) |
| 3.5 | Freeze code, tag `v1.0`, PyInstaller build (**Stretch**) | P2 |

### Stretch (only if Phase 2 is done early)
- Full GUI for Dashboard, Data Management and GIS Workspace (MVP keeps them minimal).
- LSTM (Keras) with static attributes (see section 3).
- DEM delineation with pysheds in the GUI.
- CHIRPS / NASA POWER readers for a truly new catchment.

## 3. Model choice: performance vs development time

| Model | Expected LOCO skill* | Dev. time | Train time (30 catchments, CPU) | Poster value | Decision |
|---|---|---|---|---|---|
| SCS-CN + linear reservoir | Low-medium (no baseflow) | Done | Seconds | Physical baseline | **MVP** |
| Random Forest | Medium-good | ~1 day | Minutes | Feature importance, robust | **MVP** |
| XGBoost | Medium-good | ~0.5 day (same adapter) | Minutes | Usually best tabular model | **MVP** |
| Hybrid SCS-CN + RF | Good | ~1 day | Minutes | Main contribution | **MVP** |
| SVR | Medium | ~1 hour | Slow above ~50k rows (subsample) | Kernel baseline | Phase 3 |
| ANN (MLP) | Medium | ~0.5 day with sklearn | Minutes | NN baseline | Phase 3 |
| LSTM | Highest in large samples (hundreds of basins); uncertain with 20-50 | 4-7 days | Hours on CPU per LOCO run | Impressive if it works | **Stretch** |

*Indicative, from large-sample literature (e.g. Kratzert et al., 2019, HESS). Your own LOCO results decide.

**Recommendation: RF + XGBoost + Hybrid are the core; LSTM is a stretch goal.**
Reasons:
1. LSTM's advantage over tree models shows up with hundreds of training basins; with 20-50 the gain
   is uncertain and it overfits easily.
2. LOCO multiplies training cost by the number of catchments: 30 LSTM trainings on CPU is a
   multi-hour run for each configuration you try.
3. Sequence building, per-fold normalisation and warm-up are new leakage sources that need extra tests.
4. Tree models need antecedent-rainfall features (`precip_3d/7d/30d`) to capture memory; this is
   cheap and already implemented in `ml/features.py`.

If LSTM is attempted: seq_len 365, 1 layer of 64 units, dropout 0.3, static attributes concatenated
to every time step, early stopping on a validation catchment group (never the test catchment).

## 4. Validation protocol (fixed for every model)
1. Target: `q_mm` (mm/day). Inputs: dynamic forcings + antecedent features + static descriptors.
2. Split: `loco_temporal` - train on N-1 catchments in 1991-2010, test on the held-out catchment in 2011-2020
   (adjust to data availability; keep a 1-year warm-up before each period).
3. Tuning: nested `GroupKFold(5)` over the training catchments only.
4. Report per-catchment NSE, KGE, PBIAS, RMSE, MAE, R2; summarise with **median and IQR** (not mean:
   a single failing catchment dominates means).
5. Benchmarks every model must beat: (a) donor-mean flow, (b) regional SCS-CN. If CAMELS-ES is
   used, (c) EFAS simulated discharge.
6. Seeds fixed (`random_state=42`); results tables saved to `reports/tables/` and committed.

## 5. Risks
| Risk | Impact | Mitigation |
|---|---|---|
| Real data late | Blocks everything | Synthetic catchments in tests; Caravan instead of custom pipeline |
| GDAL install on Windows | Lost days | `environment.yml` (conda-forge); GIS is optional in MVP |
| SCS-CN poor at low flows | Weak physical baseline | Expected; it motivates the hybrid. Report it honestly |
| Too few catchments | Noisy LOCO results | >= 20 catchments; report IQR; avoid over-claiming |
| Leakage via tuning or scaling | Inflated scores | Pipelines, nested group CV, `DataLeakageError` tests |
| Scope creep (5 ML models + GIS + GUI) | Nothing finished | MVP definition above; stretch list is dropped first |
