from pathlib import Path

import pytest

from ucatch.reporting import diagrams


def test_architecture_diagram_matches_the_enforced_layers():
    tomllib = pytest.importorskip("tomllib")  # Python 3.11
    config = tomllib.loads((Path(__file__).parents[3] / "pyproject.toml").read_text(encoding="utf-8"))
    contract = next(c for c in config["tool"]["importlinter"]["contracts"] if c["type"] == "layers")
    enforced = [{name.strip().removeprefix("ucatch.") for name in row.split("|")}
                for row in contract["layers"]]
    assert [{name for name, _ in row} for row in diagrams.LAYERS] == enforced


def test_workflow_shows_both_models_and_the_warning():
    texts = {t.get_text() for t in diagrams.hybrid_workflow().axes[0].texts}
    assert {"SCS-CN", "Random Forest", "Reliability warning"} <= texts
