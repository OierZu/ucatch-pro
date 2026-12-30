
"""Machine Learning interface for U-CATCH PRO."""

from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.viewmodels.machine_learning_viewmodel import (
    MachineLearningViewModel,
)


class MachineLearningView(QWidget):
    """Train and manage transferable streamflow prediction models."""

    def __init__(self, vm: MachineLearningViewModel):
        super().__init__()

        self.vm = vm

        self.setStyleSheet("""
            QWidget {
                background-color: white;
                color: #202020;
                font-family: Segoe UI;
                font-size: 10pt;
            }

            QLabel#heading {
                background-color: #102B50;
                color: white;
                font-size: 18pt;
                font-weight: bold;
                padding: 12px;
            }

            QLabel#section {
                color: #102B50;
                font-size: 12pt;
                font-weight: bold;
            }

            QFrame#panel {
                background-color: #F3F6FA;
                border: 1px solid #C5D2E2;
                border-radius: 5px;
                padding: 8px;
            }

            QComboBox, QLineEdit {
                background-color: white;
                padding: 6px;
                border: 1px solid #B8C7D9;
            }

            QPushButton {
                background-color: #102B50;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 9px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #244F80;
            }

            QPushButton:disabled {
                background-color: #9BA9B9;
            }

            QTableWidget {
                background-color: white;
                border: 1px solid #C5D2E2;
                gridline-color: #D5DCE5;
            }

            QHeaderView::section {
                background-color: #DCE8F5;
                color: #102B50;
                font-weight: bold;
                padding: 7px;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(10)

        heading = QLabel("MACHINE LEARNING")
        heading.setObjectName("heading")
        root.addWidget(heading)

        description = QLabel(
            "Train machine learning models using gauged donor "
            "catchments and apply trained models to streamflow "
            "prediction in ungauged catchments."
        )
        description.setWordWrap(True)
        root.addWidget(description)

        self.data_label = QLabel()
        self.data_label.setWordWrap(True)
        root.addWidget(self.data_label)

        configuration = QFrame()
        configuration.setObjectName("panel")
        config_layout = QVBoxLayout(configuration)

        config_heading = QLabel("Model Configuration")
        config_heading.setObjectName("section")
        config_layout.addWidget(config_heading)

        config_layout.addWidget(QLabel("Machine Learning Algorithm"))

        self.model_combo = QComboBox()
        config_layout.addWidget(self.model_combo)

        config_layout.addWidget(
            QLabel("Dynamic Features (comma-separated)")
        )

        self.dynamic_features = QLineEdit()
        self.dynamic_features.setPlaceholderText(
            "e.g. rainfall, pet, temperature"
        )
        config_layout.addWidget(self.dynamic_features)

        config_layout.addWidget(
            QLabel("Static Features (comma-separated)")
        )

        self.static_features = QLineEdit()
        self.static_features.setPlaceholderText(
            "e.g. area_km2, mean_elev_m, mean_slope_pct, cn_mean"
        )
        self.static_features.setText(
            "area_km2, mean_elev_m, mean_slope_pct, cn_mean"
        )
        config_layout.addWidget(self.static_features)

        root.addWidget(configuration)

        actions = QHBoxLayout()

        self.train_button = QPushButton("Train Model")
        self.refresh_button = QPushButton("Refresh Catchments")
        self.clear_button = QPushButton("Clear Models")

        actions.addWidget(self.train_button)
        actions.addWidget(self.refresh_button)
        actions.addWidget(self.clear_button)

        root.addLayout(actions)

        prediction_panel = QFrame()
        prediction_panel.setObjectName("panel")
        prediction_layout = QVBoxLayout(prediction_panel)

        prediction_heading = QLabel("Streamflow Prediction")
        prediction_heading.setObjectName("section")
        prediction_layout.addWidget(prediction_heading)

        prediction_layout.addWidget(
            QLabel("Select a catchment for prediction")
        )

        self.catchment_combo = QComboBox()
        prediction_layout.addWidget(self.catchment_combo)

        self.predict_button = QPushButton("Predict Streamflow")
        prediction_layout.addWidget(self.predict_button)

        root.addWidget(prediction_panel)

        registry_heading = QLabel("Trained Models")
        registry_heading.setObjectName("section")
        root.addWidget(registry_heading)

        self.model_table = QTableWidget()
        self.model_table.setColumnCount(3)
        self.model_table.setHorizontalHeaderLabels([
            "Model",
            "Status",
            "Details",
        ])
        self.model_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.model_table.horizontalHeader().setStretchLastSection(True)

        root.addWidget(self.model_table, stretch=1)

        self.status_label = QLabel("Machine Learning workspace ready.")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("""
            background-color: #DCE8F5;
            color: #102B50;
            padding: 9px;
            font-weight: bold;
        """)
        root.addWidget(self.status_label)

        self.train_button.clicked.connect(self.train_model)
        self.refresh_button.clicked.connect(self.refresh_catchments)
        self.clear_button.clicked.connect(self.clear_models)
        self.predict_button.clicked.connect(self.predict_streamflow)

        self.vm.status_changed.connect(self.show_status)
        self.vm.models_changed.connect(self.refresh_model_table)
        self.vm.training_completed.connect(self.on_training_completed)
        self.vm.prediction_completed.connect(self.on_prediction_completed)
        self.vm.validation_completed.connect(self.on_validation_completed)

        self.populate_models()
        self.refresh_catchments()
        self.refresh_model_table()
        self.refresh_data_status()

    def populate_models(self):
        self.model_combo.clear()

        models = getattr(self.vm, "available_models", [])

        if callable(models):
            models = models()

        names = (
            list(models.keys())
            if isinstance(models, dict)
            else list(models)
        )

        for name in names:
            self.model_combo.addItem(str(name))

        if not names:
            self.model_combo.addItems([
                "random_forest",
                "xgboost",
                "svr",
            ])

    def get_catchments(self):
        context = getattr(self.vm, "app_context", None)

        if context is None:
            return []

        catchments = getattr(context, "catchments", []) or []

        if isinstance(catchments, dict):
            return list(catchments.values())

        return list(catchments)

    def refresh_catchments(self):
        catchments = self.get_catchments()

        self.catchment_combo.clear()

        for catchment in catchments:
            catchment_id = getattr(
                catchment,
                "catchment_id",
                "Unknown",
            )
            name = getattr(catchment, "name", catchment_id)

            self.catchment_combo.addItem(
                f"{name} ({catchment_id})",
                catchment,
            )

        self.refresh_data_status()

    def refresh_data_status(self):
        catchments = self.get_catchments()

        gauged = [
            catchment
            for catchment in catchments
            if getattr(catchment, "is_gauged", False)
        ]

        self.data_label.setText(
            f"Catchments registered: {len(catchments)} | "
            f"Gauged catchments available for training: {len(gauged)}"
        )

    @staticmethod
    def parse_features(text):
        return [
            feature.strip()
            for feature in text.split(",")
            if feature.strip()
        ]

    def train_model(self):
        model_name = self.model_combo.currentText()

        if not model_name:
            QMessageBox.warning(
                self,
                "Model Required",
                "Select a machine learning algorithm.",
            )
            return

        catchments = [
            catchment
            for catchment in self.get_catchments()
            if getattr(catchment, "is_gauged", False)
        ]

        if not catchments:
            QMessageBox.warning(
                self,
                "Training Data Required",
                "No gauged donor catchments are available. "
                "Register gauged catchments before training a model.",
            )
            return

        dynamic = self.parse_features(
            self.dynamic_features.text()
        )

        static = self.parse_features(
            self.static_features.text()
        )

        if not dynamic and not static:
            QMessageBox.warning(
                self,
                "Features Required",
                "Specify at least one dynamic or static feature.",
            )
            return

        try:
            self.train_button.setEnabled(False)

            self.vm.train_model(
                model_name=model_name,
                catchments=catchments,
                dynamic_features=dynamic,
                static_features=static,
                random_state=42,
            )

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Training Error",
                str(exc),
            )

        finally:
            self.train_button.setEnabled(True)

    def predict_streamflow(self):
        model_name = self.model_combo.currentText()
        catchment = self.catchment_combo.currentData()

        if catchment is None:
            QMessageBox.warning(
                self,
                "Catchment Required",
                "Select a catchment for prediction.",
            )
            return

        trained_models = self.vm.get_trained_models()

        if not trained_models:
            QMessageBox.warning(
                self,
                "No Trained Model",
                "Train a machine learning model before prediction.",
            )
            return

        if isinstance(trained_models, dict):
            model_names = list(trained_models.keys())
        else:
            model_names = [
                str(getattr(
                    model,
                    "model_name",
                    getattr(model, "name", model),
                ))
                for model in trained_models
            ]

        if model_name not in model_names:
            model_name = model_names[0]

        try:
            self.vm.select_model(model_name)
            self.vm.predict(catchment, model_name)

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Prediction Error",
                str(exc),
            )

    def refresh_model_table(self, *_):
        models = self.vm.get_trained_models()

        self.model_table.setRowCount(0)

        if isinstance(models, dict):
            model_names = list(models.keys())
        elif isinstance(models, (list, tuple, set)):
            model_names = [
                str(getattr(
                    model,
                    "model_name",
                    getattr(model, "name", model),
                ))
                for model in models
            ]
        else:
            model_names = []

        context = getattr(self.vm, "app_context", None)
        metadata_store = getattr(
            context,
            "model_metadata",
            {},
        )

        if not isinstance(metadata_store, dict):
            metadata_store = {}

        for name in model_names:
            row = self.model_table.rowCount()
            self.model_table.insertRow(row)

            metadata = metadata_store.get(name, {})
            details = str(metadata) if metadata else "Trained model"

            values = [
                str(name),
                "Available",
                details,
            ]

            for column, value in enumerate(values):
                self.model_table.setItem(
                    row,
                    column,
                    QTableWidgetItem(value),
                )

        self.model_table.resizeColumnsToContents()

    def on_training_completed(self, result):
        self.refresh_model_table()

    def on_prediction_completed(self, result):
        QMessageBox.information(
            self,
            "Prediction Completed",
            "Streamflow prediction has completed successfully.",
        )

    def on_validation_completed(self, results):
        self.show_status(
            "success",
            "Model validation completed.",
        )

    def clear_models(self):
        answer = QMessageBox.question(
            self,
            "Clear Models",
            "Are you sure you want to clear all trained models?",
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.vm.clear_models()
        self.refresh_model_table()

    def show_status(self, level, message):
        colors = {
            "success": "#16823B",
            "error": "#B00020",
            "warning": "#A65B00",
            "info": "#102B50",
        }

        color = colors.get(level, "#102B50")

        self.status_label.setStyleSheet(
            f"background-color: #DCE8F5;"
            f"color: {color};"
            "padding: 9px;"
            "font-weight: bold;"
        )

        self.status_label.setText(message)
