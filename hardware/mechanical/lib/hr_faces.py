"""HomeRacker module face panels (blank covers flush with connector outers)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml

from hr_frame import BASE_UNIT_MM, Dimensions

# 3D3W connector outer span minus 15 mm support beam, halved per side.
CONNECTOR_OUTER_MM = 19.2
FACE_DEPTH_MM = round((CONNECTOR_OUTER_MM - BASE_UNIT_MM) / 2, 3)
# L-shaped corner cutout clearing 3D3W connectors (from each corner, along edge then inward).
CORNER_CUT_SIDE_MM = 30.1
CORNER_CUT_WIDTH_MM = 17.2

CORNER_CUTOUT = {
    "side_mm": CORNER_CUT_SIDE_MM,
    "width_mm": CORNER_CUT_WIDTH_MM,
}


class FaceHeightBudgetExceeded(Exception):
    """Panel heights sum above the face span; build should stop after warning."""


def _mm(value: float) -> float:
    return round(value, 3)


def lockpin_hole_count(span_u: int, span_v: int) -> int:
    """Lockpin holes along the four interior frame edges (matches face_blank.scad)."""
    count = 0
    if span_u > 2:
        count += 2 * (span_u - 2)
    if span_v > 2:
        count += 2 * (span_v - 2)
    return count


def _exterior_center(connector_center: float, exterior_sign: int) -> float:
    """Center on one axis so the panel outer face is flush with the connector outer face."""
    half_connector = CONNECTOR_OUTER_MM / 2
    half_depth = FACE_DEPTH_MM / 2
    if exterior_sign < 0:
        return _mm(connector_center - half_connector + half_depth)
    return _mm(connector_center + half_connector - half_depth)

FaceName = Literal["front", "back", "left", "right", "top", "bottom"]
ThinAxis = Literal["x", "y", "z"]
MIN_FACE_SPAN_UNITS = 3

# Span along the two in-plane axes for each face (HR units).
_FACE_SPANS: dict[FaceName, tuple[str, str]] = {
    "front": ("width", "height"),
    "back": ("width", "height"),
    "left": ("depth", "height"),
    "right": ("depth", "height"),
    "top": ("width", "depth"),
    "bottom": ("width", "depth"),
}


def _face_geometry(face: FaceName, dimensions: Dimensions) -> tuple[list[float], list[float]]:
    """Return (size_mm [x,y,z], center_position) for a full blank face."""
    u = BASE_UNIT_MM
    w, d, h = dimensions.width, dimensions.depth, dimensions.height

    if face == "front":
        return [_mm(w * u), FACE_DEPTH_MM, _mm(h * u)], [
            _mm(w * u / 2),
            _exterior_center(u / 2, -1),
            _mm(h * u / 2),
        ]
    if face == "back":
        return [_mm(w * u), FACE_DEPTH_MM, _mm(h * u)], [
            _mm(w * u / 2),
            _exterior_center(d * u - u / 2, 1),
            _mm(h * u / 2),
        ]
    if face == "left":
        return [FACE_DEPTH_MM, _mm(d * u), _mm(h * u)], [
            _exterior_center(u / 2, -1),
            _mm(d * u / 2),
            _mm(h * u / 2),
        ]
    if face == "right":
        return [FACE_DEPTH_MM, _mm(d * u), _mm(h * u)], [
            _exterior_center(w * u - u / 2, 1),
            _mm(d * u / 2),
            _mm(h * u / 2),
        ]
    if face == "bottom":
        return [_mm(w * u), _mm(d * u), FACE_DEPTH_MM], [
            _mm(w * u / 2),
            _mm(d * u / 2),
            _exterior_center(u / 2, -1),
        ]
    if face == "top":
        return [_mm(w * u), _mm(d * u), FACE_DEPTH_MM], [
            _mm(w * u / 2),
            _mm(d * u / 2),
            _exterior_center(h * u - u / 2, 1),
        ]
    raise ValueError(f"Unknown face: {face}")


def _face_segment_sku(panel: str, span_u: int, seg_span_v: int, v_offset_units: int) -> str:
    label = "BLANK" if panel == "blank" else panel
    return f"HR-FACE-{label}-{span_u}x{seg_span_v}@{v_offset_units}"


def _load_panel_yaml(panel_id: str, faces_dir: Path) -> dict[str, Any]:
    path = faces_dir / f"{panel_id}.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"Unknown panel '{panel_id}': missing {path}")
    with path.open(encoding="utf-8") as handle:
        definition = yaml.safe_load(handle) or {}
    if definition.get("id") != panel_id:
        raise ValueError(
            f"Panel id mismatch: requested={panel_id}, file={definition.get('id')}"
        )
    return definition


def _panel_height(definition: dict[str, Any]) -> int:
    if "height" in definition:
        return int(definition["height"])
    segment = definition.get("segment") or {}
    if "span_v" in segment:
        return int(segment["span_v"])
    raise ValueError(
        f"Panel '{definition.get('id')}' must define 'height' or 'segment.span_v'"
    )


SlotKind = Literal["none", "blank", "panel"]


@dataclass(frozen=True)
class PanelSlot:
    """One entry in a module face panel list."""

    kind: SlotKind
    panel_id: str | None = None
    height: int | None = None


def parse_panel_slot(raw: Any, *, face: FaceName) -> PanelSlot:
    """Parse a YAML panel list entry (string or single-key mapping)."""
    if isinstance(raw, str):
        if raw in ("none", "blank"):
            return PanelSlot(kind=raw)
        return PanelSlot(kind="panel", panel_id=raw)

    if isinstance(raw, dict):
        if len(raw) != 1:
            raise ValueError(
                f"Face '{face}': panel entry must be a string or single-key mapping, got {raw!r}"
            )
        key, value = next(iter(raw.items()))
        key = str(key)
        if key in ("none", "blank"):
            return PanelSlot(kind=key, height=int(value))
        if value is not None:
            raise ValueError(
                f"Face '{face}': panel '{key}' does not accept an inline height "
                f"(define height in {key}.yaml)"
            )
        return PanelSlot(kind="panel", panel_id=key)

    raise ValueError(
        f"Face '{face}': panel entry must be a string or mapping, got {type(raw).__name__}"
    )


def _parse_panel_list(panel_list: list[Any], *, face: FaceName) -> list[PanelSlot]:
    return [parse_panel_slot(entry, face=face) for entry in panel_list]


def _is_separator_slot(slot: PanelSlot) -> bool:
    """Bare none/blank splitting low and high groups (height filled automatically)."""
    return slot.kind in ("none", "blank") and slot.height is None


def _is_trailing_fill_slot(slot: PanelSlot, index: int, total: int) -> bool:
    return slot.height is None and slot.kind in ("none", "blank") and index == total - 1


def _explicit_slot_height(slot: PanelSlot, faces_dir: Path) -> int:
    if slot.height is not None:
        return slot.height
    if slot.kind == "panel":
        return _panel_entry_height(slot.panel_id, faces_dir)
    return 0


def _panel_entry_height(entry: str, faces_dir: Path) -> int:
    definition = _load_panel_yaml(entry, faces_dir)
    seg_span_v = _panel_height(definition)
    if seg_span_v <= 0:
        raise ValueError(f"Panel '{entry}' height must be > 0, got {seg_span_v}")
    return seg_span_v


def _append_segment(
    segments: list[dict[str, Any]],
    *,
    panel: str,
    seg_span_v: int,
    v_offset_units: int,
) -> None:
    segments.append(
        {
            "panel": panel,
            "seg_span_v": seg_span_v,
            "v_offset_units": v_offset_units,
        }
    )


def _validate_height_budget(
    *,
    face: FaceName,
    full_span_v: int,
    consumed: int,
) -> None:
    if consumed > full_span_v:
        raise FaceHeightBudgetExceeded(
            f"Face '{face}': total plate heights ({consumed}u) exceed "
            f"face span ({full_span_v}u)"
        )


def _validate_sequential_budget(
    slots: list[PanelSlot],
    *,
    face: FaceName,
    full_span_v: int,
    faces_dir: Path,
) -> None:
    explicit = 0
    for index, slot in enumerate(slots):
        if _is_trailing_fill_slot(slot, index, len(slots)):
            continue
        explicit += _explicit_slot_height(slot, faces_dir)

    _validate_height_budget(face=face, full_span_v=full_span_v, consumed=explicit)


def _validate_split_budget(
    low_slots: list[PanelSlot],
    high_slots: list[PanelSlot],
    *,
    face: FaceName,
    full_span_v: int,
    faces_dir: Path,
) -> None:
    low_total = sum(_explicit_slot_height(slot, faces_dir) for slot in low_slots)
    high_total = sum(_explicit_slot_height(slot, faces_dir) for slot in high_slots)
    _validate_height_budget(
        face=face,
        full_span_v=full_span_v,
        consumed=low_total + high_total,
    )


def _advance_low_slots(
    slots: list[PanelSlot],
    *,
    face: FaceName,
    full_span_v: int,
    faces_dir: Path,
    segments: list[dict[str, Any]],
    start_offset: int,
) -> int:
    offset = start_offset
    for slot in slots:
        if slot.kind == "none":
            if slot.height is None:
                raise ValueError(
                    f"Face '{face}': bare 'none' is only allowed as a middle separator "
                    "or trailing fill (use 'none: <units>' for a sized gap)"
                )
            _validate_height_budget(
                face=face,
                full_span_v=full_span_v,
                consumed=offset + slot.height,
            )
            offset += slot.height
            continue

        if slot.kind == "blank":
            if slot.height is None:
                raise ValueError(
                    f"Face '{face}': bare 'blank' is only allowed as a middle separator "
                    "or trailing fill (use 'blank: <units>' for a sized segment)"
                )
            _validate_height_budget(
                face=face,
                full_span_v=full_span_v,
                consumed=offset + slot.height,
            )
            _append_segment(
                segments,
                panel="blank",
                seg_span_v=slot.height,
                v_offset_units=offset,
            )
            offset += slot.height
            continue

        height = _panel_entry_height(slot.panel_id, faces_dir)
        _validate_height_budget(
            face=face,
            full_span_v=full_span_v,
            consumed=offset + height,
        )
        _append_segment(
            segments,
            panel=slot.panel_id,
            seg_span_v=height,
            v_offset_units=offset,
        )
        offset += height

    return offset


def _advance_high_slots(
    slots: list[PanelSlot],
    *,
    face: FaceName,
    full_span_v: int,
    faces_dir: Path,
    segments: list[dict[str, Any]],
) -> int:
    offset = full_span_v
    for slot in slots:
        if slot.kind == "none":
            if slot.height is None:
                raise ValueError(
                    f"Face '{face}': bare 'none' is only allowed as a middle separator "
                    "or trailing fill (use 'none: <units>' for a sized gap)"
                )
            offset -= slot.height
            if offset < 0:
                _validate_height_budget(
                    face=face,
                    full_span_v=full_span_v,
                    consumed=full_span_v + (-offset),
                )
            continue

        if slot.kind == "blank":
            if slot.height is None:
                raise ValueError(
                    f"Face '{face}': bare 'blank' is only allowed as a middle separator "
                    "or trailing fill (use 'blank: <units>' for a sized segment)"
                )
            offset -= slot.height
            if offset < 0:
                _validate_height_budget(
                    face=face,
                    full_span_v=full_span_v,
                    consumed=full_span_v + (-offset),
                )
            _append_segment(
                segments,
                panel="blank",
                seg_span_v=slot.height,
                v_offset_units=offset,
            )
            continue

        height = _panel_entry_height(slot.panel_id, faces_dir)
        offset -= height
        if offset < 0:
            _validate_height_budget(
                face=face,
                full_span_v=full_span_v,
                consumed=full_span_v + (-offset),
            )
        _append_segment(
            segments,
            panel=slot.panel_id,
            seg_span_v=height,
            v_offset_units=offset,
        )

    return offset


def _is_split_layout(slots: list[PanelSlot]) -> bool:
    """True when a bare none/blank separates low and high panel groups."""
    for index, slot in enumerate(slots):
        if _is_separator_slot(slot) and index < len(slots) - 1:
            return True
    return False


def _resolve_split_panel_stack(
    slots: list[PanelSlot],
    *,
    face: FaceName,
    full_span_v: int,
    faces_dir: Path,
) -> list[dict[str, Any]]:
    separator_index = next(
        index for index, slot in enumerate(slots) if _is_separator_slot(slot)
    )
    low_slots = slots[:separator_index]
    separator = slots[separator_index]
    high_slots = slots[separator_index + 1 :]

    _validate_split_budget(
        low_slots,
        high_slots,
        face=face,
        full_span_v=full_span_v,
        faces_dir=faces_dir,
    )

    segments: list[dict[str, Any]] = []
    low_end = _advance_low_slots(
        low_slots,
        face=face,
        full_span_v=full_span_v,
        faces_dir=faces_dir,
        segments=segments,
        start_offset=0,
    )
    high_start = _advance_high_slots(
        high_slots,
        face=face,
        full_span_v=full_span_v,
        faces_dir=faces_dir,
        segments=segments,
    )

    if low_end > high_start:
        raise ValueError(
            f"Face '{face}': low panels ({low_end}u) overlap high panels "
            f"(from {high_start}u)"
        )

    gap = high_start - low_end
    if gap > 0:
        if separator.kind == "blank":
            _append_segment(
                segments,
                panel="blank",
                seg_span_v=gap,
                v_offset_units=low_end,
            )
        elif separator.kind != "none":
            raise ValueError(f"Face '{face}': unknown separator '{separator.kind}'")

    segments.sort(key=lambda seg: seg["v_offset_units"])
    return segments


def _resolve_sequential_panel_stack(
    slots: list[PanelSlot],
    *,
    face: FaceName,
    full_span_v: int,
    faces_dir: Path,
) -> list[dict[str, Any]]:
    _validate_sequential_budget(
        slots,
        face=face,
        full_span_v=full_span_v,
        faces_dir=faces_dir,
    )

    segments: list[dict[str, Any]] = []
    offset = _advance_low_slots(
        slots[:-1] if slots and _is_trailing_fill_slot(slots[-1], len(slots) - 1, len(slots)) else slots,
        face=face,
        full_span_v=full_span_v,
        faces_dir=faces_dir,
        segments=segments,
        start_offset=0,
    )

    if slots and _is_trailing_fill_slot(slots[-1], len(slots) - 1, len(slots)):
        trailing = slots[-1]
        if trailing.kind == "blank":
            if offset >= full_span_v:
                raise ValueError(f"Face '{face}': 'blank' requested but face is already filled")
            _append_segment(
                segments,
                panel="blank",
                seg_span_v=full_span_v - offset,
                v_offset_units=offset,
            )
        return segments

    if offset != full_span_v:
        raise ValueError(
            f"Face '{face}': panels cover {offset}u of {full_span_v}u "
            "(add 'blank' to fill remainder or 'none' to leave open)"
        )

    return segments


def resolve_panel_stack(
    panel_list: list[Any],
    *,
    face: FaceName,
    span_u: int,
    full_span_v: int,
    faces_dir: Path,
) -> list[dict[str, Any]]:
    """Expand a module face panel list into stacked span_v segments (low to high)."""
    del span_u  # reserved for future span_u splitting
    if not panel_list:
        raise ValueError(f"Face '{face}' panel list is empty")

    slots = _parse_panel_list(panel_list, face=face)

    if _is_split_layout(slots):
        return _resolve_split_panel_stack(
            slots,
            face=face,
            full_span_v=full_span_v,
            faces_dir=faces_dir,
        )

    return _resolve_sequential_panel_stack(
        slots,
        face=face,
        full_span_v=full_span_v,
        faces_dir=faces_dir,
    )


def _segment_instance_and_part(
    *,
    face_name: FaceName,
    panel: str,
    span_u: int,
    full_span_v: int,
    seg_span_v: int,
    v_offset_units: int,
    size_mm: list[float],
    center: list[float],
    thin_axis: ThinAxis,
    instance_index: int,
    part_rollups: dict[tuple[str, int, int, int], dict[str, Any]],
) -> dict[str, Any]:
    instance = {
        "id": f"face_{face_name}_{panel}_{instance_index}",
        "type": "face",
        "face": face_name,
        "panel": panel,
        "span_units": [span_u, full_span_v],
        "seg_span_v_units": seg_span_v,
        "full_span_v_units": full_span_v,
        "v_offset_units": v_offset_units,
        "clip_segment": True,
        "size_mm": size_mm,
        "thin_axis": thin_axis,
        "position": center,
        "rotation": [0, 0, 0],
        "corner_cutout": CORNER_CUTOUT,
        "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
    }

    key = (panel, span_u, seg_span_v, v_offset_units)
    if key not in part_rollups:
        part_rollups[key] = {
            "type": "face",
            "sku": _face_segment_sku(panel, span_u, seg_span_v, v_offset_units),
            "panel": panel,
            "span_width_units": span_u,
            "span_height_units": full_span_v,
            "seg_span_v_units": seg_span_v,
            "full_span_v_units": full_span_v,
            "v_offset_units": v_offset_units,
            "clip_segment": True,
            "size_mm": size_mm,
            "depth_mm": FACE_DEPTH_MM,
            "thin_axis": thin_axis,
            "corner_cutout": CORNER_CUTOUT,
            "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
            "quantity": 0,
        }
    part_rollups[key]["quantity"] += 1
    return instance


def build_faces(
    faces_config: dict[str, Any],
    dimensions: Dimensions,
    faces_dir: Path | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Build positioned face instances and printable part entries from module YAML."""
    instances: list[dict[str, Any]] = []
    part_rollups: dict[tuple[str, int, int, int], dict[str, Any]] = {}
    panel_rollups: dict[tuple[str, int, int], dict[str, Any]] = {}

    for face_name, span_keys in _FACE_SPANS.items():
        config = faces_config.get(face_name) or {}
        panel = config.get("panel", "none")
        if panel == "none":
            continue

        span_w_key, span_h_key = span_keys
        span_u = int(getattr(dimensions, span_w_key))
        full_span_v = int(getattr(dimensions, span_h_key))
        size_mm, center = _face_geometry(face_name, dimensions)
        _, thin_axis = face_blank_size_mm(face_name, span_u, full_span_v)

        if isinstance(panel, list):
            if faces_dir is None:
                raise ValueError(
                    f"Face '{face_name}' uses a panel list but no faces_dir was provided"
                )
            segments = resolve_panel_stack(
                panel,
                face=face_name,
                span_u=span_u,
                full_span_v=full_span_v,
                faces_dir=faces_dir,
            )
            for index, seg in enumerate(segments):
                instances.append(
                    _segment_instance_and_part(
                        face_name=face_name,
                        panel=seg["panel"],
                        span_u=span_u,
                        full_span_v=full_span_v,
                        seg_span_v=seg["seg_span_v"],
                        v_offset_units=seg["v_offset_units"],
                        size_mm=size_mm,
                        center=center,
                        thin_axis=thin_axis,
                        instance_index=index,
                        part_rollups=part_rollups,
                    )
                )
            continue

        if panel != "blank":
            raise ValueError(
                f"Unsupported panel type '{panel}' on face '{face_name}' "
                f"(supported: none, blank, or a list of panel ids)"
            )

        instances.append(
            {
                "id": f"face_{face_name}",
                "type": "face",
                "face": face_name,
                "panel": "blank",
                "span_units": [span_u, full_span_v],
                "size_mm": size_mm,
                "position": center,
                "rotation": [0, 0, 0],
                "corner_cutout": CORNER_CUTOUT,
                "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
            }
        )
        key = (panel, span_u, full_span_v)
        if key not in panel_rollups:
            panel_rollups[key] = {
                "type": "face",
                "sku": f"HR-FACE-BLANK-{span_u}x{full_span_v}",
                "panel": panel,
                "span_width_units": span_u,
                "span_height_units": full_span_v,
                "size_mm": size_mm,
                "depth_mm": FACE_DEPTH_MM,
                "corner_cutout": CORNER_CUTOUT,
                "lockpin_holes": lockpin_hole_count(span_u, full_span_v),
                "quantity": 0,
            }
        panel_rollups[key]["quantity"] += 1

    parts = [part_rollups[key] for key in sorted(part_rollups)]
    parts.extend(panel_rollups[key] for key in sorted(panel_rollups))

    return instances, parts


