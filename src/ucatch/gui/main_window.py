
"""Main application window for U-CATCH PRO."""

from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ucatch.gui.viewmodels.catchment_setup_viewmodel import (
    CatchmentSetupViewModel,
)
from ucatch.gui.viewmodels.dashboard_viewmodel import DashboardViewModel
from ucatch.gui.viewmodels.data_management_viewmodel import DataManagementViewModel
from ucatch.gui.viewmodels.gis_workspace_viewmodel import GisWorkspaceViewModel
from ucatch.gui.viewmodels.machine_learning_viewmodel import MachineLearningViewModel
from ucatch.gui.viewmodels.physical_modelling_viewmodel import PhysicalModellingViewModel
from ucatch.gui.viewmodels.regionalisation_viewmodel import RegionalisationViewModel
from ucatch.gui.viewmodels.results_viewmodel import PROJECT_ROOT, ResultsViewModel
from ucatch.gui.views.catchment_setup_view import CatchmentSetupView
from ucatch.gui.views.dashboard_view import DashboardView
from ucatch.gui.views.data_management_view import DataManagementView
from ucatch.gui.views.gis_workspace_view import GisWorkspaceView
from ucatch.gui.views.machine_learning_view import MachineLearningView
from ucatch.gui.views.physical_modelling_view import PhysicalModellingView
from ucatch.gui.views.regionalisation_view import RegionalisationView
from ucatch.gui.views.results_view import ResultsView
from ucatch.services.workspace_service import WorkspaceService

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

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "U-CATCH PRO - Ungauged Catchment Modelling Platform"
        )
        self.resize(1450, 900)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #E5EDF7;
            }

            QWidget {
                font-family: Segoe UI;
                font-size: 10pt;
                color: #000000;
            }

            QFrame#sidebar {
                background-color: #E7EDF5;
                border-right: 1px solid #9DB5D3;
            }

            QLabel#app_title {
                background-color: #B8D5F5;
                color: #17365D;
                font-size: 19pt;
                font-weight: bold;
                padding: 18px 12px;
                border-bottom: 1px solid #8BAED8;
            }

            QLabel#sidebar_heading {
                color: #17365D;
                font-size: 9pt;
                font-weight: bold;
                padding: 14px 12px 6px 12px;
            }

            QListWidget {
                background-color: #E7EDF5;
                border: none;
                outline: none;
                padding: 5px;
                color: #000000;
            }

            QListWidget::item {
                padding: 13px 10px;
                margin: 2px 3px;
                border-radius: 3px;
                color: #000000;
            }

            QListWidget::item:hover {
                background-color: #C6DDF7;
            }

            QListWidget::item:selected {
                background-color: #2675D8;
                color: #FFFFFF;
                font-weight: bold;
            }

            QStackedWidget {
                background-color: #FFFFFF;
                border: 1px solid #AABDD5;
            }

            QPushButton {
                color: #000000;
                background-color: #D3E5FA;
                border: 1px solid #8BAED8;
                border-radius: 3px;
                padding: 8px 14px;
                min-height: 24px;
            }

            QPushButton:hover {
                background-color: #B8D5F5;
                border: 1px solid #2675D8;
            }

            QPushButton:pressed {
                background-color: #A7C9F0;
            }

            QGroupBox {
                color: #17365D;
                background-color: #FFFFFF;
                border: 1px solid #AABDD5;
                margin-top: 12px;
                padding: 12px;
                font-weight: bold;
            }

            QLineEdit, QDoubleSpinBox, QComboBox {
                background-color: #FFFFFF;
                color: #000000;
                border: 1px solid #8FA8C8;
                padding: 6px;
            }
        """)

        central = QWidget()
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(235)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        app_title = QLabel("U-CATCH PRO")
        app_title.setObjectName("app_title")
        sidebar_layout.addWidget(app_title)

        heading = QLabel("WORKSPACE MODULES")
        heading.setObjectName("sidebar_heading")
        sidebar_layout.addWidget(heading)

        self._nav = QListWidget()
        self._nav.addItems(MODULES)
        sidebar_layout.addWidget(self._nav)

        self._stack = QStackedWidget()

        # One workspace for every module, so the dataset is read only once.
        workspace = WorkspaceService(PROJECT_ROOT)
        self._setup_vm = CatchmentSetupViewModel()
        self._results_view = ResultsView(ResultsViewModel(lambda: workspace.simulation))
        dashboard = DashboardView(DashboardViewModel(workspace, self._current_project))
        dashboard.module_requested.connect(
            lambda name: self._nav.setCurrentRow(MODULES.index(name))
        )
        views = {
            "Dashboard": dashboard,
            "Catchment Setup": CatchmentSetupView(self._setup_vm),
            "Data Management": DataManagementView(DataManagementViewModel(workspace)),
            "GIS Workspace": GisWorkspaceView(
                GisWorkspaceViewModel(workspace, self._current_project)
            ),
            "Physical Modelling": PhysicalModellingView(PhysicalModellingViewModel(workspace)),
            "Machine Learning": MachineLearningView(MachineLearningViewModel(workspace)),
            "Regionalisation & Hybrid": RegionalisationView(RegionalisationViewModel(workspace)),
            "Simulation & Results": self._results_view,
        }
        for name in MODULES:
            self._stack.addWidget(views[name])

        self._nav.currentRowChanged.connect(
            self._stack.setCurrentIndex
        )
        self._nav.currentRowChanged.connect(self._open_module)

        self._nav.setCurrentRow(0)

        main_layout.addWidget(sidebar)
        main_layout.addWidget(self._stack, stretch=1)

        self.setCentralWidget(central)

        self.statusBar().showMessage("Ready | U-CATCH PRO")

    def _current_project(self):
        return self._setup_vm.project

    def _open_module(self, row):
        """The simulation starts from the project created in Catchment Setup, if there is one."""
        if MODULES[row] == "Simulation & Results":
            self._results_view.use_project(self._setup_vm.project)
