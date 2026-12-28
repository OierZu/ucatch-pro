# U-CATCH PRO - Scientific Poster Blueprint

## 1. Format
- **Size:** A0 portrait (841 x 1189 mm). If the course asks for A1 (594 x 841 mm), keep the same grid and scale everything by 0.71.
  **Confirm size and orientation with the lecturer.**
- **Grid:** 3 columns, 25 mm margins, 20 mm gutters. Reading order: top-left to bottom-right.
- **Typography (A0):** title 90-110 pt, section headings 48-56 pt, body 26-30 pt, captions 22 pt. Sans-serif (e.g. Source Sans, Inter).
- **Text budget:** <= 800 words total. Each figure needs a one-sentence "take-home" caption.
- **Figures:** exported by `scripts/make_figures.py` as vector PDF/SVG (plots) and 300 dpi PNG (screenshots).
- **Colours:** one fixed colour per model across *all* figures (`MODEL_STYLE` in
  `reporting/plots.py`). In figures about warnings, blue is fine and orange is a warning or a failure.
- **Tool:** the poster is an HTML page, `reports/poster/poster.html` (text) and `poster.css` (sizes and colours). Edit it with any
  text editor and run `python scripts/make_poster.py` to print the A0 PDF with Chrome or Edge.
- **Still open:** whatever is printed in yellow. Right now, the second author.

## 2. Layout and sections

```
+----------------------------------------------------------------------+
| TITLE . authors . course                                             |
| 0.51 vs 0.49         | 40 of 48              | 4 of 8                |
+----------------------+-----------------------+-----------------------+
| Motivation           | Machine learning      | Hybrid vs its parents |
| Objectives           | Hybrid (F3)           |   F9 Feature import.  |
| Study area and data  | Validation (F4)       | Dry catchments (F6)   |
|   F1 Catchment map   | Score and warning     | The warning (F8)      |
| The application      | Results               | Limitations           |
|   F2 Screenshot      |   F5 KGE boxplot      | Conclusions           |
| Methods: physical    |   T1 Medians          |                       |
|   model, equations   |                       |                       |
+----------------------+-----------------------+-----------------------+
| References                                                           |
+----------------------------------------------------------------------+
```

The flow duration curves (F7) and the architecture diagram (half of F2) did not fit at a readable size. F7 says the
same as the Erla hydrograph. Both are still in `reports/figures/` if somebody asks during the defence. There is no QR
code either, because the repository is private and it would lead to an error page.

| # | Section | Content (keep it short) |
|---|---|---|
| - | Title band | *"How well can we estimate streamflow where nobody measures it?"* The old title promised uncertainty and we only give a warning. Authors, course, institution. |
| 1 | Motivation | Ungauged catchments are the norm in data-scarce regions; models must transfer without local calibration. 3 bullets max. |
| 2 | Objectives | The three objectives from the proposal, rewritten as measurable statements (e.g. "compare 7 models under LOCO validation"). |
| 3 | Study area & data | Dataset (Caravan / CAMELS-ES), number of catchments, period, forcings, descriptors. **F1**. |
| 4 | Software | Layered MVVM architecture, open-source stack. All eight modules open and work, but do not claim DEM delineation, drainage networks or model training from the GUI: the first two do not exist and the third is done with `scripts/run_experiment.py`. **F2**. One sentence on testing + enforced layer rules (shows engineering rigour). |
| 5 | Methods | Continuous SCS-CN equations (soil store + baseflow); ML models; hybrid physics-as-feature; applicability domain (Mahalanobis); LOCO-temporal validation. **F3, F4**. |
| 6 | Results | **F5, T1, F6, F7, F8, F9**. Lead with the strongest finding. |
| 7 | Discussion & limitations | Where each model fails (low flows, arid catchments), ERA5-Land PET bias, number of catchments, one lumped curve number per catchment. Be explicit: examiners reward honesty. |
| 8 | Conclusions | 3 numbered take-home messages with numbers taken from `reports/tables/exp03_tuned_summary.csv`. |
| - | References | 5-8 key references (SCS-CN/NEH-4, Gupta et al. 2009 KGE, Kratzert et al. 2019 & 2023, Caravan/CAMELS-ES, Breiman 2001, Chen & Guestrin 2016). |

## 3. Figures and tables U-CATCH PRO must generate

| ID | Figure | Message it must carry | Source in code | Status |
|---|---|---|---|---|
| F1 | Map of catchments coloured by LOCO KGE (best model), outlets + boundaries | Where the approach works and where it does not | `plots.skill_map` | Implemented |
| F2 | Layered architecture diagram + GUI screenshot (Results view with warning banner) | It is a usable, well-engineered tool | `diagrams.architecture` + screenshot | Implemented |
| F3 | Hybrid workflow: catchment data -> SCS-CN -> simulated flow -> Random Forest -> streamflow, plus the reliability warning | What is new | `diagrams.hybrid_workflow` | Implemented |
| F4 | LOCO-temporal scheme (catchments x time grid, train/test colours) | Validation is honest: unseen catchment **and** period | `plots.loco_scheme` | Implemented |
| F5 | **Boxplot of KGE (and NSE) per model across held-out catchments** | Main result: the seven models cannot be told apart by KGE (Friedman p = 0.48). On NSE the physical model and SVR stay behind | `plots.metric_boxplot` | Implemented |
| T1 | Median [IQR] of NSE, KGE, PBIAS, RMSE, MAE, R2 per model | Quantitative comparison | `plots.metrics_summary_table` | Implemented |
| F6 | Hydrographs for 2-3 held-out catchments (best, median, worst), observed vs SCS-CN vs RF vs Hybrid, rainfall inverted on top | What the numbers mean physically | `plots.hydrograph` | Implemented |
| F7 | Flow duration curves for the same catchments, log scale | In the worst catchment (Erla) every model overestimates the whole range of flows; the shape is right, the volume is not | `plots.fdc_plot` | Implemented |
| F8 | **KGE vs Mahalanobis distance to training set**, coloured by the warning | Median KGE falls from about 0.58 in the closest third of the catchments to 0.39 in the farthest, but the trend is weak (Spearman -0.27, p = 0.06) and the worst failures are dry catchments, not distant ones. That is why the warning also looks at the expected runoff | `plots.skill_vs_distance` | Implemented |
| F9 | Permutation importance of the RF hybrid, top 10 features | The hybrid leans on the physical model: shuffling its flow costs 0.54 of R2, ten times more than any other input | `plots.feature_importance` | Implemented |

F5 + F8 are the two figures that make the poster stand out: one answers "which model?", the other
shows the system knows when not to trust itself.

## 4. Checklist before printing
- [x] Every number on the poster comes from a committed file in `reports/tables/` (`tests/unit/reporting/test_poster.py` checks it).
- [x] Same model colours in every figure; units on every axis (mm/day).
- [x] Validation scheme stated in the Methods and in the caption of the main result.
- [x] Limitations section present.
- [ ] Readable from 1.5 m: print one A4 section at 100 % scale and test.
- [ ] Nothing left in yellow.
