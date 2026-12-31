
"""Interactive map widget for DEM and hydrological raster layers.

The GIS packages are imported when a layer is loaded, so the app opens without them.
"""

from pathlib import Path

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patheffects import withStroke
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)


class DemMapWidget(QWidget):
    """Display DEM, flow direction, flow accumulation and river overlays."""

    outlet_selected = Signal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.dem_path = None
        self.flow_direction_path = None
        self.flow_accumulation_path = None
        self.river_network_path = None
        self.boundary_path = None

        self.dem_crs = None
        self.transformer = None
        self.current_layer = "DEM"

        self.outlet_marker = None
        self.outlet_label = None
        self.outlet_coordinates = None

        self.colorbar = None

        self.figure = Figure(layout="compressed")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.ax = self.figure.add_subplot(111)

        self.layer_selector = QComboBox()
        self.layer_selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        self.layer_selector.addItem("DEM")
        self.layer_selector.currentTextChanged.connect(
            self.set_layer
        )

        layer_layout = QHBoxLayout()
        layer_layout.addWidget(QLabel("Display layer:"))
        layer_layout.addWidget(self.layer_selector)
        layer_layout.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.addLayout(layer_layout)
        layout.addWidget(self.canvas)

        self.canvas.mpl_connect(
            "button_press_event",
            self.on_map_click,
        )

        self.show_empty_map()

    def clear_outlet(self):
        """Remove the previous outlet marker and label."""
        if self.outlet_marker is not None:
            self.outlet_marker.remove()
            self.outlet_marker = None

        if self.outlet_label is not None:
            self.outlet_label.remove()
            self.outlet_label = None

    def clear_colorbar(self):
        """Remove the previous colourbar."""
        if self.colorbar is not None:
            self.colorbar.remove()
            self.colorbar = None

    def show_empty_map(self):
        self.clear_outlet()
        self.clear_colorbar()

        self.ax.clear()
        self.ax.set_facecolor("#E5F0FC")

        self.ax.text(
            0.5,
            0.5,
            "UPLOAD A DEM TO DISPLAY THE MAP",
            ha="center",
            va="center",
            transform=self.ax.transAxes,
            color="#17365D",
            fontsize=12,
            fontweight="bold",
        )

        self.ax.set_xticks([])
        self.ax.set_yticks([])
        self.canvas.draw_idle()

    def load_dem(self, dem_path):
        """Load the DEM and reset previously derived layers."""
        import rasterio
        from pyproj import Transformer

        try:
            with rasterio.open(dem_path) as src:
                if src.crs is None:
                    raise ValueError(
                        "The DEM has no coordinate reference system."
                    )

                self.dem_crs = src.crs

                self.transformer = Transformer.from_crs(
                    "EPSG:4326",
                    self.dem_crs,
                    always_xy=True,
                )

            self.dem_path = str(Path(dem_path))
            self.flow_direction_path = None
            self.flow_accumulation_path = None
            self.river_network_path = None
            self.boundary_path = None

            self.layer_selector.blockSignals(True)
            self.layer_selector.clear()
            self.layer_selector.addItem("DEM")
            self.layer_selector.setCurrentText("DEM")
            self.layer_selector.blockSignals(False)

            self.current_layer = "DEM"
            self.outlet_coordinates = None

            self.display_layer("DEM")
            return True

        except Exception as exc:
            self.show_empty_map()
            raise ValueError(
                f"Could not load DEM: {exc}"
            ) from exc

    def _validate_derived_raster(self, raster_path):
        """Check that a derived raster matches the DEM grid."""
        import rasterio

        if not self.dem_path:
            raise ValueError(
                "Load a DEM before derived raster layers."
            )

        with (
            rasterio.open(self.dem_path) as dem,
            rasterio.open(raster_path) as derived,
        ):
            if derived.crs != dem.crs:
                raise ValueError(
                    "Derived raster CRS does not match the DEM CRS."
                )

            if derived.width != dem.width:
                raise ValueError(
                    "Derived raster width does not match the DEM."
                )

            if derived.height != dem.height:
                raise ValueError(
                    "Derived raster height does not match the DEM."
                )

            if not derived.transform.almost_equals(dem.transform):
                raise ValueError(
                    "Derived raster grid alignment does not match the DEM."
                )

    def _validate_vector(self, vector_path):
        """Validate a vector layer and align it with the DEM CRS."""
        import geopandas as gpd

        if not vector_path:
            return None

        path = Path(vector_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"Vector layer not found: {path}"
            )

        layer = gpd.read_file(path)

        if layer.empty:
            raise ValueError(
                f"Vector layer is empty: {path}"
            )

        if layer.crs is None:
            raise ValueError(
                f"Vector layer has no CRS: {path}"
            )

        if layer.crs != self.dem_crs:
            layer = layer.to_crs(self.dem_crs)

        return layer

    def set_derived_layers(
        self,
        flow_direction_path=None,
        flow_accumulation_path=None,
        river_network_path=None,
        boundary_path=None,
    ):
        """Register and validate derived raster and vector layers."""

        self.flow_direction_path = None
        self.flow_accumulation_path = None
        self.river_network_path = None
        self.boundary_path = None

        if flow_direction_path and Path(flow_direction_path).is_file():
            self._validate_derived_raster(flow_direction_path)
            self.flow_direction_path = str(
                Path(flow_direction_path)
            )

        if (
            flow_accumulation_path
            and Path(flow_accumulation_path).is_file()
        ):
            self._validate_derived_raster(flow_accumulation_path)
            self.flow_accumulation_path = str(
                Path(flow_accumulation_path)
            )

        if river_network_path and Path(river_network_path).is_file():
            self._validate_vector(river_network_path)
            self.river_network_path = str(
                Path(river_network_path)
            )

        if boundary_path and Path(boundary_path).is_file():
            self._validate_vector(boundary_path)
            self.boundary_path = str(Path(boundary_path))

        self.layer_selector.blockSignals(True)
        self.layer_selector.clear()
        self.layer_selector.addItem("DEM")

        if self.flow_direction_path:
            self.layer_selector.addItem("Flow Direction")

        if self.flow_accumulation_path:
            self.layer_selector.addItem("Flow Accumulation")

        if (
            self.flow_accumulation_path
            and self.river_network_path
        ):
            self.layer_selector.addItem(
                "Flow Accumulation + Rivers"
            )

        self.layer_selector.setCurrentIndex(self.layer_selector.count() - 1)  # the most complete one
        self.layer_selector.blockSignals(False)

        self.current_layer = self.layer_selector.currentText()
        self.display_layer(self.current_layer)

    def set_layer(self, layer_name):
        """Change the displayed raster layer."""
        if not layer_name:
            return

        self.current_layer = layer_name
        self.display_layer(layer_name)

    def _draw_vector_overlays(self):
        """Draw catchment boundary and river network over the raster."""
        if self.boundary_path:
            boundary = self._validate_vector(
                self.boundary_path
            )

            boundary.boundary.plot(
                ax=self.ax,
                color="#FF3333",
                linewidth=1.5,
                zorder=5,
            )

        if self.river_network_path:
            rivers = self._validate_vector(
                self.river_network_path
            )

            rivers.plot(
                ax=self.ax,
                color="#00FFFF",
                linewidth=1.0,
                zorder=6,
            )

    def display_layer(self, layer_name):
        """Read and draw the selected raster and optional vector overlays."""
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.plot import plotting_extent


        if layer_name == "DEM":
            raster_path = self.dem_path
            colour_map = "terrain"
            title = "Digital Elevation Model"
            scale_label = "Elevation (m)"
            show_vectors = False

        elif layer_name == "Flow Direction":
            raster_path = self.flow_direction_path
            colour_map = "viridis"
            title = "Flow Direction"
            scale_label = "D8 direction code"
            show_vectors = False

        elif layer_name == "Flow Accumulation":
            raster_path = self.flow_accumulation_path
            colour_map = "magma"
            title = "Flow Accumulation"
            scale_label = "Cells upstream (natural log)"
            show_vectors = False

        elif layer_name == "Flow Accumulation + Rivers":
            raster_path = self.flow_accumulation_path
            colour_map = "magma"
            title = "Flow Accumulation and River Network"
            scale_label = "Cells upstream (natural log)"
            show_vectors = True

        else:
            return

        if not raster_path or not Path(raster_path).is_file():
            self.show_empty_map()
            return

        try:
            with rasterio.open(raster_path) as src:
                scale = min(
                    1.0,
                    1200 / max(src.width, src.height),
                )

                out_height = max(1, int(src.height * scale))
                out_width = max(1, int(src.width * scale))

                raster = src.read(
                    1,
                    out_shape=(out_height, out_width),
                    resampling=Resampling.nearest,
                    masked=True,
                )

                extent = plotting_extent(src)

            # The colour bar shrinks the axes a bit more each time, so start from an empty figure.
            self.outlet_marker = self.outlet_label = self.colorbar = None
            self.figure.clear()
            self.ax = self.figure.add_subplot(111)

            if layer_name in (
                "Flow Accumulation",
                "Flow Accumulation + Rivers",
            ):
                raster = np.ma.masked_less_equal(
                    raster,
                    0,
                )

                # Use NumPy log on the masked array.
                raster = np.ma.log(raster + 1)

            image = self.ax.imshow(
                raster,
                extent=extent,
                origin="upper",
                cmap=colour_map,
            )

            if show_vectors:
                self._draw_vector_overlays()

            self.ax.set_title(
                title,
                color="#17365D",
                fontweight="bold",
            )

            if self.dem_crs.is_geographic:
                self.ax.set_xlabel("Longitude (°)")
                self.ax.set_ylabel("Latitude (°)")
                middle = np.radians((extent[2] + extent[3]) / 2)
                self.ax.set_aspect(1 / np.cos(middle))  # a degree of longitude is shorter
            else:
                self.ax.set_xlabel("Easting (m)")
                self.ax.set_ylabel("Northing (m)")
            self.ax.grid(alpha=0.2)

            self.colorbar = self.figure.colorbar(
                image,
                ax=self.ax,
                fraction=0.035,
                pad=0.03,
                aspect=45,
                label=scale_label,
            )

            self._redraw_outlet()

            self.canvas.draw_idle()

        except Exception as exc:
            raise ValueError(
                f"Could not display {layer_name}: {exc}"
            ) from exc

    def display_outlet(self, x, y):
        """Display only the currently selected outlet."""
        self.clear_outlet()

        self.outlet_marker = self.ax.scatter(
            x,
            y,
            marker="^",
            s=150,
            color="red",
            edgecolor="white",
            linewidth=1.5,
            zorder=10,
        )

        self.outlet_label = self.ax.annotate(
            "Outlet",
            (x, y),
            xytext=(8, 8),
            textcoords="offset points",
            color="red",
            fontweight="bold",
            path_effects=[withStroke(linewidth=3, foreground="white")],
        )

        self.canvas.draw_idle()

    def _redraw_outlet(self):
        """Restore the selected outlet after changing layers."""
        if self.outlet_coordinates is None:
            return

        x, y = self.outlet_coordinates
        self.display_outlet(x, y)

    def on_map_click(self, event):
        if event.inaxes != self.ax:
            return

        if event.xdata is None or event.ydata is None:
            return

        if self.transformer is None:
            return

        longitude, latitude = self.transformer.transform(
            event.xdata,
            event.ydata,
            direction="INVERSE",
        )

        self.outlet_coordinates = (
            float(event.xdata),
            float(event.ydata),
        )

        self.display_outlet(event.xdata, event.ydata)

        self.outlet_selected.emit(
            float(latitude),
            float(longitude),
        )

    def set_outlet(self, latitude, longitude):
        """Set an outlet using geographic coordinates."""
        if self.transformer is None:
            return

        x, y = self.transformer.transform(
            longitude,
            latitude,
        )

        self.outlet_coordinates = (x, y)
        self.display_outlet(x, y)
