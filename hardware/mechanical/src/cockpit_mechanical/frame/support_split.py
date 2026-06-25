"""Split HomeRacker support beams for 3D printer bed limits."""

from __future__ import annotations

import math

MAX_PRINT_UNITS = 16
CONNECTOR_SPAN_UNITS = 1


def segment_count(length: int, *, max_print_units: int = MAX_PRINT_UNITS) -> int:
    """Number of printable support segments for a beam of `length` HR units."""
    if length <= 0:
        raise ValueError(f"length must be positive (got {length})")
    return math.ceil((length + 1) / (max_print_units + CONNECTOR_SPAN_UNITS))


def _distribute_material(material: int, n: int) -> list[int]:
    base, rem = divmod(material, n)
    return [base + (1 if i < rem else 0) for i in range(n)]


def split_support_units(
    length: int,
    *,
    max_print_units: int = MAX_PRINT_UNITS,
) -> list[int]:
    """Split a beam into printable segments with HR span accounting."""
    if length <= 0:
        raise ValueError(f"length must be positive (got {length})")

    n = segment_count(length, max_print_units=max_print_units)
    material = length - (n - 1) * CONNECTOR_SPAN_UNITS
    segments = _distribute_material(material, n)
    validate_split(length, segments, max_print_units=max_print_units)
    return segments


def validate_split(
    length: int,
    segments: list[int],
    *,
    max_print_units: int = MAX_PRINT_UNITS,
) -> None:
    if not segments:
        raise ValueError("segments must not be empty")
    if any(s <= 0 for s in segments):
        raise ValueError(f"segments must be positive: {segments}")
    if any(s > max_print_units for s in segments):
        raise ValueError(f"segment exceeds print limit {max_print_units}: {segments}")
    span = sum(segments) + (len(segments) - 1) * CONNECTOR_SPAN_UNITS
    if span != length:
        raise ValueError(f"span mismatch: {segments} spans {span}, expected {length}")