def face_blank_size_mm(
    face: FaceName,
    span_u: int,
    full_span_v: int,
) -> tuple[list[float], ThinAxis]:
    """Return (size_mm [x,y,z], thin_axis) for a full blank face at the given spans."""
    u = BASE_UNIT_MM
    if face in ("front", "back"):
        return [_mm(span_u * u), FACE_DEPTH_MM, _mm(full_span_v * u)], "y"
    if face in ("left", "right"):
        return [FACE_DEPTH_MM, _mm(span_u * u), _mm(full_span_v * u)], "x"
    if face in ("top", "bottom"):
        return [_mm(span_u * u), _mm(full_span_v * u), FACE_DEPTH_MM], "z"
    raise ValueError(f"Unknown face: {face}")


def validate_face_segment(
    *,
    face: str,
    span_u: int,
    full_span_v: int,
    seg_span_v: int,
    v_offset_units: int,
    panel: str,
) -> None:
    if face not in _FACE_SPANS:
        raise ValueError(
            f"Unknown face '{face}' (supported: {', '.join(_FACE_SPANS)})"
        )
    if span_u < MIN_FACE_SPAN_UNITS:
        raise ValueError(f"span_u must be >= {MIN_FACE_SPAN_UNITS}, got {span_u}")
    if full_span_v < MIN_FACE_SPAN_UNITS:
        raise ValueError(f"full_span_v must be >= {MIN_FACE_SPAN_UNITS}, got {full_span_v}")
    if seg_span_v <= 0:
        raise ValueError(f"segment.span_v must be > 0, got {seg_span_v}")
    if v_offset_units < 0:
        raise ValueError(f"segment.v_offset must be >= 0, got {v_offset_units}")
    if v_offset_units + seg_span_v > full_span_v:
        raise ValueError(
            f"segment exceeds face: v_offset ({v_offset_units}) + span_v ({seg_span_v}) "
            f"> full_span_v ({full_span_v})"
        )


