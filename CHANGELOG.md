# Changelog

## 1.0.0 (31 December 2026)

First complete version, the one we present.

- Desktop app with eight modules. *Simulation & Results* simulates any catchment as if it had no gauge, warns when
  the result is risky and exports it to CSV, Excel or PDF.
- Continuous SCS-CN with soil moisture and baseflow, with its parameters borrowed from similar catchments.
- Random Forest, XGBoost, SVR, a neural network and two hybrids that also read the flow of the physical model.
- Comparison of all of them on 48 CAMELS-ES catchments of the Duero and Ebro, leaving out the catchment and the
  test years. Tables in `reports/tables`.
- A2 poster in `reports/poster`.
- `ucatch --check`, to know if a computer is ready for the demo.
- Delineation of a catchment and its river network from a DEM, with a click on the outlet, in *Catchment Setup*.
  Its area, elevation, slope and latitude fill the simulation form.

Not included: LSTM, and downloads from CHIRPS, ERA5 or NASA POWER.
