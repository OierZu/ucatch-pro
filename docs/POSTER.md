# U-CATCH PRO - Scientific Poster Blueprint

## 1. Format
- **Size:** A0 portrait (841 x 1189 mm). If the course asks for A1 (594 x 841 mm), keep the same grid and scale everything by 0.71.
  **Confirm size and orientation with the lecturer.**
- **Grid:** 3 columns, 25 mm margins, 20 mm gutters. Reading order: top-left to bottom-right.
- **Typography (A0):** title 90-110 pt, section headings 48-56 pt, body 26-30 pt, captions 22 pt. Sans-serif (e.g. Source Sans, Inter).
- **Text budget:** <= 800 words total. Each figure needs a one-sentence "take-home" caption.
- **Figures:** exported by `scripts/make_figures.py` as vector PDF/SVG (plots) and 300 dpi PNG (screenshots).
- **Colours:** one fixed colour per model across *all* figures (colour-blind safe, e.g. Okabe-Ito):
  Observed = black, SCS-CN = orange, RF = blue, XGBoost = sky blue, Hybrid = vermillion, SVR = green, ANN = purple, LSTM = yellow.
- **Tool:** Inkscape, Affinity, PowerPoint or LaTeX (`tikzposter`/`baposter`). Keep the source file in `reports/poster/`.

## 2. Layout and sections

```
+----------------------------------------------------------------------+
| TITLE . authors . IPCA logo . QR (repo + demo video)                 |
+----------------------+-----------------------+-----------------------+
| 1 Motivation         | 5 Methods             | 6 Results             |
| 2 Objectives         |   F3 Hybrid workflow  |   F5 KGE boxplot      |
| 3 Study area & data  |   F4 LOCO-temporal    |   T1 Metrics table    |
|   F1 Catchment map   |      scheme           |   F6 Hydrographs      |
| 4 U-CATCH PRO        |   Equations box       |   F7 FDC              |
|   F2 Architecture +  |                       |   F8 KGE vs distance  |
|      GUI screenshot  |                       |   F9 Feature import.  |
|                      |                       | 7 Discussion/limits   |
|                      |                       | 8 Conclusions . Refs  |
+----------------------+-----------------------+-----------------------+
```

| # | Section | Content (keep it short) |
|---|---|---|
| - | Title band | Working title: *"U-CATCH PRO: Hybrid physics-ML streamflow estimation in ungauged catchments with uncertainty-aware transfer"*. Authors, course, institution, QR code. |
| 1 | Motivation | Ungauged catchments are the norm in data-scarce regions; models must transfer without local calibration. 3 bullets max. |
| 2 | Objectives | The three objectives from the proposal, rewritten as measurable statements (e.g. "compare 5 models under LOCO validation"). |
| 3 | Study area & data | Dataset (Caravan / CAMELS-ES), number of catchments, period, forcings, descriptors. **F1**. |
| 4 | Software | Modular MVVM architecture, 8 modules, open-source stack. **F2**. One sentence on testing + enforced layer rules (shows engineering rigour). |
| 5 | Methods | SCS-CN + linear reservoir equations; ML models; hybrid physics-as-feature; applicability domain (Mahalanobis); LOCO-temporal validation. **F3, F4**. |
| 6 | Results | **F5, T1, F6, F7, F8, F9**. Lead with the strongest finding. |
| 7 | Discussion & limitations | Where each model fails (low flows, arid catchments), ERA5-Land PET bias, number of catchments, one lumped curve number per catchment. Be explicit: examiners reward honesty. |
| 8 | Conclusions | 3 numbered take-home messages with numbers taken from `reports/tables/exp03_tuned_summary.csv`. |
| - | References | 5-8 key references (SCS-CN/NEH-4, Gupta et al. 2009 KGE, Kratzert et al. 2019 & 2023, Caravan/CAMELS-ES, Breiman 2001, Chen & Guestrin 2016). |

## 3. Figures and tables U-CATCH PRO must generate

| ID | Figure | Message it must carry | Source in code | Status |
|---|---|---|---|---|
| F1 | Map of catchments coloured by LOCO KGE (best model), outlets + boundaries | Where the approach works and where it does not | `reporting/plots.py::kge_map` (needs `gis/`) | TODO |
| F2 | Layered architecture diagram + 1-2 GUI screenshots (Results view with warning banner) | It is a usable, well-engineered tool | `docs/ARCHITECTURE.md` + screenshot | Diagram: draw once |
| F3 | Hybrid workflow diagram: forcing -> SCS-CN -> q_scscn -> ML (+ descriptors) -> Q | What is new | Drawn manually | TODO |
| F4 | LOCO-temporal scheme (catchments x time grid, train/test colours) | Validation is honest: unseen catchment **and** period | Drawn manually or `plots.loco_scheme` | TODO |
| F5 | **Boxplot of KGE (and NSE) per model across held-out catchments** | Main result: with soil moisture and baseflow, SCS-CN transfers as well as ML; the hybrid keeps its KGE and gains NSE | `plots.metric_boxplot` | Implemented |
| T1 | Median [IQR] of NSE, KGE, PBIAS, RMSE, MAE, R2 per model | Quantitative comparison | `plots.metrics_summary_table` | Implemented |
| F6 | Hydrographs for 2-3 held-out catchments (best, median, worst), observed vs SCS-CN vs RF vs Hybrid, rainfall inverted on top | What the numbers mean physically | `plots.hydrograph` | Implemented |
| F7 | Flow duration curves for the same catchments, log scale | Hybrid fixes low/high-flow bias | `plots.fdc_plot` | Implemented |
| F8 | **KGE vs Mahalanobis distance to training set**, coloured by the warning | Median KGE falls from about 0.58 in the closest third of the catchments to 0.39 in the farthest, but the trend is weak (Spearman -0.27, p = 0.06) and the worst failures are dry catchments, not distant ones. That is why the warning also looks at the expected runoff | `plots.skill_vs_distance` | Implemented |
| F9 | Permutation importance (RF/XGB), top 10 features | Which descriptors drive transfer (physical interpretability) | `plots.feature_importance` | Implemented |

F5 + F8 are the two figures that make the poster stand out: one answers "which model?", the other
shows the system knows when not to trust itself.

## 4. Checklist before printing
- [ ] Every number on the poster comes from a committed file in `reports/tables/`.
- [ ] Same model colours in every figure; units on every axis (mm/day).
- [ ] Validation scheme stated in the Methods **and** in every results caption ("LOCO-temporal, n = XX catchments").
- [ ] Limitations section present.
- [ ] Readable from 1.5 m: print one A4 section at 100 % scale and test.
- [ ] QR code tested; repository public or access arranged for examiners.
