
"""Main application window for U-CATCH PRO."""

from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QHBoxLayout,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QWidget,
)

from ucatch.gui.viewmodels.app_context import AppContext
from ucatch.gui.viewmodels.catchment_setup_viewmodel import CatchmentSetupViewModel
from ucatch.gui.viewmodels.data_management_viewmodel import DataManagementViewModel
from ucatch.gui.viewmodels.gis_workspace_viewmodel import GISWorkspaceViewModel
from ucatch.gui.viewmodels.machine_learning_viewmodel import MachineLearningViewModel
from ucatch.gui.viewmodels.physical_modelling_viewmodel import PhysicalModellingViewModel
from ucatch.gui.viewmodels.regionalisation_viewmodel import RegionalisationViewModel
from ucatch.gui.viewmodels.results_viewmodel import ResultsViewModel
from ucatch.gui.views.catchment_setup_view import CatchmentSetupView
from ucatch.gui.views.dashboard_view import DashboardView
from ucatch.gui.views.data_management_view import DataManagementView
from ucatch.gui.views.gis_workspace_view import GISWorkspaceView
from ucatch.gui.views.machine_learning_view import MachineLearningView
from ucatch.gui.views.physical_modelling_view import PhysicalModellingView
from ucatch.gui.views.regionalisation_view import RegionalisationView
from ucatch.gui.views.results_view import ResultsView
from ucatch.project.project_file import create_project

MODULES = [
    "Dashboard",
    "Catchment Setup",
    "Data Management",
    "GIS Workspace",
    "Physical Modelling",
    "Machine Learning",
    "Regionalisation & Hybrid",
    "Simulation & Results",
]


