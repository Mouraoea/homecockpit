"""Split HomeRacker support beams for 3D printer bed limits."""

from __future__ import annotations

import math

MAX_PRINT_UNITS = 16
# Each inline 1D2W splice costs 1 HR unit of span alongside printable material.
CONNECTOR_SPAN_UNITS = 1


def segment_count(length: int) -> int:
    """Number of printable support segments for a beam of `length` HR units.

    Smallest ``n`` such that each segment is <= MAX_PRINT_UNITS and
    ``sum(segments) + (n - 1) * CONNECTOR_SPAN_UNITS == length``.

    Equivalent closed form: ``ceil((length + 1) / (MAX_PRINT_UNITS + 1))``.
    """
    if length <= 0:
        raise ValueError(f"length must be positive (got {length})")
    return math.ceil((length + 1) / (MAX_PRINT_UNITS + CONNECTOR_SPAN_UNITS))


def _distribute_material(material: int, n: int) -> list[int]:
    base, rem = divmod(material, n)
    return [base + (1 if i < rem else 0) for i in range(n)]


def split_support_units(length: int) -> list[int]:
    """Split a beam into printable segments with HR span accounting.

    sum(segments) + (len(segments) - 1) == length
    Each segment <= MAX_PRINT_UNITS
    """
    if length <= 0:
        raise ValueError(f"length must be positive (got {length})")

    n = segment_count(length)
    material = length - (n - 1) * CONNECTOR_SPAN_UNITS
    segments = _distribute_material(material, n)
    validate_split(length, segments)
    return segments


def validate_split(length: int, segments: list[int]) -> None:
    if not segments:
        raise ValueError("segments must not be empty")
    if any(s <= 0 for s in segments):
        raise ValueError(f"segments must be positive: {segments}")
    if any(s > MAX_PRINT_UNITS for s in segments):
        raise ValueError(f"segment exceeds print limit {MAX_PRINT_UNITS}: {segments}")
    span = sum(segments) + (len(segments) - 1) * CONNECTOR_SPAN_UNITS
    if span != length:
        raise ValueError(f"span mismatch: {segments} spans {span}, expected {length}")