def build_face_segment(definition: dict[str, Any]) -> dict[str, Any]:
    """Build a face_spec dict from a standalone face segment YAML definition."""
    if "height" in definition and "face" not in definition:
        raise ValueError(
            f"Panel '{definition.get('id')}' defines only height; "
            "use it from a module face panel list or add face/span fields for standalone build"
        )

    face = str(definition["face"])
    span_u = int(definition["span_u"])
    full_span_v = int(definition["full_span_v"])
    segment = definition.get("segment") or {}
    seg_span_v = int(segment["span_v"])
    v_offset_units = int(segment["v_offset"])
    panel = definition.get("panel", "blank")

    validate_face_segment(
        face=face,
        span_u=span_u,
        full_span_v=full_span_v,
        seg_span_v=seg_span_v,
        v_offset_units=v_offset_units,
        panel=panel,
    )

    size_mm, thin_axis = face_blank_size_mm(face, span_u, full_span_v)
    face_id = definition["id"]

    return {
        "schema_version": "1",
        "id": face_id,
        "description": definition.get("description", ""),
        "face": face,
        "panel": panel,
        "span_u": span_u,
        "full_span_v": full_span_v,
        "seg_span_v": seg_span_v,
        "v_offset_units": v_offset_units,
        "size_mm": size_mm,
        "thin_axis": thin_axis,
        "depth_mm": FACE_DEPTH_MM,
        "corner_cutout": CORNER_CUTOUT,
        "sku": _face_segment_sku(panel, span_u, seg_span_v, v_offset_units),
    }
