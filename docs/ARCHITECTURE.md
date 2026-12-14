# U-CATCH PRO Architecture

## 1. Principle
**MVVM with a service layer.** All computation (hydrology, GIS, ML) is pure Python, testable
without the GUI and runnable from scripts. PySide6 is only a "skin" that calls services.

```
View (QtWidgets)  ->  ViewModel (QtCore.Signal, no widgets)  ->  services/  ->  domain engines  ->  core/
```

## 2. Packages in `src/ucatch/`

| Package | Responsibility | May import | App module |
|---|---|---|---|
| `core/` | Entities (`Catchment`, `SimulationResult`), `StreamflowModel` (Protocol), exceptions, units | stdlib, numpy, pandas only | all |
| `evaluation/` | NSE, KGE, RMSE, MAE, PBIAS, R2, FDC | core | Simulation & Results |
| `hydro/` | SCS-CN (dynamic AMC), linear reservoir, PET, calibration | core, evaluation | Physical Modelling |
| `gis/` | Delineation (DEM), descriptors, raster/vector I/O. GDAL imported lazily | core | Catchment Setup, GIS Workspace |
| `data/` | CSV/Excel readers, CHIRPS/ERA5/NASA POWER, quality control, long-format dataset | core | Data Management |
| `ml/` | Causal features, models (RF, XGB, SVR, ANN, LSTM), registry, **LOCO/temporal splits** | core, evaluation | Machine Learning |
| `regional/` | Donors, parameter transfer, physical+ML hybrids, **applicability domain** | hydro, ml, core | Regionalisation & Hybrid |
| `reporting/` | Matplotlib figures (no Qt) and CSV/Excel/PDF export | evaluation, core | Simulation & Results |
| `project/` | Versioned `.ucp` project format | core | Dashboard |
| `services/` | Use cases: run LOCO, simulate an ungauged catchment, open a project | everything above | all |
| `gui/` | `views/`, `viewmodels/`, `widgets/`, `workers.py` (QThreadPool) | services, reporting, core | all |

## 3. Dependency rules (enforced by `lint-imports`)
1. **Layers** (top to bottom; imports only go downwards):
   `gui > services > reporting|project > regional > ml|hydro|gis|data > evaluation > core`.
2. **Only `gui/` imports PySide6.** An `import PySide6` in `ml/` breaks CI.
3. **`hydro`, `ml`, `gis` and `data` are independent of each other.** Whatever combines them (hybrids,
   regionalisation) lives in `regional/`; whatever orchestrates them lives in `services/`.
4. **Figures are built in `reporting/plots.py`** and return a `Figure`. The GUI shows them through
   `MplCanvas`; `scripts/make_figures.py` exports them for the poster. One codebase, two outputs.
5. **Long-running work stays off the GUI thread**: `ServiceWorker(fn)` with `progress/finished/failed` signals.

## 4. Anti-leakage rules (ML)
- The split (`ml/validation/splits.py`) is decided **before** scaling, building aggregated features or tuning.
- The scaler lives inside the sklearn `Pipeline`: it is fitted on the fold's training catchments only.
- `run_cross_validation` passes the test catchment to the model **without observed streamflow**.
- Main scheme: `loco_temporal` (unseen catchment **and** later period). Overlapping periods raise `DataLeakageError`.
- Hyperparameters: nested group CV (`GroupKFold` over training catchments), never on the test catchment.
- Target in **mm/day** (flow / area): otherwise models learn catchment size, not hydrology.

## 5. Suggested team split (4 people)
| Member | Packages | First deliverable |
|---|---|---|
| A - GUI and integration | `gui/`, `services/`, `project/` | Navigation + results view with synthetic data |
| B - Data and GIS | `data/`, `gis/` | Long-format dataset of N catchments in `data/processed/` + descriptors |
| C - Physical model and regionalisation | `hydro/`, `regional/` (donors, transfer, applicability) | Regional SCS-CN evaluated with LOCO |
| D - ML and evaluation | `ml/`, `evaluation/`, `reporting/`, `scripts/` | RF/XGB under LOCO + poster figures |

Hybrid (`regional/hybrid.py`): C + D. The contract between members is `core/entities.py` +
`core/protocols.py`: freeze it in week 1 and change it only through a PR reviewed by everyone.

## 6. Workflow
- One branch per task (`feat/hydro-calibration`), PR to `main`, green CI required (ruff + lint-imports + pytest).
- Tests use synthetic catchments (`tests/conftest.py`), so nobody is blocked waiting for real data.
