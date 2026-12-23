"""Catchment-mean curve number from land-cover fractions and soil texture.

A lumped proxy, not a substitute for a CN map: soil texture is averaged over the catchment
before choosing the hydrologic soil group, and the land-cover classes are broad.
"""

from __future__ import annotations

# CN(II) for soil groups A, B, C, D. USDA TR-55 (1986), table 2-2, fair condition unless noted.
CN_TABLE: dict[str, tuple[float, float, float, float]] = {
    "forest": (36, 60, 73, 79),
    "cropland": (63, 75, 83, 87),  # small grain, straight row, good condition
    "pasture": (49, 69, 79, 84),
    "urban": (61, 75, 83, 87),     # residential, 1/4 acre lots
    "shrub": (35, 56, 70, 77),     # brush; also used for whatever land cover is left over
}
_GROUPS = "ABCD"


def soil_group(clay_pct: float, sand_pct: float) -> str:
    """Hydrologic soil group from texture (texture limits of USDA NEH-630, chapter 7)."""
    if clay_pct > 40:
        return "D"
    if clay_pct >= 20:
        return "C"
    if clay_pct < 10 and sand_pct > 90:
        return "A"
    return "B"


def mean_curve_number(fractions: dict[str, float], clay_pct: float, sand_pct: float) -> float:
    """Area-weighted CN(II). Fractions are 0-1; the part not covered counts as shrub."""
    unknown = set(fractions) - set(CN_TABLE)
    if unknown:
        raise ValueError(f"Unknown land-cover classes: {sorted(unknown)}")
    if any(f < 0 for f in fractions.values()):
        raise ValueError("Land-cover fractions must be >= 0")
    column = _GROUPS.index(soil_group(clay_pct, sand_pct))
    total = sum(fractions.values())
    weights = dict(fractions)
    if total > 1.0:  # sources round each class separately, so the sum can exceed 1
        weights = {k: v / total for k, v in fractions.items()}
    else:
        weights["shrub"] = weights.get("shrub", 0.0) + 1.0 - total
    return sum(w * CN_TABLE[k][column] for k, w in weights.items())
