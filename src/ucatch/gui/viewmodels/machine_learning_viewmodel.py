"""Machine Learning ViewModel: the published comparison of the models."""

from __future__ import annotations

from ucatch.gui.viewmodels.module_viewmodel import ModuleViewModel
from ucatch.reporting import plots

METRICS = ("KGE", "NSE")
CHARTS = {**{m: f"{m} by model" for m in METRICS}, "importance": "What the hybrid model uses"}
CAPTIONS = {
    "importance": "Loss of R2 when one input of the hybrid SCS-CN + RF is shuffled.",
}


class MachineLearningViewModel(ModuleViewModel):
    def _load(self) -> None:
        results = self.workspace.loco_results
        table = plots.metrics_summary_table(results)
        order = results.groupby("model")["KGE"].median().sort_values(ascending=False).index
        self.table_changed.emit(table.loc[order].rename(index=plots.model_label))
        self.show_chart("KGE")

    def show_chart(self, chart: str) -> None:
        with self.reported():
            if chart in METRICS:
                self.figure_changed.emit(plots.metric_boxplot(self.workspace.loco_results, chart))
            else:
                self.figure_changed.emit(plots.feature_importance(self.workspace.importances))
            self.message.emit("info", CAPTIONS.get(
                chart, "Stored results of exp03 and exp04, median [quartiles]. Every score comes from a "
                       "catchment and a period that the model never saw. EFAS is an outside reference."))