class MainWindow(QMainWindow):
    """Main window coordinating all U-CATCH PRO modules."""

    def __init__(self):
        super().__init__()

        self.setWindowTitle("U-CATCH PRO")
        self.resize(1280, 800)

        self.settings = QSettings(
            "U-CATCH PRO",
            "U-CATCH PRO Desktop",
        )

        self.recent_projects = self.settings.value(
            "recent_projects", [], type=list
        )

        # Shared application context
        self.app_context = AppContext(self)

        # Navigation
        self.navigation = QListWidget()
        self.navigation.addItems(MODULES)
        self.navigation.setFixedWidth(220)

        self.navigation.setStyleSheet("""
            QListWidget {
                background-color: #102B50;
                color: white;
                border: none;
                font-size: 10pt;
                padding: 8px;
            }
            QListWidget::item {
                padding: 13px 8px;
                border-bottom: 1px solid #29466B;
            }
            QListWidget::item:selected {
                background-color: #244F80;
                color: white;
                border-left: 4px solid white;
            }
            QListWidget::item:hover {
                background-color: #1B3D68;
            }
        """)

        self.pages = QStackedWidget()

        # ViewModels
        self.catchment_vm = CatchmentSetupViewModel()
        self.data_management_vm = DataManagementViewModel()

        self.gis_vm = GISWorkspaceViewModel(
            app_context=self.app_context
        )

        self.physical_vm = PhysicalModellingViewModel(
            app_context=self.app_context
        )

        self.machine_learning_vm = MachineLearningViewModel(
            app_context=self.app_context
        )

        self.regionalisation_vm = RegionalisationViewModel(
            app_context=self.app_context
        )

        self.results_vm = ResultsViewModel(
            self.app_context
        )

        # Views
        self.dashboard = DashboardView()

        self.catchment_view = CatchmentSetupView(
            self.catchment_vm
        )

        self.data_management_view = DataManagementView(
            self.data_management_vm
        )

        self.gis_view = GISWorkspaceView(
            self.gis_vm
        )

        self.physical_view = PhysicalModellingView(
            self.physical_vm
        )

        self.machine_learning_view = MachineLearningView(
            self.machine_learning_vm
        )

        self.regionalisation_view = RegionalisationView(
            self.regionalisation_vm
        )

        self.results_view = ResultsView(
            self.results_vm
        )

        # Dashboard connections
        self.dashboard.create_project_requested.connect(
            self.create_project
        )

        self.dashboard.open_project_requested.connect(
            self.open_project
        )

        # Dataset sharing
        self.data_management_vm.dataset_changed.connect(
            self._on_dataset_changed
        )

        # Project sharing
        self.catchment_vm.project_loaded.connect(
            self._on_project_loaded
        )

        # Add all application pages
        self.module_views = {
            "Dashboard": self.dashboard,
            "Catchment Setup": self.catchment_view,
            "Data Management": self.data_management_view,
            "GIS Workspace": self.gis_view,
            "Physical Modelling": self.physical_view,
            "Machine Learning": self.machine_learning_view,
            "Regionalisation & Hybrid": self.regionalisation_view,
            "Simulation & Results": self.results_view,
        }

        for module in MODULES:
            self.pages.addWidget(self.module_views[module])

        self.navigation.currentRowChanged.connect(
            self.pages.setCurrentIndex
        )

        # Main layout
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self.navigation)
        layout.addWidget(self.pages, 1)

        self.setCentralWidget(central)

        self.navigation.setCurrentRow(0)

        self.dashboard.set_recent_projects(
            self.recent_projects
        )

    # --------------------------------------------------
    # Dataset management
    # --------------------------------------------------

    def _on_dataset_changed(
        self,
        data_type,
        dataset,
        report=None,
    ):
        """Share imported datasets with the other modules."""

        try:
            accepted_dataset = self.data_management_vm.get_dataset(
                data_type
            )
        except Exception:
            accepted_dataset = dataset

        if accepted_dataset is not None:
            self.app_context.set_dataset(
                data_type,
                accepted_dataset,
            )
        else:
            self.app_context.remove_dataset(data_type)

    # --------------------------------------------------
    # Project management
    # --------------------------------------------------

    def _on_project_loaded(self, project):
        self.app_context.set_project(project)

    def create_project(self, name, file_path):
        try:
            project = create_project(name)

            self.catchment_vm.project = project

            if not self.catchment_vm.save(file_path):
                QMessageBox.warning(
                    self,
                    "Project Not Saved",
                    "The project could not be saved.",
                )
                return

            if self.catchment_vm.open(file_path):
                self.app_context.set_project(
                    self.catchment_vm.project
                )

                self.add_recent_project(file_path)
                self.navigation.setCurrentRow(1)

                QMessageBox.information(
                    self,
                    "Project Created",
                    f"Project '{name}' was created and saved successfully.",
                )

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Project Creation Error",
                str(exc),
            )

    def open_project(self, file_path):
        path = Path(file_path)

        if not path.is_file():
            QMessageBox.warning(
                self,
                "Project Not Found",
                f"Cannot find project:\n{path}",
            )
            self.remove_recent_project(str(path))
            return

        try:
            if self.catchment_vm.open(str(path)):
                self.app_context.set_project(
                    self.catchment_vm.project
                )

                self.add_recent_project(str(path))
                self.navigation.setCurrentRow(1)

            else:
                QMessageBox.warning(
                    self,
                    "Cannot Open Project",
                    "The selected project could not be opened.\n"
                    "Please check that it is a valid U-CATCH PRO file.",
                )

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Project Opening Error",
                str(exc),
            )

    # --------------------------------------------------
    # Recent projects
    # --------------------------------------------------

    def add_recent_project(self, path):
        path = str(Path(path).resolve())

        self.recent_projects = [
            item for item in self.recent_projects
            if item != path
        ]

        self.recent_projects.insert(0, path)
        self.recent_projects = self.recent_projects[:10]

        self.settings.setValue(
            "recent_projects",
            self.recent_projects,
        )

        self.dashboard.set_recent_projects(
            self.recent_projects
        )

    def remove_recent_project(self, path):
        self.recent_projects = [
            item for item in self.recent_projects
            if item != path
        ]

        self.settings.setValue(
            "recent_projects",
            self.recent_projects,
        )

        self.dashboard.set_recent_projects(
            self.recent_projects
        )
