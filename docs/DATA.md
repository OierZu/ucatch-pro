# Data

We use CAMELS-ES v1.1.0 (269 gauged catchments in Spain, October 1990 to September 2020, CC BY 4.0,
https://zenodo.org/records/15040948). Forcings are ERA5-Land, streamflow comes from the CEDEX gauging
yearbook, and everything is daily and in mm. The raw files are not in the repository. To rebuild the
dataset, unzip `CAMELS-ES_v110.zip` (403 MB) into `data/raw/camels_es/` and run:

```bash
python scripts/build_dataset.py
python scripts/run_experiment.py experiments/exp01_loco_rf_vs_scscn.yaml
```

## Which catchments

`data/catchments.csv` holds the 48 we work with. `scripts/select_catchments.py` starts from the 132
gauges in the Duero and Ebro and drops those with more than 10 % of missing flow in either period (74
left) and those with a reservoir upstream (49). Gauge 9322, Irurtzun, goes too because it
measures more water than the rain that falls on it. To study another region, run the script with other
`--basins`; nothing else has to change.

Nine of the 48 are nested, meaning one sits upstream of another. When one of them is the held-out
catchment, its relatives leave the training set as well. Otherwise Covarrubias would be "ungauged" while the
model trains on Salas de los Infantes, on the same river.

## Derived variables

PET is Hargreaves from daily temperature, since the ERA5-Land PET shipped with Caravan is biased high
(Clerc-Schwarzenbach et al., 2024). The aridity index is mean PET over mean rainfall.

The curve number is a proxy and probably our weakest input. We take forest, cropland, pasture and
urban fractions from HydroATLAS, count the rest as shrub, pick one soil group per catchment from its mean
clay and sand content, and read CN(II) from the TR-55 table. A real CN map would beat this.

## Elevation

*Catchment Setup* works with any DEM in GeoTIFF. For one of our catchments, this downloads the Copernicus model
(30 m) around it and leaves it in `data/raw/dem/`:

```bash
python scripts/get_dem.py camelses_2104
```

We compared the delineation with the CAMELS-ES outlines in three catchments, clicking where the river leaves the
outline. Outline and result share 98 % of their joint area in Erla, 97 % in Batea and 92 % in Villaverde, where
ours is 7 % smaller.

Slope needs care because it changes with the cell size. In Villaverde it goes from 21 % with cells of 30 m to 8 %
with cells of 500 m, and the models only know the HydroATLAS value. We average the DEM to 120 m, which gives
slopes 4 % higher than HydroATLAS in the median of 12 catchments (17 % in the worst one).

## EFAS as a reference

`q_efas_mm` is the flow simulated by EFASv5, and the experiment scores it as `efas_v5`. It is not an
ungauged prediction: EFAS was calibrated with gauges that may include ours, and it uses a different rainfall
product (EMO-1). Read it as what an operational system achieves, not as a rival under the same rules.
