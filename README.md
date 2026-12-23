# U-CATCH PRO

Streamflow estimation in ungauged catchments: SCS-CN + linear reservoir, machine learning
(RF, XGBoost, SVR, ANN, LSTM), regionalisation and hybrid physical-ML models, validated with
Leave-One-Catchment-Out.

## Installation

```bash
# Linux/macOS (without GIS)
python -m venv .venv && source .venv/bin/activate
pip install -e ".[gui,dev]"

# Windows with GIS (recommended)
conda env create -f environment.yml
conda activate ucatch
pip install -e ".[gui,dl,pdf,dev]"
```

## Usage

```bash
ucatch                     # launch the GUI
pytest                     # tests (no real data required)
lint-imports               # check that nobody breaks the layers
python scripts/build_dataset.py       # needs the CAMELS-ES files, see docs/DATA.md
python scripts/run_experiment.py experiments/exp01_loco_rf_vs_scscn.yaml
```

Architecture and rules: see `docs/ARCHITECTURE.md`. Contribution workflow: see `CONTRIBUTING.md`.
