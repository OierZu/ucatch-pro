# Demo for the defence

About five minutes. Two catchments carry the story: Villaverde de Arcayos, where the method works, and Batea,
where the app says not to trust it.

## Before you start

Do this on the laptop you will present with, not on the day.

1. Install with `pip install -e ".[gui,gis]"` and build the dataset (`docs/DATA.md`).
2. Run `ucatch --check`. It looks for the packages and the files, simulates Villaverde and compares the scores
   with the published ones. The first time it calibrates the donors and takes about a minute. It has to end with
   *Ready for the demo.*
3. Open the app with `ucatch`. In Dashboard, only *Project* may show an empty circle.
4. Export Villaverde to PDF and keep the file at hand, in case the laptop misbehaves.

## Script

| Time | Module | What to do | What to say |
|---|---|---|---|
| 0:00 | Dashboard | Leave it open while you introduce the problem | Most rivers have no gauge. We test on catchments that the models never saw |
| 0:30 | GIS Workspace | Colour by KGE of the hybrid model | 48 catchments in the Duero and the Ebro. It works well in some and fails in others |
| 1:15 | Regionalisation & Hybrid | Choose Villaverde (2104), then *Donors on the map* | Ten similar catchments lend their parameters. Similar does not mean close |
| 2:00 | Simulation & Results | Run Villaverde, choose Oct 2013 to Sep 2014 | The black line is the real gauge. The models did not use it |
| 3:00 | Simulation & Results | Run Batea (9177) | Red banner: it is lower and drier than the training catchments. The app says so before you trust the number |
| 4:00 | Machine Learning | KGE by model | Seven models and no clear winner. A physical model with five parameters gets as far as machine learning |
| 4:40 | Simulation & Results | Export to PDF | The reliability flag travels with the exported file |

While a simulation runs, explain the leave-one-catchment-out validation. That fills the 15 seconds.

## Questions to expect

**Does a green banner mean the result is right?** No. In exp02 the alert caught 5 of the 7 catchments where
Random Forest failed, and raised 10 false alarms.

**Why is the hybrid not better?** Its median KGE is 0.49 against 0.51 for the physical model and 0.46 for Random
Forest (exp03). With 48 catchments those differences are not significant.

**Can it train models from the interface?** Each simulation trains its models on the donors. The full comparison
takes over an hour, so it runs from a script and the app shows the stored results.

**What about a DEM?** Catchment Setup loads it, and a click on the river outlet gives the catchment and its rivers.
Area, elevation, slope and latitude go on to *Simulation & Results*. Curve number and forest fraction still have to
be typed. To show it live, run `python scripts/get_dem.py camelses_2104` beforehand, load
`data/raw/dem/camelses_2104.tif` and type the outlet, 42.6109 and -5.0394. It takes a few seconds and gives 422 km².
CAMELS-ES says 454, because its outline comes from a coarser map.
