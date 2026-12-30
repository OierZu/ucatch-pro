
from __future__ import annotations

from typing import Any

import pandas as pd
from matplotlib.figure import Figure
from PySide6.QtCore import QObject, Signal

from ucatch.reporting import plots


class ResultsViewModel(QObject):
    """Manages simulation results, performance metrics and visualisations."""

    figure_changed = Signal(object)
    metrics_changed = Signal(object)
    reliability_changed = Signal(str, str)
    status_changed = Signal(str, str)
    results_changed = Signal(object)

    def __init__(
        self,
        app_context: Any = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)

        self.app_context = app_context
        self._results: list = []
        self._observed: pd.Series | None = None
        self._simulation_output: Any = None
        self._validation_results: Any = None
        self._figure: Figure | None = None
        self._metrics: pd.DataFrame = pd.DataFrame()

        if self.app_context is not None:
            self.app_context.simulation_results_changed.connect(
                self._on_simulation_results_changed
            )
            self.app_context.validation_results_changed.connect(
                self._on_validation_results_changed
            )

    def _on_simulation_results_changed(self, results: Any) -> None:
        self.set_simulation_output(results)

    def _on_validation_results_changed(self, results: Any) -> None:
        self._validation_results = results

        if results is not None:
            self.status_changed.emit(
                "success",
                "Validation results received.",
            )

    def set_results(
        self,
        results: list,
        observed: pd.Series | None = None,
    ) -> None:
        """Set model results and generate the hydrograph and metrics."""
        try:
            self._results = list(results)
            self._observed = observed

            figure = plots.hydrograph(
                self._results,
                observed=self._observed,
            )

            self._figure = figure
            self.figure_changed.emit(figure)

            metric_rows = []

            for result in self._results:
                metrics = getattr(result, "metrics", None)

                if isinstance(metrics, dict):
                    metric_rows.append(metrics)
                elif metrics is not None:
                    metric_rows.append(vars(metrics))

            self._metrics = pd.DataFrame(metric_rows)
            self.metrics_changed.emit(self._metrics)

            self._emit_reliability()

            self.status_changed.emit(
                "success",
                "Results loaded successfully.",
            )

        except Exception as exc:
            self.status_changed.emit("error", str(exc))

    def set_simulation_output(self, output: Any) -> None:
        """Load results produced by the physical modelling module."""
        self._simulation_output = output
        self.results_changed.emit(output)

        if output is None:
            self._metrics = pd.DataFrame()
            self.metrics_changed.emit(self._metrics)
            self.figure_changed.emit(None)
            self._figure = None
            return

        if not isinstance(output, dict):
            self.status_changed.emit(
                "error",
                "Invalid simulation output.",
            )
            return

        summary = output.get("summary", {})
        streamflow = output.get("streamflow")

        if streamflow is None:
            results = output.get("results")

            if isinstance(results, pd.DataFrame):
                column = "simulated_streamflow_m3s"

                if column in results.columns:
                    streamflow = results[column]

        self._metrics = pd.DataFrame([summary])
        self.metrics_changed.emit(self._metrics)

        if isinstance(streamflow, pd.Series):
            figure = plots.hydrograph(
                streamflow,
                observed=self._observed,
            )

            self._figure = figure
            self.figure_changed.emit(figure)

        self.status_changed.emit(
            "success",
            "Simulation results loaded.",
        )

    def set_observed_data(self, observed: pd.Series) -> None:
        """Set observed streamflow for comparison."""
        if not isinstance(observed, pd.Series):
            raise TypeError("Observed data must be a pandas Series.")

        self._observed = observed

        if self._simulation_output is not None:
            self.set_simulation_output(self._simulation_output)

    def show_hydrograph(self) -> Figure | None:
        """Display the hydrograph for the current results."""
        try:
            if isinstance(self._simulation_output, dict):
                streamflow = self._simulation_output.get("streamflow")

                if streamflow is None:
                    results = self._simulation_output.get("results")

                    if isinstance(results, pd.DataFrame):
                        streamflow = results.get(
                            "simulated_streamflow_m3s"
                        )

                if isinstance(streamflow, pd.Series):
                    figure = plots.hydrograph(
                        streamflow,
                        observed=self._observed,
                    )

                    self._figure = figure
                    self.figure_changed.emit(figure)
                    return figure

            if not self._results:
                raise ValueError(
                    "No simulation results are available."
                )

            figure = plots.hydrograph(
                self._results,
                observed=self._observed,
            )

            self._figure = figure
            self.figure_changed.emit(figure)
            return figure

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def show_fdc(self) -> Figure | None:
        """Generate and display the flow-duration curve."""
        try:
            if isinstance(self._simulation_output, dict):
                streamflow = self._simulation_output.get("streamflow")

                if streamflow is None:
                    results = self._simulation_output.get("results")

                    if isinstance(results, pd.DataFrame):
                        streamflow = results.get(
                            "simulated_streamflow_m3s"
                        )

                if isinstance(streamflow, pd.Series):
                    figure = plots.fdc_plot(streamflow)

                    self._figure = figure
                    self.figure_changed.emit(figure)
                    return figure

            if not self._results:
                raise ValueError(
                    "No simulation results are available."
                )

            figure = plots.fdc_plot(self._results[-1])
            self._figure = figure
            self.figure_changed.emit(figure)
            return figure

        except Exception as exc:
            self.status_changed.emit("error", str(exc))
            return None

    def _emit_reliability(self) -> None:
        """Report reliability information from model results."""
        for result in reversed(self._results):
            reliability = getattr(result, "reliability", None)

            if reliability is not None:
                level = getattr(reliability, "value", str(reliability))

                self.reliability_changed.emit(
                    str(level),
                    "Model reliability assessment.",
                )
                return

    def get_metrics(self) -> pd.DataFrame:
        return self._metrics.copy()

    def get_current_figure(self) -> Figure | None:
        return self._figure

    def clear_results(self) -> None:
        self._results.clear()
        self._observed = None
        self._simulation_output = None
        self._validation_results = None
        self._figure = None
        self._metrics = pd.DataFrame()

        self.figure_changed.emit(None)
        self.metrics_changed.emit(self._metrics)
        self.results_changed.emit(None)

        self.status_changed.emit(
            "success",
            "Results cleared.",
        )
