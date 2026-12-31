"""Everything one simulation produced, ready to be plotted, shown or exported."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ucatch.core.entities import Catchment, Reliability, SimulationResult
from ucatch.core.units import mm_day_to_m3s
from ucatch.evaluation.fdc import flow_duration_curve


@dataclass
class SimulationRun:
    """Results of one target catchment. All series cover the scored period, without the warm-up."""

    target: Catchment
    results: list[SimulationResult]
    precip_mm: pd.Series
    observed_q_mm: pd.Series | None = None
    reliability: Reliability = Reliability.OK
    reasons: list[str] = field(default_factory=list)   # why the flag was raised
    notes: list[str] = field(default_factory=list)
    training_summary: str = ""

    @property
    def simulated(self) -> dict[str, pd.Series]:
        return {r.model_name: r.simulated_q_mm for r in self.results}

    def metrics_table(self) -> pd.DataFrame:
        """One row per model: the scores, if there is observed flow, plus mean flow and Q95.

        Q95 is the low flow exceeded 95 % of the days.
        """
        area = self.target.descriptors.area_km2
        rows = {}
        for r in self.results:
            q = r.simulated_q_mm
            rows[r.model_name] = {
                **r.metrics,
                "Mean (m3/s)": mm_day_to_m3s(q.mean(), area),
                "Q95 (m3/s)": mm_day_to_m3s(q.quantile(0.05), area),
            }
        return pd.DataFrame(rows).T

    def daily_table(self) -> pd.DataFrame:
        """Daily flows in mm/day and m3/s, with the reliability flag on every row."""
        area = self.target.descriptors.area_km2
        flows = dict(self.simulated)
        if self.observed_q_mm is not None:
            flows = {"observed": self.observed_q_mm, **flows}
        table = pd.DataFrame({"precip_mm": self.precip_mm})
        for name, q in flows.items():
            table[f"{name}_mm_day"] = q
        for name, q in flows.items():
            table[f"{name}_m3s"] = mm_day_to_m3s(q, area)
        table["reliability"] = self.reliability.value
        return table.rename_axis("date")

    def fdc_table(self) -> pd.DataFrame:
        """Flow (mm/day) at each whole percent of exceedance."""
        flows = dict(self.simulated)
        if self.observed_q_mm is not None:
            flows = {"observed": self.observed_q_mm, **flows}
        percent = np.arange(1, 100)
        columns = {}
        for name, q in flows.items():
            curve = flow_duration_curve(q)
            columns[name] = np.interp(percent, curve["exceedance_pct"], curve["q"])
        return pd.DataFrame(columns, index=percent).rename_axis("exceedance_pct")

    def summary_table(self) -> pd.DataFrame:
        """Inputs, period and reliability as a two-column table."""
        index = self.precip_mm.index
        rows = {"catchment": self.target.name, "catchment_id": self.target.catchment_id,
                **{k: round(v, 4) for k, v in self.target.descriptors.as_dict().items()},
                "first_day": f"{index[0]:%Y-%m-%d}", "last_day": f"{index[-1]:%Y-%m-%d}",
                "training": self.training_summary, "reliability": self.reliability.value}
        rows |= {f"reason_{i}": text for i, text in enumerate(self.reasons, 1)}
        rows |= {f"note_{i}": text for i, text in enumerate(self.notes, 1)}
        return pd.DataFrame({"value": rows}).rename_axis("field")
