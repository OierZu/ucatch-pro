"""GIS engine. All heavy dependencies (rasterio, geopandas) are imported lazily so the app
starts without GDAL and allows manual descriptor input."""
