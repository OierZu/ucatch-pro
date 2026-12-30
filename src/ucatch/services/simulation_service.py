
"""Simulation service for U-CATCH PRO.

Coordinates SCS-CN runoff generation, reservoir routing and evaluation.
"""

from typing import Any

import numpy as np
import pandas as pd

from ucatch.evaluation.metrics import evaluate
from ucatch.hydro.routing import linear_reservoir
from ucatch.hydro.scs_cn import runoff_series


class SimulationService:
    """Runs rainfall-runoff simulations for ungauged catchments."""

    def simulate(
        self,
        rainfall: pd.Series,
        curve_number: float,
        catchment_area_km2: float,
        routing_k_days: float = 1.5,
        initial_flow_mm: float = 0.0,
        ia_ratio: float = 0.2,
        dynamic_amc: bool = True,
    ) -> dict[str, Any]:
        """Generate runoff and route it through a linear reservoir."""

        if not isinstance(rainfall, pd.Series):
            raise TypeError("Rainfall must be a pandas Series.")

        if rainfall.empty:
            raise ValueError("Rainfall dataset is empty.")

        if not isinstance(rainfall.index, pd.DatetimeIndex):
            raise TypeError("Rainfall must have a DatetimeIndex.")

        if rainfall.index.has_duplicates:
            raise ValueError("Rainfall contains duplicate dates.")

        if rainfall.isna().any():
            raise ValueError("Rainfall contains missing values.")

        if not np.isfinite(rainfall.to_numpy(dtype=float)).all():
            raise ValueError("Rainfall contains invalid numerical values.")

        if (rainfall < 0).any():
            raise ValueError("Rainfall cannot contain negative values.")

        if not 0 < curve_number <= 100:
            raise ValueError("Curve Number must be between 0 and 100.")

        if catchment_area_km2 <= 0:
            raise ValueError("Catchment area must be greater than zero.")

        if routing_k_days <= 0:
            raise ValueError("Routing coefficient must be greater than zero.")

        if initial_flow_mm < 0:
            raise ValueError("Initial flow cannot be negative.")

        if not 0 <= ia_ratio <= 1:
            raise ValueError("Initial abstraction ratio must be between 0 and 1.")

        rainfall = rainfall.sort_index().astype(float)

        # Step 1: Generate direct runoff using SCS-CN.
        runoff = runoff_series(
            precip=rainfall,
            cn_ii=curve_number,
            ia_ratio=ia_ratio,
            dynamic_amc=dynamic_amc,
        )

        # Step 2: Route runoff through the linear reservoir.
        routed_runoff = linear_reservoir(
            inflow_mm=runoff,
            k_days=routing_k_days,
            q0_mm=initial_flow_mm,
        )

        # Step 3: Convert routed runoff depth (mm/day) to discharge (m3/s).
        seconds_per_day = 86400.0
        area_m2 = catchment_area_km2 * 1_000_000.0

        streamflow = (
            routed_runoff * area_m2 / 1000.0 / seconds_per_day
        )
        streamflow.name = "simulated_streamflow_m3s"

        results = pd.DataFrame(
            {
                "rainfall_mm": rainfall,
                "runoff_mm": runoff,
                "routed_runoff_mm": routed_runoff,
                "simulated_streamflow_m3s": streamflow,
            }
        )

        return {
            "results": results,
            "rainfall": rainfall,
            "runoff": runoff,
            "routed_runoff": routed_runoff,
            "streamflow": streamflow,
            "summary": {
                "catchment_area_km2": float(catchment_area_km2),
                "curve_number": float(curve_number),
                "total_rainfall_mm": float(rainfall.sum()),
                "total_runoff_mm": float(runoff.sum()),
                "mean_streamflow_m3s": float(streamflow.mean()),
                "maximum_streamflow_m3s": float(streamflow.max()),
                "simulation_steps": len(results),
            },
            "status": "completed",
        }

    def calculate_performance(
        self,
        observed: pd.Series,
        simulated: pd.Series,
    ) -> dict[str, float]:
        """Evaluate simulated discharge against observed discharge."""

        if not isinstance(observed, pd.Series):
            raise TypeError("Observed data must be a pandas Series.")

        if not isinstance(simulated, pd.Series):
            raise TypeError("Simulated data must be a pandas Series.")

        if observed.empty or simulated.empty:
            raise ValueError("Observed and simulated datasets cannot be empty.")

        return evaluate(observed, simulated)
