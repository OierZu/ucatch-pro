class UCatchError(Exception):
    """Base application error. The GUI catches this family and shows it to the user."""


class DataValidationError(UCatchError):
    pass


class DataLeakageError(UCatchError):
    """Raised if a test catchment appears in training or periods overlap."""


class GISUnavailableError(UCatchError):
    """GDAL/rasterio not installed: the app must keep working with manual input."""
