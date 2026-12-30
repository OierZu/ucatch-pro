
"""Dashboard for U-CATCH PRO."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class DashboardView(QWidget):
    create_project_requested = Signal(str, str)
    open_project_requested = Signal(str)

    def __init__(self):
        super().__init__()

        self.setStyleSheet("""
            QWidget {
                background-color: #F3F5F8;
                color: #202020;
                font-size: 10pt;
            }
            QLabel#heading {
                color: #102B50;
                font-size: 17pt;
                font-weight: bold;
            }
            QLabel#subtitle {
                color: #42546A;
                font-size: 10pt;
            }
            QFrame#panel {
                background-color: white;
                border: 1px solid #D5DCE5;
                border-radius: 7px;
            }
            QLineEdit {
                background-color: white;
                border: 1px solid #9AAABD;
                border-radius: 4px;
                padding: 9px;
                color: #202020;
            }
            QPushButton {
                background-color: #102B50;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 11px 18px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #244F80;
            }
            QListWidget {
                background-color: white;
                border: 1px solid #D5DCE5;
                border-radius: 4px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 9px;
                color: #202020;
            }
            QListWidget::item:selected {
                background-color: #DCE8F5;
                color: #102B50;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(35, 20, 35, 25)
        root.setSpacing(15)

        # Logo
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo_path = (
            Path(__file__).resolve().parents[1]
            / "assets"
            / "ucatch_pro_logo.png"
        )

        if logo_path.is_file():
            pixmap = QPixmap(str(logo_path))
            logo_label.setPixmap(
                pixmap.scaled(
                    180,
                    180,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            logo_label.setText("U-CATCH PRO")
            logo_label.setStyleSheet(
                "color: #102B50; font-size: 25pt; font-weight: bold;"
            )

        root.addWidget(logo_label)

        heading = QLabel("Welcome to U-CATCH PRO")
        heading.setObjectName("heading")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(heading)

        subtitle = QLabel(
            "Rainfall–Runoff Modelling for Ungauged Catchments"
        )
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(subtitle)

        # Help and information buttons
        self.readme_button = QPushButton("Read Me")
        self.readme_button.clicked.connect(self.show_readme)
        root.addWidget(self.readme_button)

        self.about_button = QPushButton("About U-CATCH PRO")
        self.about_button.clicked.connect(self.show_about)
        root.addWidget(self.about_button)

        # Create project panel
        create_panel = QFrame()
        create_panel.setObjectName("panel")
        create_layout = QVBoxLayout(create_panel)
        create_layout.setContentsMargins(22, 18, 22, 20)
        create_layout.setSpacing(12)

        create_heading = QLabel("Create a New Project")
        create_heading.setStyleSheet(
            "color: #102B50; font-size: 13pt; font-weight: bold;"
        )
        create_layout.addWidget(create_heading)

        create_layout.addWidget(QLabel("Project Name"))

        self.project_name_input = QLineEdit()
        self.project_name_input.setPlaceholderText(
            "Enter your catchment project name"
        )
        create_layout.addWidget(self.project_name_input)

        self.create_button = QPushButton("Create & Save Project")
        self.create_button.clicked.connect(self.create_project)
        create_layout.addWidget(self.create_button)

        root.addWidget(create_panel)

        # Open existing project
        open_panel = QFrame()
        open_panel.setObjectName("panel")
        open_layout = QVBoxLayout(open_panel)
        open_layout.setContentsMargins(22, 18, 22, 20)

        open_heading = QLabel("Open an Existing Project")
        open_heading.setStyleSheet(
            "color: #102B50; font-size: 13pt; font-weight: bold;"
        )
        open_layout.addWidget(open_heading)

        self.open_button = QPushButton("Browse and Open Project")
        self.open_button.clicked.connect(self.open_existing_project)
        open_layout.addWidget(self.open_button)

        root.addWidget(open_panel)

        # Recent projects
        recent_panel = QFrame()
        recent_panel.setObjectName("panel")
        recent_layout = QVBoxLayout(recent_panel)
        recent_layout.setContentsMargins(22, 18, 22, 20)

        recent_heading = QLabel("Recent Projects")
        recent_heading.setStyleSheet(
            "color: #102B50; font-size: 13pt; font-weight: bold;"
        )
        recent_layout.addWidget(recent_heading)

        self.recent_list = QListWidget()
        self.recent_list.itemDoubleClicked.connect(
            self.open_recent_project
        )
        recent_layout.addWidget(self.recent_list)

        root.addWidget(recent_panel, 1)

    def show_readme(self):
        QMessageBox.information(
            self,
            "U-CATCH PRO - Read Me",
            """
U-CATCH PRO
Rainfall–Runoff Modelling for Ungauged Catchments

GETTING STARTED

1. Create a new project or open an existing .ucp project.
2. Open Catchment Setup.
3. Upload and validate a Digital Elevation Model (DEM).
4. Select the catchment outlet by clicking on the map
   or entering its coordinates.
5. Select Delineate Catchment and save the output.
6. Open Data Management to import rainfall, temperature,
   potential evapotranspiration (PET) and streamflow data.
7. Continue to the modelling and simulation modules.

PROJECT FILES

Projects are saved using the .ucp file format.
Keep your DEM, boundary and input datasets accessible
when reopening a project.

IMPORTANT

Check the coordinate reference system and outlet location
before delineating a catchment. Review imported datasets
and their quality reports before modelling.
""",
        )

    def show_about(self):
        QMessageBox.about(
            self,
            "About U-CATCH PRO",
            """
U-CATCH PRO

Rainfall–Runoff Modelling for Ungauged Catchments

U-CATCH PRO is a desktop application designed to support
catchment setup, hydrological data management and
rainfall–runoff modelling in ungauged catchments.

The application brings together spatial data preparation,
hydrological data handling and modelling workflows
within one desktop environment.

Developed as a hydrological modelling application.
""",
        )

    def create_project(self):
        name = self.project_name_input.text().strip()

        if not name:
            QMessageBox.warning(
                self,
                "Project Name Required",
                "Please enter a project name.",
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save New U-CATCH PRO Project",
            str(Path.home() / f"{name}.ucp"),
            "U-CATCH PRO Project (*.ucp)",
        )

        if not path:
            return

        if not path.lower().endswith(".ucp"):
            path += ".ucp"

        self.create_project_requested.emit(name, path)

    def open_existing_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open U-CATCH PRO Project",
            str(Path.home()),
            "U-CATCH PRO Project (*.ucp)",
        )

        if path:
            self.open_project_requested.emit(path)

    def open_recent_project(self, item):
        path = item.data(Qt.ItemDataRole.UserRole)

        if path:
            self.open_project_requested.emit(path)

    def set_recent_projects(self, paths):
        self.recent_list.clear()

        for path in paths:
            self.recent_list.addItem(Path(path).name)
            item = self.recent_list.item(
                self.recent_list.count() - 1
            )
            item.setToolTip(path)
            item.setData(Qt.ItemDataRole.UserRole, path)
