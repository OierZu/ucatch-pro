# U-CATCH PRO

Streamflow estimation in ungauged catchments: SCS-CN + linear reservoir, machine learning
(RF, XGBoost, SVR, ANN), regionalisation and hybrid physical-ML models, validated with
Leave-One-Catchment-Out.

## Installation

```bash
# Linux/macOS (without GIS)
python -m venv .venv && source .venv/bin/activate
pip install -e ".[gui,dev]"

# Windows with GIS (recommended)
conda env create -f environment.yml
conda activate ucatch
pip install -e ".[gui,dev]"
```

## Usage

```bash
ucatch                     # launch the GUI
ucatch --check             # is everything in place? Simulates one catchment and compares its scores
pytest                     # tests (no real data required)
lint-imports               # check that nobody breaks the layers
python scripts/build_dataset.py       # needs the CAMELS-ES files, see docs/DATA.md
python scripts/run_experiment.py experiments/exp01_loco_rf_vs_scscn.yaml
```

### Simulating a catchment

Open *Simulation & Results* in the app. It needs `data/processed/dataset_v1.parquet`, so run
`scripts/build_dataset.py` once before. There are two kinds of target:

- **A gauged catchment, treated as ungauged.** It leaves the training set together with any catchment
  nested with it, and its observed flow only scores the result. The numbers match `reports/tables/`.
- **A new catchment.** Type its descriptors and choose a daily CSV or Excel file with `date`, `precip_mm`,
  `tmean_c`, and either `pet_mm` or `tmin_c` and `tmax_c`. The first year is used as warm-up.

The first run calibrates the donor catchments and takes about a minute. After that it is around 15 seconds,
because the calibrations are kept in `models_store/`. Results can be exported to CSV, Excel or PDF.

The other modules need less. The map uses the CAMELS-ES shapefiles in `data/raw/` and `pip install -e ".[gis]"`,
and Machine Learning only reads `reports/tables/`. A walkthrough for the defence is in `docs/DEMO.md`.

Architecture: `docs/ARCHITECTURE.md` · Roadmap: `docs/ROADMAP.md` · Poster: `reports/poster/`, plan in `docs/POSTER.md` · Workflow: `CONTRIBUTING.md`.
