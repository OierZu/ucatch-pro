"""Model registry: the GUI lists names and the service builds the instance."""

from __future__ import annotations

from collections.abc import Callable
from importlib import import_module

_BUILDERS: dict[str, str] = {
    "random_forest": "ucatch.ml.models.random_forest",
    "xgboost": "ucatch.ml.models.xgboost_model",
    "svr": "ucatch.ml.models.svr",
    "ann": "ucatch.ml.models.ann",
}


def available_models() -> list[str]:
    return list(_BUILDERS)


def get_builder(name: str) -> Callable[..., object]:
    if name not in _BUILDERS:
        raise KeyError(f"Unknown model: {name}. Available: {available_models()}")
    return import_module(_BUILDERS[name]).build
