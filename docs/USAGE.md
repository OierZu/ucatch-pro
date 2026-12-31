# Using U-CATCH PRO

## What it needs

| To use | You need |
|---|---|
| *Simulation & Results*, *Physical Modelling*, *Regionalisation & Hybrid*, *Data Management* | `data/processed/dataset_v1.parquet`, built once as `docs/DATA.md` explains |
| Maps | The CAMELS-ES shapefiles in `data/raw/` and `pip install -e ".[gis]"` |
| *Machine Learning* | Nothing else. It reads the tables in `reports/tables/` |

`ucatch --check` tells you which of these are missing.

## Simulating a catchment

Open *Simulation & Results*. There are two kinds of target:

- **A gauged catchment, treated as ungauged.** It leaves the training set together with any catchment
  nested with it, and its observed flow only scores the result.
- **A new catchment.** Type its descriptors and choose a daily CSV or Excel file with `date`, `precip_mm`,
  `tmean_c`, and either `pet_mm` or `tmin_c` and `tmax_c`. The first year is used as warm-up.

The first run calibrates the donor catchments and takes about a minute. After that it is around 15 seconds,
because the calibrations are kept in `models_store/`. Results can be exported to CSV, Excel or PDF, and the
warning travels with them.

The app uses the fixed settings of `experiments/exp02_soil_moisture.yaml`, so its scores match
`reports/tables/exp02_soil_moisture_metrics.csv`. The poster uses exp03 and exp04, where the settings are chosen
inside each fold. Tuning did not improve the results.

## Repeating the experiments

```bash
python scripts/build_dataset.py                                    # needs the CAMELS-ES files
python scripts/run_experiment.py experiments/exp03_tuned.yaml      # over an hour with 4 cores
python scripts/run_experiment.py experiments/exp04_svr_ann.yaml
python scripts/feature_importance.py
python scripts/make_figures.py
python scripts/make_poster.py
```
